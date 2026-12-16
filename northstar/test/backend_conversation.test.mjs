import test from "node:test";
import assert from "node:assert/strict";
import { createBackendConversation } from "../backend_conversation.js";

const config = { welcomeMessage: "Hi", starters: [{ id: "a", label: "How does it qualify leads?", scenarioId: "promising" }] };
function make(handler) {
  const calls = [];
  const fetchImpl = async (u, o) => {
    calls.push([u, o?.body ? JSON.parse(o.body) : null]);
    const r = handler(u, o);
    return { ok: r.ok !== false, status: r.status || 200, json: async () => r.body };
  };
  const conv = createBackendConversation({ config, url: "http://b/", fetchImpl, newId: (() => { let n = 0; return () => `L${++n}`; })(),
    setTimer: (fn) => { fn(); return 0; } });
  return { conv, calls };
}

test("a visitor message is sent to /chat and only customer_message is shown", async () => {
  const { conv, calls } = make((u) => u.endsWith("/chat")
    ? { body: { customer_message: "Thanks, that helps.", human_intervention_open: false, trust_state: "x", fit_score: 9 } }
    : { body: { messages: [] } });
  await conv.send("We use HubSpot");
  assert.deepEqual(calls[0], ["http://b/chat", { lead_id: "L1", message: "We use HubSpot" }]);
  const texts = conv.getState().messages.map((m) => `${m.role}:${m.text}`);
  assert.deepEqual(texts.slice(1), ["user:We use HubSpot", "assistant:Thanks, that helps."]);
  assert.equal(JSON.stringify(conv.getState()).includes("fit_score"), false);
});

test("an outbox message is delivered once", async () => {
  let drained = false;
  const { conv } = make((u) => u.includes("/outbox/")
    ? { body: { messages: drained ? [] : (drained = true, [{ draft_id: "d", message: "A person will follow up." }]) } }
    : { body: { customer_message: "", human_intervention_open: false } });
  await conv.pollOutbox(); await conv.pollOutbox();
  assert.equal(conv.getState().messages.filter((m) => m.text === "A person will follow up.").length, 1);
});

test("a held conversation shows the waiting mode", async () => {
  const { conv } = make((u) => u.endsWith("/chat")
    ? { body: { customer_message: "A person is on the way.", human_intervention_open: true } } : { body: { messages: [] } });
  await conv.send("Can I talk to a person?");
  assert.equal(conv.getState().mode, "waiting");
});

test("an unreachable backend shows an honest message and the visitor can retry", async () => {
  const { conv } = make(() => ({ ok: false, status: 503, body: {} }));
  await conv.send("hello");
  const last = conv.getState().messages.at(-1);
  assert.match(last.text, /can't reach/);
  assert.equal(conv.canSend(), true);
});

test("restart starts a new lead id and clears the thread; a starter is the first message", async () => {
  const { conv, calls } = make((u) => u.endsWith("/chat") ? { body: { customer_message: "ok", human_intervention_open: false } } : { body: { messages: [] } });
  conv.startFrom("promising");
  await new Promise((r) => setTimeout(r, 10));
  assert.equal(calls[0][1].message, "How does it qualify leads?");
  conv.restart();
  assert.equal(conv.leadId(), "L2");
  assert.equal(conv.getState().messages.length, 1);
});

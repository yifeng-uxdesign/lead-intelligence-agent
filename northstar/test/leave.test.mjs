import test from "node:test";
import assert from "node:assert/strict";
import { createLeaveSignals, createLeaveSink } from "../leave.js";
import { createMemoryStore } from "../store.js";

function harness(idleMs = 1000) {
  const events = [];
  const timers = new Map();
  let n = 0;
  const sig = createLeaveSignals({
    idleMs,
    onEvent: (t) => events.push(t),
    setTimer: (fn, ms) => { timers.set(++n, { fn, ms }); return n; },
    clearTimer: (id) => timers.delete(id),
  });
  const fire = () => { for (const [id, t] of [...timers]) { timers.delete(id); t.fn(); } };
  return { sig, events, timers, fire };
}

test("nothing is emitted before the visitor has engaged", () => {
  const h = harness();
  h.sig.touch(); h.sig.leave(); h.fire();
  assert.deepEqual(h.events, []);
  assert.equal(h.timers.size, 0);
});

test("idle fires once after engagement, and activity re-arms the timer", () => {
  const h = harness();
  h.sig.engage(); h.sig.touch();
  assert.equal(h.timers.size, 1); // re-armed, not stacked
  h.fire(); h.fire();
  assert.deepEqual(h.events, ["idle"]);
});

test("close fires once, cancels the idle timer, and is not followed by idle", () => {
  const h = harness();
  h.sig.engage(); h.sig.leave(); h.sig.leave(); h.fire();
  assert.deepEqual(h.events, ["close"]);
});

test("a restart starts a new session that can signal again", () => {
  const h = harness();
  h.sig.engage(); h.sig.leave(); h.sig.reset(); h.sig.engage(); h.sig.leave();
  assert.deepEqual(h.events, ["close", "close"]);
});

test("without a backend the event goes to the local store", () => {
  const store = createMemoryStore();
  createLeaveSink({ backendUrl: null, leadId: "S1", store })("idle");
  assert.equal(store.getSignals().length, 1);
  assert.equal(store.getSignals()[0].type, "idle");
});

test("with a backend it POSTs /session-event and a failure never throws", async () => {
  const calls = [];
  const ok = createLeaveSink({ backendUrl: "http://x/", leadId: "S1", store: null,
    fetchImpl: (u, o) => { calls.push([u, JSON.parse(o.body)]); return Promise.resolve({}); } });
  ok("close");
  assert.deepEqual(calls, [["http://x/session-event", { lead_id: "S1", event: "close" }]]);
  const bad = createLeaveSink({ backendUrl: "http://x", leadId: "S1", store: null,
    fetchImpl: () => { throw new Error("offline"); } });
  assert.doesNotThrow(() => bad("idle"));
});

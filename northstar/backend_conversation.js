/**
 * Backend-connected conversation (optional mode). Same surface as engine.js's createConversation, so the widget
 * renders either one. Chat goes to the agent backend (POST /chat), and staged messages (an idle follow-up, or a
 * rep-approved reply) are picked up from GET /outbox/{lead_id}. Nothing here decides anything: trust state,
 * handoff and outcomes stay in the backend. Off by default (WIDGET_CONFIG.backend.url = null).
 *
 * Shown to the visitor only what /chat's customer_message and /outbox return; rep-only fields never reach this file
 * (the backend does not send them on these endpoints).
 */
export function createBackendConversation({
  config, url, onTypingDelay = ({ ms }) => ms, fetchImpl = (...a) => fetch(...a),
  newId = () => `ns-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`,
  setTimer = (fn, ms) => setTimeout(fn, ms),
}) {
  const base = url.replace(/\/$/, "");
  const subs = new Set();
  let leadId = newId();
  let epoch = 0;
  let state;

  const fresh = () => ({
    messages: [{ id: "welcome", role: "assistant", text: config.welcomeMessage, at: Date.now() }],
    typing: false, startersVisible: true, busy: false, offline: false, held: false,
  });
  state = fresh();

  const notify = () => subs.forEach((fn) => fn(getState()));
  const add = (role, text) => state.messages.push({ id: `m_${state.messages.length}_${Date.now()}`, role, text, at: Date.now() });
  const json = async (path, init) => {
    const res = await fetchImpl(`${base}${path}`, init);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  };
  const pause = (text) => new Promise((r) => setTimer(r, onTypingDelay({ ms: 600 + text.length * 6 })));

  async function deliver(text, myEpoch) {
    state.typing = true; notify();
    await pause(text);
    if (myEpoch !== epoch) return;
    state.typing = false; add("assistant", text); notify();
  }

  async function send(text) {
    const value = String(text || "").trim();
    if (!value || !canSend()) return;
    const myEpoch = epoch;
    state.startersVisible = false; state.busy = true; state.offline = false;
    add("user", value); notify();
    try {
      const r = await json("/chat", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lead_id: leadId, message: value }) });
      if (myEpoch !== epoch) return;
      state.held = !!r.human_intervention_open;
      if (r.customer_message) await deliver(r.customer_message, myEpoch);
      await pollOutbox();
    } catch {
      if (myEpoch === epoch) {
        state.offline = true;
        add("assistant", "I can't reach the assistant right now. Please try again in a moment.");
      }
    } finally {
      if (myEpoch === epoch) { state.busy = false; notify(); }
    }
  }

  /** Staged messages: an idle follow-up, or a reply a person approved. Called after each turn and by the widget's timer. */
  async function pollOutbox() {
    const myEpoch = epoch;
    try {
      const r = await json(`/outbox/${encodeURIComponent(leadId)}`);
      for (const m of r.messages || []) {
        if (myEpoch !== epoch) return;
        await deliver(m.message, myEpoch);
      }
    } catch { /* a missed poll is retried by the next one */ }
  }

  function restart() {
    epoch += 1; leadId = newId(); state = fresh(); notify();
  }

  const canSend = () => !state.busy;
  const getState = () => ({
    scenarioId: null, nodeId: null, messages: state.messages.map((m) => ({ ...m })), startersVisible: state.startersVisible,
    choices: [], mode: state.held ? "waiting" : "agent", rep: null, typing: state.typing, canSend: canSend(), alert: false,
  });
  return {
    send,
    // Scripted choices do not exist here: a starter is just the visitor's first message.
    startFrom: (id) => { const s = (config.starters || []).find((x) => x.scenarioId === id); if (s) send(s.label); },
    choose: () => {}, restart, pollOutbox, leadId: () => leadId,
    subscribe(fn) { subs.add(fn); fn(getState()); return () => subs.delete(fn); },
    getState, canSend,
  };
}

/**
 * Leave signals (iteration 3, step 4). Pure logic, no DOM: the widget feeds it what the visitor does and it
 * emits at most one "idle" and one "close" per conversation, and only once the visitor has actually engaged.
 *
 *   idle  - the visitor engaged, then nothing happened for idleMs (the panel may still be open).
 *   close - the visitor closed the panel or left the page after engaging.
 *
 * Owner rule: a close event only notifies the rep; it never produces a message to the visitor.
 * Timers are injected so the tests need no clock.
 */
export function createLeaveSignals({
  idleMs = 120000,
  onEvent,
  setTimer = (fn, ms) => setTimeout(fn, ms),
  clearTimer = (id) => clearTimeout(id),
}) {
  let engaged = false;
  let timer = null;
  const sent = new Set();

  const emit = (type) => {
    if (!engaged || sent.has(type)) return;
    sent.add(type);
    onEvent(type);
  };
  const arm = () => {
    if (timer !== null) clearTimer(timer);
    timer = sent.has("idle") || sent.has("close") ? null : setTimer(() => emit("idle"), idleMs);
  };

  return {
    /** The visitor sent a message or pressed a choice. */
    engage() {
      engaged = true;
      arm();
    },
    /** Any other visitor activity (typing, scrolling) keeps the session alive. */
    touch() {
      if (engaged) arm();
    },
    /** Panel closed or page hidden. */
    leave() {
      if (timer !== null) clearTimer(timer);
      timer = null;
      emit("close");
    },
    /** Conversation restarted: a new session may signal again. */
    reset() {
      if (timer !== null) clearTimer(timer);
      timer = null;
      engaged = false;
      sent.clear();
    },
    state: () => ({ engaged, sent: [...sent] }),
  };
}

/**
 * Where events go. With config.leave.backendUrl set, POST /session-event (the backend decides what an event means).
 * Without it, the event is written to the local demo store so the rep workspace can show it.
 */
export function createLeaveSink({ backendUrl, leadId, store, fetchImpl = (...a) => fetch(...a) }) {
  return (type) => {
    if (backendUrl) {
      try {
        const body = JSON.stringify({ lead_id: typeof leadId === "function" ? leadId() : leadId, event: type });
        const p = fetchImpl(`${backendUrl.replace(/\/$/, "")}/session-event`, {
          method: "POST", headers: { "Content-Type": "application/json" }, body, keepalive: true,
        });
        if (p && typeof p.catch === "function") p.catch(() => {});
      } catch { /* a failed signal must never break the page */ }
      return;
    }
    store?.postSignal?.({ leadId: typeof leadId === "function" ? leadId() : leadId, type });
  };
}

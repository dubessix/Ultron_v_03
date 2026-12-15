// Only session-matched backend tool-call events; never infer an outcome from prose.
const STATES = new Set(['running', 'awaiting_approval', 'reported_success', 'failed', 'cancelled', 'unknown']);
const TERMINAL = new Set(['awaiting_approval', 'reported_success', 'failed', 'cancelled', 'unknown']);
export function updateActionTimeline(previous, event, sessionId) {
  if (!event || event.type !== 'ultron_action_event' || !sessionId || event.session_id !== sessionId) return previous;
  if (typeof event.action_id !== 'string' || !event.action_id || !STATES.has(event.state)) return previous;
  const sequence = Number.isSafeInteger(event.sequence) && event.sequence > 0 ? event.sequence : null;
  const tool = String(event.tool || 'tool').replace(/[^a-z0-9_]/gi, '').slice(0, 60) || 'tool';
  const item = { id: event.action_id.slice(0, 80), tool, state: event.state, sequence };
  const index = previous.findIndex(entry => entry.id === item.id);
  if (index < 0) return [...previous, item].slice(-40);
  const current = previous[index];
  if (sequence !== null && current.sequence !== null && current.sequence !== undefined && sequence <= current.sequence) return previous;
  if (sequence === null && TERMINAL.has(current.state) && event.state === 'running') return previous;
  const next = [...previous]; next[index] = item; return next;
}

// A broken live stream does not mean the action stopped or failed.
export function markUncertainAfterDisconnect(previous) {
  return previous.map(item => ['running', 'awaiting_approval'].includes(item.state) ? { ...item, state: 'unknown' } : item);
}
export const ACTION_LABELS = Object.freeze({
  running: 'Tool call running', awaiting_approval: 'Approval requested',
  reported_success: 'Tool reported success', failed: 'Tool reported failure',
  cancelled: 'Tool reported cancellation', unknown: 'Outcome unknown',
});

// Put recovered older entries first, then merge events already observed live.
// This prevents a late 40-row history response from evicting a newer live call.
export function mergeRecoveredActionTimeline(previous, rows, sessionId) {
  const recovered = rows.reduce((items, row) => updateActionTimeline(items, {
    type: 'ultron_action_event', session_id: sessionId, action_id: row.action_id,
    tool: row.tool_id, state: row.state, sequence: row.sequence,
  }, sessionId), []);
  return previous.reduce((items, entry) => updateActionTimeline(items, {
    type: 'ultron_action_event', session_id: sessionId, action_id: entry.id,
    tool: entry.tool, state: entry.state, sequence: entry.sequence,
  }, sessionId), recovered);
}

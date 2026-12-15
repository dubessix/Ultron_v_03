// V2 Step C7: Ultron talks while he works.
// The backend sends { type: "ultron_progress", text, speak, tool, session_id } on /ws/events.
// Shown at once in the activity line; spoken only when `speak` is true (slow step or the
// brain's own words) and only while this screen is waiting for an answer, so nothing is
// ever said after the answer arrives.

export function progressAction(event, { processing, sessionId } = {}) {
  if (!event || event.type !== 'ultron_progress' || !processing) return null;
  // Events are broadcast; missing identity must never be treated as a match.
  // A first-turn update may be missed until the backend session id is known.
  // A missing identity is rejected (cross-session speech risk). An explicit
  // empty session_id is a deliberate broadcast — the AI rate-limit "one moment"
  // line has no session to tag — so it still reaches the owner.
  if (!sessionId || event.session_id == null) return null;
  if (event.session_id && event.session_id !== sessionId) return null;
  const text = String(event.text || '').replace(/[_#*`~<>{}[\]|\\/]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 160);
  if (!text) return null;
  return { text, speak: event.speak === true };
}

// Voice playback queue.
//
// The whole reply is ONE request: the backend synthesizes it as a single
// continuous MP3 stream, so the browser hears one smooth voice with no gap
// between sentences. Splitting a reply into per-sentence requests (the old
// Cycle-3 behaviour) left a 1-2 s silence after every full stop, which is
// exactly what the owner reported as "awaaz beech me ruk jati hai". The
// streamed first chunk still arrives in roughly 1-2 s, so the reply starts
// quickly AND stays continuous.
//
// Pure module: speakOne is injected (App.jsx passes speakResponse), so tests
// run without audio hardware.

// A reply becomes speakable sentences. Plain words only, like the backend's
// spoken path: whitespace collapsed, split after . ! ? keeping punctuation.
// Callers that want to preview a reply use this; playback never splits.
export function splitReplySentences(text) {
  const clean = String(text || '').replace(/\s+/g, ' ').trim();
  if (!clean) return [];
  const parts = clean.split(/(?<=[.!?])\s+/).map((part) => part.trim()).filter(Boolean);
  return parts.length ? parts : [clean];
}

// speakOne resolves { status: 'ended' } after natural playback only.
export const CHAIN_END_STATUS = 'ended';

// Speak one reply as one continuous stream. A stop/replacement/error still
// flushes the queue (there is nothing left to chain), so the mic state and
// the Stop button stay truthful.
export async function speakReply(text, personality, speakOne) {
  const reply = String(text || '').trim();
  if (!reply) return { status: 'skipped', spoken: 0, total: 0 };
  const outcome = await speakOne(reply, personality);
  const status = outcome?.status || CHAIN_END_STATUS;
  return { status, spoken: status === CHAIN_END_STATUS ? 1 : 0, total: 1 };
}

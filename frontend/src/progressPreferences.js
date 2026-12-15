// Browser-only preference for spoken tool progress, not for reminders or replies.
export const PROGRESS_KEY = 'ultron.progressVoice.v1';
export const DEFAULT_PROGRESS = Object.freeze({ enabled: true, quietEnabled: false, start: '22:00', end: '07:00' });
const TIME = /^([01]\d|2[0-3]):[0-5]\d$/;

export function readProgressPreferences(storage) {
  try {
    const raw = (storage ?? globalThis.localStorage).getItem(PROGRESS_KEY);
    if (raw === null) return { ...DEFAULT_PROGRESS };
    const data = JSON.parse(raw);
    if (!data || typeof data.enabled !== 'boolean' || typeof data.quietEnabled !== 'boolean'
        || !TIME.test(data.start) || !TIME.test(data.end)) throw new Error('Invalid preference');
    return { enabled: data.enabled, quietEnabled: data.quietEnabled, start: data.start, end: data.end };
  } catch (_error) {
    // On invalid/unavailable storage do not unexpectedly speak work updates.
    return { ...DEFAULT_PROGRESS, enabled: false };
  }
}

export function shouldSpeakProgress(storage, date = new Date()) {
  const pref = readProgressPreferences(storage);
  if (!pref.enabled) return false;
  if (!pref.quietEnabled || pref.start === pref.end) return true;
  const minutes = value => Number(value.slice(0, 2)) * 60 + Number(value.slice(3));
  const start = minutes(pref.start), end = minutes(pref.end);
  const now = date.getHours() * 60 + date.getMinutes();
  return !(start < end ? now >= start && now < end : now >= start || now < end);
}

// Avoid interrupting the user with frequent status speech. Text is unaffected.
export function allowProgressSpeech(lastSpokenAt, now = Date.now()) {
  return !lastSpokenAt || now - lastSpokenAt >= 12000;
}

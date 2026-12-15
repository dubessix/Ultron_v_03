import { describe, expect, it } from 'vitest';
import { PROGRESS_KEY, allowProgressSpeech, shouldSpeakProgress } from './progressPreferences';
const storage = obj => ({ getItem: key => key === PROGRESS_KEY ? (obj == null ? null : JSON.stringify(obj)) : null });
const at = (hour, minute = 0) => new Date(2026, 0, 1, hour, minute);
const base = { enabled: true, quietEnabled: true, start: '22:00', end: '07:00' };

describe('spoken progress preference', () => {
  it('defaults to existing spoken progress, but can turn it off', () => {
    expect(shouldSpeakProgress(storage(null), at(23))).toBe(true);
    expect(shouldSpeakProgress(storage({ ...base, enabled: false }), at(12))).toBe(false);
  });
  it('handles overnight and daytime quiet hours and boundaries', () => {
    expect(shouldSpeakProgress(storage(base), at(22))).toBe(false);
    expect(shouldSpeakProgress(storage(base), at(6, 59))).toBe(false);
    expect(shouldSpeakProgress(storage(base), at(7))).toBe(true);
    expect(shouldSpeakProgress(storage({ ...base, start: '10:00', end: '12:00' }), at(11))).toBe(false);
    expect(shouldSpeakProgress(storage({ ...base, start: '10:00', end: '10:00' }), at(10))).toBe(true);
  });
  it('rate limits spoken updates without affecting text', () => {
    expect(allowProgressSpeech(0, 1000)).toBe(true);
    expect(allowProgressSpeech(1000, 12999)).toBe(false);
    expect(allowProgressSpeech(1000, 13000)).toBe(true);
  });
  it('fails quiet if preferences are malformed or unavailable', () => {
    expect(shouldSpeakProgress({ getItem: () => '{oops' }, at(10))).toBe(false);
    expect(shouldSpeakProgress({ getItem: () => { throw Error('blocked'); } }, at(10))).toBe(false);
  });
});

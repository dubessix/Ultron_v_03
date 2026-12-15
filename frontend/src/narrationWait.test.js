import { afterEach, describe, expect, it, vi } from 'vitest';
import { NARRATION_WAIT_MS, waitForNarration } from './narrationWait';

describe('waitForNarration', () => {
  afterEach(() => vi.useRealTimers());

  it('does nothing when no narration is playing', async () => {
    await expect(waitForNarration(null)).resolves.toBeUndefined();
    await expect(waitForNarration(undefined)).resolves.toBeUndefined();
  });

  it('resolves as soon as the narration finishes', async () => {
    vi.useFakeTimers();
    let release;
    const narration = new Promise((resolve) => { release = resolve; });
    const waiting = waitForNarration(narration);
    let done = false;
    void waiting.then(() => { done = true; });
    await vi.advanceTimersByTimeAsync(50);
    expect(done).toBe(false);
    release();
    await vi.advanceTimersByTimeAsync(0);
    expect(done).toBe(true);
  });

  it('never waits past the cap for a stalled narration', async () => {
    vi.useFakeTimers();
    const narration = new Promise(() => {}); // never settles
    const waiting = waitForNarration(narration);
    let done = false;
    void waiting.then(() => { done = true; });
    await vi.advanceTimersByTimeAsync(NARRATION_WAIT_MS - 1);
    expect(done).toBe(false);
    await vi.advanceTimersByTimeAsync(1);
    expect(done).toBe(true);
  });

  it('a narration that rejects still lets the answer through', async () => {
    await expect(waitForNarration(Promise.reject(new Error('stopped')))).resolves.toBeUndefined();
  });
});

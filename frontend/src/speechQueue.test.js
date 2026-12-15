// @vitest-environment jsdom
// Voice playback queue. Pure tests — speakOne is injected, no audio hardware.
//
// The owner's complaint: "awaaz beech me ruk jati hai". The old sentence-by-
// sentence chain made a fresh /api/speak request per sentence, so every full
// stop cost 1-2 s of silence. A reply is now one continuous request.
import { describe, expect, it, vi } from 'vitest';
import { CHAIN_END_STATUS, speakReply, splitReplySentences } from './speechQueue';

describe('splitReplySentences', () => {
  it('splits on sentence punctuation, keeping it', () => {
    expect(splitReplySentences('Done, Sir. The build passed! Anything else?'))
      .toEqual(['Done, Sir.', 'The build passed!', 'Anything else?']);
  });

  it('collapses whitespace and newlines first', () => {
    expect(splitReplySentences('One.\n\nTwo.   Three.')).toEqual(['One.', 'Two.', 'Three.']);
  });

  it('keeps abbreviations readable but still splits cleanly after them', () => {
    const parts = splitReplySentences('Running system check. CPU is at 34 percent.');
    expect(parts).toEqual(['Running system check.', 'CPU is at 34 percent.']);
  });

  it('returns empty for empty text', () => {
    expect(splitReplySentences('')).toEqual([]);
    expect(splitReplySentences(null)).toEqual([]);
  });

  it('keeps punctuation-less text as one part', () => {
    expect(splitReplySentences('still working on it')).toEqual(['still working on it']);
  });
});

describe('speakReply', () => {
  it('speaks the whole reply as ONE request (no gap between sentences)', async () => {
    const speakOne = vi.fn().mockResolvedValue({ status: CHAIN_END_STATUS });
    const result = await speakReply('First one. Second one. Third one.', 'zora', speakOne);
    expect(speakOne).toHaveBeenCalledTimes(1);
    expect(speakOne).toHaveBeenCalledWith('First one. Second one. Third one.', 'zora');
    expect(result).toEqual({ status: CHAIN_END_STATUS, spoken: 1, total: 1 });
  });

  it('single sentence is the same single-request path', async () => {
    const speakOne = vi.fn().mockResolvedValue({ status: CHAIN_END_STATUS });
    const result = await speakReply('Done, Sir.', 'ultron', speakOne);
    expect(speakOne).toHaveBeenCalledTimes(1);
    expect(result).toEqual({ status: CHAIN_END_STATUS, spoken: 1, total: 1 });
  });

  it('a stop/replacement/error is reported so the mic state stays truthful', async () => {
    const speakOne = vi.fn().mockResolvedValue({ status: 'interrupted' });
    const result = await speakReply('First. Second.', 'ultron', speakOne);
    expect(speakOne).toHaveBeenCalledTimes(1);
    expect(result).toEqual({ status: 'interrupted', spoken: 0, total: 1 });
  });

  it('an offline skip is the provider\'s guard, not a second call', async () => {
    const speakOne = vi.fn().mockResolvedValue({ status: 'skipped' });
    const result = await speakReply('[Offline] I am here, Sir. Tell me anything.', 'zora', speakOne);
    expect(speakOne).toHaveBeenCalledTimes(1);
    expect(result.status).toBe('skipped');
  });

  it('empty reply speaks nothing', async () => {
    const speakOne = vi.fn();
    const result = await speakReply('', 'ultron', speakOne);
    expect(speakOne).not.toHaveBeenCalled();
    expect(result).toEqual({ status: 'skipped', spoken: 0, total: 0 });
  });
});

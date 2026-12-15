import { describe, expect, it } from 'vitest';
import { progressAction } from './liveProgress';

describe('live progress', () => {
  const event = { type: 'ultron_progress', text: 'Running npm install', speak: true, session_id: 's1' };

  it('shows and speaks only while waiting for an answer', () => {
    expect(progressAction(event, { processing: true, sessionId: 's1' })).toEqual({ text: 'Running npm install', speak: true });
    expect(progressAction(event, { processing: false, sessionId: 's1' })).toBeNull();
  });

  it('ignores other sessions, other events and empty text', () => {
    expect(progressAction(event, { processing: true, sessionId: 's2' })).toBeNull();
    expect(progressAction({ type: 'reminder_triggered' }, { processing: true, sessionId: 's1' })).toBeNull();
    expect(progressAction({ ...event, text: '  ' }, { processing: true, sessionId: 's1' })).toBeNull();
  });

  it('never gives the voice symbols', () => {
    const out = progressAction({ ...event, text: 'Reading src/App.jsx {x}' }, { processing: true, sessionId: 's1' });
    expect(out.text).toBe('Reading src App.jsx x');
  });

  it('rejects missing or unknown session identity to avoid cross-session speech', () => {
    expect(progressAction(event, { processing: true, sessionId: null })).toBeNull();
    expect(progressAction({ ...event, session_id: null }, { processing: true, sessionId: 's1' })).toBeNull();
    expect(progressAction({ ...event, session_id: 's2' }, { processing: true, sessionId: 's1' })).toBeNull();
    expect(progressAction({ ...event, speak: 'false' }, { processing: true, sessionId: 's1' }).speak).toBe(false);
  });

  it('allows a deliberate empty-session broadcast (the rate-limit wait line)', () => {
    const out = progressAction({ ...event, session_id: '' }, { processing: true, sessionId: 's1' });
    expect(out).toEqual({ text: 'Running npm install', speak: true });
  });
});

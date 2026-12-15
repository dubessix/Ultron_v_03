import { describe, it, expect } from 'vitest';
import { coreStatus } from './coreStatus';

describe('truthful core state', () => {
  it('prioritizes approval, speech and work over stale microphone state', () => {
    const common = { voiceEnabled: true, isListening: true, voicePaused: true };
    expect(coreStatus({ ...common, pendingApproval: true, isSpeaking: true }).state).toBe('awaiting_approval');
    expect(coreStatus({ ...common, isSpeaking: true }).state).toBe('speaking');
    expect(coreStatus({ ...common, isProcessing: true, aiState: 'working' }).state).toBe('working');
    expect(coreStatus({ ...common, isProcessing: true }).state).toBe('thinking');
  });
  it('shows microphone problems or reconnecting instead of pretending to listen', () => {
    expect(coreStatus({ voiceEnabled: true, isListening: false }).label).toBe('Voice reconnecting');
    expect(coreStatus({ voiceEnabled: true, isListening: true, voiceError: 'denied' }).state).toBe('error');
    expect(coreStatus({ voiceEnabled: true, isListening: true, noSound: true }).state).toBe('error');
    expect(coreStatus({ voiceEnabled: true, isListening: true }).state).toBe('listening');
    expect(coreStatus({ voiceEnabled: false, isListening: true }).state).toBe('idle');
  });
});

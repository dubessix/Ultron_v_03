// Presentation must follow observed state, not the mic toggle or an imagined task.
export function coreStatus({ pendingApproval, isSpeaking, isProcessing, aiState, voiceEnabled, voicePaused, isListening, wakeDetected, voiceError, noSound }) {
  if (pendingApproval) return { state: 'awaiting_approval', label: 'Awaiting approval' };
  if (isSpeaking) return { state: 'speaking', label: 'Speaking' };
  if (isProcessing) return aiState === 'working'
    ? { state: 'working', label: 'Working' }
    : { state: 'thinking', label: 'Thinking' };
  if (voiceEnabled && voiceError) return { state: 'error', label: 'Voice unavailable' };
  if (voiceEnabled && noSound && !voicePaused) return { state: 'error', label: 'No sound detected' };
  if (voiceEnabled && !voicePaused && wakeDetected && isListening) return { state: 'wake_word_detected', label: 'Wake detected' };
  if (voiceEnabled && !voicePaused && isListening) return { state: 'listening', label: 'Listening' };
  if (voiceEnabled && !voicePaused && !isListening) return { state: 'idle', label: 'Voice reconnecting' };
  if (aiState === 'planning') return { state: 'planning', label: 'Planning' };
  return { state: 'idle', label: 'Ready' };
}

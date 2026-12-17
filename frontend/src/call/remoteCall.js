/**
 * Experimental peer voice call (walkie-talkie style).
 *
 * Audio is captured with MediaRecorder and relayed as small Opus/WebM chunks
 * over /ws/call; received chunks are played in order. The server only relays
 * between the two peers of a pairing code — it never stores or decodes audio.
 * Not end-to-end encrypted, not a phone network.
 */

import { websocketBase } from '../api';

export function createRemoteCall({ url, onState, onMessage } = {}) {
  const ws = new WebSocket(url);
  ws.binaryType = 'arraybuffer';
  let recorder = null;
  let stream = null;
  let playing = null;
  let queue = [];
  let playingNow = false;

  function pumpQueue() {
    if (playingNow || !queue.length) return;
    playingNow = true;
    const blob = queue.shift();
    const audio = new Audio(URL.createObjectURL(blob));
    playing = audio;
    audio.onended = () => {
      playingNow = false;
      pumpQueue();
    };
    audio.onerror = () => {
      playingNow = false;
      pumpQueue();
    };
    audio.play().catch(() => {
      playingNow = false;
      pumpQueue();
    });
  }

  ws.onmessage = (event) => {
    if (typeof event.data === 'string') {
      let payload = null;
      try { payload = JSON.parse(event.data); } catch { /* ignore */ }
      if (payload && onMessage) onMessage(payload);
      return;
    }
    if (event.data) {
      queue.push(new Blob([event.data]));
      pumpQueue();
    }
  };

  async function startMic() {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (event) => {
      if (event.data && event.data.size && ws.readyState === WebSocket.OPEN) {
        ws.send(event.data);
      }
    };
    recorder.start(250);
    return true;
  }

  function stopMic() {
    if (recorder) {
      try { recorder.stop(); } catch { /* already stopped */ }
      recorder = null;
    }
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
      stream = null;
    }
  }

  function close() {
    stopMic();
    queue = [];
    if (playing) {
      try { playing.pause(); } catch { /* ignore */ }
    }
    try { ws.close(); } catch { /* ignore */ }
    if (onState) onState({ state: 'ended' });
  }

  return { ws, startMic, stopMic, close, isOpen: () => ws.readyState === WebSocket.OPEN };
}

// The relay lives on the BACKEND, not the static frontend server: the static
// server has no WebSocket proxy, so building the URL from window.location.origin
// (the 5173 page) returned text/html instead of a 101 upgrade and the call never
// connected. websocketBase() points at the backend in production and at the page
// host under the Vite dev proxy.
export function callUrl(base, code, token) {
  const wsBase = base ? String(base).replace(/^http/, 'ws') : websocketBase();
  return `${wsBase.replace(/\/+$/, '')}/ws/call?code=${encodeURIComponent(code || '')}&token=${encodeURIComponent(token || '')}`;
}

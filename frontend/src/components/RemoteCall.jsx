import React, { useEffect, useRef, useState } from 'react';
import { Phone, PhoneOff, Mic } from 'lucide-react';
import { callUrl, createRemoteCall } from '../call/remoteCall';

/**
 * Experimental peer voice call between two paired browsers.
 * The server relays audio chunks only; nothing is stored or decrypted.
 * Not end-to-end encrypted — treat it as a walkie-talkie, not a phone.
 */
export default function RemoteCall({ code, token }) {
  const [state, setState] = useState('idle'); // idle | waiting | ready | ended
  const [mic, setMic] = useState(false);
  const [message, setMessage] = useState('');
  const callRef = useRef(null);

  useEffect(() => () => callRef.current?.close(), []);

  function start() {
    if (!code || !token) {
      setMessage('Create a pairing code first, then verify this device.');
      return;
    }
    setMessage('');
    const call = createRemoteCall({
      url: callUrl(null, code, token),
      onState: (next) => setState(next.state),
      onMessage: (payload) => {
        if (payload.type === 'state') setState(payload.state);
        if (payload.type === 'peer_left') setMessage('The other peer left the call.');
      },
    });
    callRef.current = call;
    call.ws.onopen = async () => {
      setState('waiting');
      try {
        await call.startMic();
        setMic(true);
        setState('ready');
      } catch {
        setMessage('Microphone permission denied. Allow the mic and try again.');
      }
    };
    call.ws.onclose = () => {
      setState('ended');
      setMic(false);
    };
    call.ws.onerror = () => setMessage('Call connection failed.');
  }

  function stop() {
    callRef.current?.close();
    callRef.current = null;
    setState('idle');
    setMic(false);
  }

  return (
    <div className="space-y-2 rounded-lg border border-white/[0.08] bg-black/15 p-3 text-[9px] leading-relaxed text-white/50">
      <h3 className="text-[10px] font-bold uppercase tracking-wider text-white/60">Voice call (experimental)</h3>
      <p>
        Walkie-talkie style: two paired browsers relay voice. The server only passes audio between them —
        it does not store or decode it. <strong>Not end-to-end encrypted.</strong>
      </p>
      <p className="font-mono text-white/40">
        {state === 'idle' && 'Idle.'}
        {state === 'waiting' && 'Waiting for the other peer…'}
        {state === 'ready' && (mic ? 'Live — speak now.' : 'Connected.')}
        {state === 'ended' && 'Call ended.'}
      </p>
      <div className="flex flex-wrap gap-2">
        <button type="button" className="workspace-action inline-flex items-center gap-1" onClick={start} disabled={state === 'ready' || state === 'waiting'}>
          <Phone size={11} aria-hidden="true" /> Start call
        </button>
        <button type="button" className="workspace-action inline-flex items-center gap-1" onClick={stop} disabled={state === 'idle'}>
          <PhoneOff size={11} aria-hidden="true" /> Hang up
        </button>
        {mic && <span className="inline-flex items-center gap-1 text-emerald-300"><Mic size={11} aria-hidden="true" /> mic on</span>}
      </div>
      {message && <p role="status" className="text-white/45">{message}</p>}
    </div>
  );
}

import React, { useEffect, useState } from 'react';
import { KeyRound, Loader2 } from 'lucide-react';
import { api, getLocalToken, setLocalToken } from '../api';

/**
 * Phase 5: pairing screen shown only when the backend requires a local token.
 * The launcher prints the token once; the owner pastes it here. The token is
 * kept in this browser's local storage and sent as a bearer token.
 */
export default function PairGate({ onPaired }) {
  const [required, setRequired] = useState(null);
  const [token, setToken] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [alreadyPaired, setAlreadyPaired] = useState(Boolean(getLocalToken()));

  useEffect(() => {
    let active = true;
    api('/api/auth/status')
      .then((result) => { if (active) setRequired(Boolean(result.require_auth)); })
      .catch(() => { if (active) setRequired(false); });
    return () => { active = false; };
  }, []);

  async function pair(event) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      const result = await api('/api/auth/pair', { method: 'POST', body: JSON.stringify({ token }) });
      if (!result.success) throw new Error('Token was not accepted.');
      setLocalToken(token.trim());
      setAlreadyPaired(true);
      onPaired?.();
    } catch (err) {
      setError(err.message || 'That local token was not accepted.');
    } finally {
      setBusy(false);
    }
  }

  if (required === null) return null;
  if (!required || alreadyPaired) return null;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-[#05080B]/92 p-4 backdrop-blur-sm" role="dialog" aria-modal="true" aria-label="Pair this device">
      <form onSubmit={pair} className="w-full max-w-sm space-y-3 rounded-xl border border-white/10 bg-[#0A1014] p-5 font-mono">
        <h2 className="flex items-center gap-2 text-[12px] font-bold uppercase tracking-widest text-emerald-300">
          <KeyRound size={14} aria-hidden="true" /> Pair this device
        </h2>
        <p className="text-[10px] leading-relaxed text-white/55">
          This Ultron backend requires a local token. Find the token in the launcher output on this machine and paste it here.
          It is stored only in this browser.
        </p>
        <input
          value={token}
          onChange={(event) => setToken(event.target.value)}
          minLength={8}
          maxLength={200}
          placeholder="Paste local token"
          aria-label="Local token"
          className="h-9 w-full rounded-md border border-white/10 bg-[#080B0F] px-3 text-[10px] text-white/85 outline-none focus:border-emerald-400/40"
        />
        <button type="submit" className="inline-flex h-9 items-center gap-2 rounded-md border border-emerald-400/30 bg-emerald-500/10 px-4 text-[10px] font-bold uppercase tracking-wider text-emerald-200 disabled:opacity-50" disabled={busy}>
          {busy ? <Loader2 size={12} className="animate-spin" aria-hidden="true" /> : null}
          Pair
        </button>
        <p role="status" className="text-[9px] text-rose-200">{error}</p>
      </form>
    </div>
  );
}

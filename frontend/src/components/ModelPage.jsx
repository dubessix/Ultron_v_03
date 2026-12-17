import React, { useCallback, useEffect, useState } from 'react';
import { Loader2, RefreshCw } from 'lucide-react';
import { api } from '../api';

const PROVIDERS = [
  { id: 'groq', label: 'Groq — chat' },
  { id: 'gemini', label: 'Gemini — chat' },
  { id: 'nvidia', label: 'NVIDIA — chat' },
  { id: 'embedding', label: 'Embedding — memory' },
];

/**
 * Settings → Model: every model Ultron can use, the owner's candidate order and
 * the config validation result. Read-only on purpose — switching the active
 * model is a config.yaml / env change plus a backend restart, so this page never
 * pretends to hot-swap one.
 */
export default function ModelPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setBusy(true);
    setError('');
    try {
      setData(await api('/api/models'));
    } catch (err) {
      setError(err.message || 'Model list unavailable.');
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <div className="space-y-3 rounded-lg border border-white/[0.08] bg-black/15 p-3">
      <h3 className="text-[10px] font-bold uppercase tracking-wider text-white/60">Models</h3>
      <p className="text-[9px] leading-relaxed text-white/45">
        The effective model for each provider, plus the candidate order Ultron tries (environment variable, then
        config.yaml, then the built-in default). Switching the active model means editing config.yaml and restarting
        the backend — this page is a truthful view, not a fake hot-switch.
      </p>
      <div className="flex flex-wrap items-center gap-2">
        <button type="button" className="workspace-action" onClick={load} disabled={busy}>
          {busy ? <Loader2 size={12} className="animate-spin" aria-hidden="true" /> : <RefreshCw size={12} aria-hidden="true" />}
          Refresh
        </button>
        {data && (
          <span className="text-[9px] text-white/50">
            Primary: {data.primary_provider} · Secondary: {data.secondary_provider}
          </span>
        )}
      </div>

      {error && <p role="status" className="text-[9px] text-rose-300">{error}</p>}
      {!data && !error && <p className="text-[9px] text-white/40">Loading models…</p>}

      {data && (
        <>
          {!data.valid && (
            <div className="rounded border border-rose-400/30 bg-rose-500/10 p-2 text-[9px] text-rose-200">
              <p className="font-bold uppercase tracking-wider">Config problems</p>
              <ul className="mt-1 list-disc pl-4">
                {data.errors.map((item) => <li key={item}>{item}</li>)}
              </ul>
            </div>
          )}

          <div className="grid gap-2 sm:grid-cols-2">
            {PROVIDERS.map((provider) => {
              const item = data.providers?.[provider.id] || {};
              return (
                <div key={provider.id} className="rounded border border-white/[0.08] p-2">
                  <p className="text-[9px] font-bold uppercase text-white/60">{provider.label}</p>
                  <p className="mt-1 font-mono text-[10px] text-emerald-200">{item.model || '—'}</p>
                  {provider.id === 'embedding' && (
                    <p className="text-[9px] text-white/45">dimensions: {item.embedding_dims ?? '—'}</p>
                  )}
                  <p className="mt-0.5 text-[9px] text-white/45">
                    {item.configured ? 'A real key is configured.' : 'No real key configured.'}
                  </p>
                  {Array.isArray(item.candidates) && item.candidates.length > 1 && (
                    <details className="mt-1 text-[9px] text-white/45">
                      <summary className="cursor-pointer text-white/60">
                        Candidate order ({item.candidates.length})
                      </summary>
                      <ul className="mt-1 list-disc pl-4 font-mono text-white/50">
                        {item.candidates.map((candidate) => <li key={candidate}>{candidate}</li>)}
                      </ul>
                    </details>
                  )}
                </div>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}

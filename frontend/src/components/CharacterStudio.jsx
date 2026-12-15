import React, { useEffect, useState } from 'react';
import { Loader2, Plus, Sparkles, Trash2, UserRound } from 'lucide-react';
import { api } from '../api';

/**
 * Phase 2: owner-created personas. Ultron and Zora stay built-in and cannot be
 * deleted. A custom persona is a name, a voice hint and a fixed behaviour
 * instruction — not a new model and not new permissions.
 */
export default function CharacterStudio({ sessionId, activePersonality = 'ultron', onSelect }) {
  const [personas, setPersonas] = useState(null);
  const [form, setForm] = useState({ name: '', voice: '', theme: 'slate', personality_prompt: '' });
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState('');

  const load = async () => {
    try {
      const result = await api('/api/personas');
      setPersonas(result.personas || []);
    } catch (error) {
      setPersonas([]);
      setStatus(error.message || 'Personas unavailable.');
    }
  };

  useEffect(() => { load(); }, []);

  async function create(event) {
    event.preventDefault();
    if (!form.name.trim() || !form.personality_prompt.trim()) {
      setStatus('A name and a behaviour instruction are required.');
      return;
    }
    setBusy(true);
    setStatus('Creating…');
    try {
      const result = await api('/api/personas', { method: 'POST', body: JSON.stringify(form) });
      setForm({ name: '', voice: '', theme: 'slate', personality_prompt: '' });
      setStatus(`Created ${result.persona.name}. Select it to use it in chat.`);
      await load();
    } catch (error) {
      setStatus(error.message || 'Could not create the persona.');
    } finally {
      setBusy(false);
    }
  }

  async function remove(persona) {
    if (!window.confirm(`Delete the persona "${persona.name}"? Built-in assistants cannot be deleted.`)) return;
    setBusy(true);
    try {
      await api(`/api/personas/${encodeURIComponent(persona.id)}`, { method: 'DELETE' });
      setStatus(`Deleted ${persona.name}.`);
      await load();
    } catch (error) {
      setStatus(error.message || 'Delete failed.');
    } finally {
      setBusy(false);
    }
  }

  async function choose(persona) {
    if (!sessionId) {
      setStatus('No active chat session yet; send one message first.');
      return;
    }
    setBusy(true);
    setStatus('Switching…');
    try {
      const result = await api('/api/personality', {
        method: 'POST',
        body: JSON.stringify({ session_id: sessionId, personality: persona.id }),
      });
      if (!result.success) throw new Error('Persona was not accepted.');
      setStatus(`${persona.name} will answer the next turn.`);
      onSelect?.(result.personality);
    } catch (error) {
      setStatus(error.message || 'Could not select that persona.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label="Character studio" className="space-y-3">
      <p className="text-[10px] text-white/45">
        Ultron and Zora are built-in. You can add your own assistant with a name, a voice hint and a behaviour
        instruction. A persona changes how replies sound, not what the tools may do.
      </p>
      <div className="grid gap-2 sm:grid-cols-2">
        {(personas || []).map((persona) => (
          <article key={persona.id} className="rounded-lg border border-white/[0.08] bg-white/[0.02] p-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h3 className="flex items-center gap-1.5 text-[11px] font-bold text-white/85">
                  <UserRound size={12} aria-hidden="true" />
                  {persona.name}
                  {persona.builtin && <span className="rounded border border-white/10 px-1 text-[7px] uppercase text-white/40">built-in</span>}
                </h3>
                {persona.voice && <p className="mt-0.5 text-[9px] text-white/50">Voice: {persona.voice}</p>}
              </div>
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={() => choose(persona)}
                  disabled={busy || activePersonality === persona.id}
                  className="rounded border border-emerald-400/25 bg-emerald-500/10 px-2 py-1 text-[8px] font-bold uppercase text-emerald-200 hover:bg-emerald-500/15 disabled:opacity-40"
                >
                  {activePersonality === persona.id ? 'Active' : 'Select'}
                </button>
                {!persona.builtin && (
                  <button type="button" onClick={() => remove(persona)} disabled={busy} aria-label={`Delete ${persona.name}`} className="rounded border border-white/10 p-1 text-white/40 hover:text-rose-300">
                    <Trash2 size={11} aria-hidden="true" />
                  </button>
                )}
              </div>
            </div>
            <p className="mt-1.5 text-[9px] leading-relaxed text-white/55">{persona.personality_prompt}</p>
            </article>
          ))}
        </div>


      <form onSubmit={create} className="space-y-2 rounded-lg border border-white/[0.08] bg-black/15 p-3">
        <h3 className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-white/60">
          <Sparkles size={12} aria-hidden="true" /> Create your own
        </h3>
        <div className="grid gap-2 sm:grid-cols-2">
          <input
            value={form.name}
            onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))}
            maxLength={60}
            placeholder="Name (e.g. Friday)"
            aria-label="Persona name"
            className="uw-input"
          />
          <input
            value={form.voice}
            onChange={(event) => setForm((current) => ({ ...current, voice: event.target.value }))}
            maxLength={80}
            placeholder="Voice hint (e.g. warm, brisk)"
            aria-label="Persona voice"
            className="uw-input"
          />
        </div>
        <textarea
          value={form.personality_prompt}
          onChange={(event) => setForm((current) => ({ ...current, personality_prompt: event.target.value }))}
          maxLength={1200}
          rows={3}
          placeholder="How should this assistant behave? Keep it truthful and safe."
          aria-label="Persona behaviour"
          className="uw-input"
        />
        <button type="submit" className="workspace-action" disabled={busy}>
          {busy ? <Loader2 size={12} className="animate-spin" aria-hidden="true" /> : <Plus size={12} aria-hidden="true" />}
          Create persona
        </button>
      </form>
      <p role="status" className="text-[9px] text-white/50">{status}</p>
    </section>
  );
}

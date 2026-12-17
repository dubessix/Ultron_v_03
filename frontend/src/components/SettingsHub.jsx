import React, { useCallback, useEffect, useState } from 'react';
import { Eye, EyeOff, KeyRound, Loader2, Save } from 'lucide-react';
import { api } from '../api';
import AssistantSettings from './AssistantSettings';
import CharacterStudio from './CharacterStudio';
import ModelPage from './ModelPage';
import RemoteCall from './RemoteCall';

const TABS = ['General', 'Provider', 'Model', 'Character', 'Memory', 'Remote', 'Privacy', 'About'];

/**
 * Phase 4: one settings hub. Provider keys are stored in the local .env file
 * (owner-only permissions) and need a backend restart; the key itself is never
 * returned by the API. Until local token protection is enabled this remains a
 * trusted-single-user machine.
 */
export default function SettingsHub(props) {
  const [tab, setTab] = useState('General');
  const [providers, setProviders] = useState(null);
  const [providerStatus, setProviderStatus] = useState(null);
  const [form, setForm] = useState({ provider: 'groq', slot: 1, key: '' });
  const [showKey, setShowKey] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [remote, setRemote] = useState({ code: '', token: '', paired: false });
  const [remoteMessage, setRemoteMessage] = useState('');
  const [face, setFace] = useState(null);
  const [faceMessage, setFaceMessage] = useState('');

  const loadFace = useCallback(async () => {
    try {
      const result = await api('/api/face-lock/status');
      setFace(result.data);
    } catch (error) {
      setFaceMessage(error.message || 'Face lock status unavailable.');
    }
  }, []);

  async function enrollFace() {
    setFaceMessage('Look at the camera in good light…');
    try {
      const result = await api('/api/face-lock/enroll', { method: 'POST', body: JSON.stringify({ samples: 20 }) });
      setFace(result.data);
      setFaceMessage(result.error || (result.data?.enrolled ? `Enrolled with ${result.data.samples} local images.` : 'Enrolment failed.'));
    } catch (error) {
      setFaceMessage(error.message || 'Enrolment failed.');
    }
  }

  async function verifyFace() {
    setFaceMessage('Checking the camera…');
    try {
      const result = await api('/api/face-lock/verify', { method: 'POST' });
      const data = result.data || {};
      setFaceMessage(data.error || (data.match ? `Match (confidence ${data.confidence}).` : `No match (confidence ${data.confidence}).`));
    } catch (error) {
      setFaceMessage(error.message || 'Face check failed.');
    }
  }

  async function disableFace() {
    try {
      const result = await api('/api/face-lock', { method: 'DELETE' });
      setFace(result.data);
      setFaceMessage('Face lock disabled and local images deleted.');
    } catch (error) {
      setFaceMessage(error.message || 'Could not disable face lock.');
    }
  }

  useEffect(() => { loadFace(); }, [loadFace]);

  async function createRemoteSession() {
    setBusy(true);
    setRemoteMessage('');
    try {
      const result = await api('/api/remote/session', { method: 'POST', body: JSON.stringify({ project_id: 'personal' }) });
      setRemote({ code: result.data.code, token: result.data.token, paired: false });
      setRemoteMessage('Code created. The token is shown once — keep it private.');
    } catch (error) {
      setRemoteMessage(error.message || 'Could not create a remote code.');
    } finally {
      setBusy(false);
    }
  }

  async function verifyRemote() {
    setBusy(true);
    setRemoteMessage('');
    try {
      await api('/api/remote/verify', { method: 'POST', body: JSON.stringify({ code: remote.code, token: remote.token }) });
      setRemote((current) => ({ ...current, paired: true }));
      setRemoteMessage('This device is paired. A paired browser can use the remote chat relay.');
    } catch (error) {
      setRemoteMessage(error.message || 'Pairing was not accepted.');
    } finally {
      setBusy(false);
    }
  }

  const loadProviders = async () => {
    try {
      const [status, detail] = await Promise.all([api('/api/settings/provider-key'), api('/api/providers/status')]);
      setProviders(status.providers || {});
      setProviderStatus(detail.providers || {});
    } catch (error) {
      setMessage(error.message || 'Provider status unavailable.');
    }
  };

  useEffect(() => { loadProviders(); }, []);

  async function saveKey(event) {
    event.preventDefault();
    if (!form.key.trim()) {
      setMessage('Paste a key first. It is stored locally, never uploaded by this app.');
      return;
    }
    setBusy(true);
    setMessage('Saving locally…');
    try {
      const result = await api('/api/settings/provider-key', { method: 'POST', body: JSON.stringify(form) });
      setForm((current) => ({ ...current, key: '' }));
      setMessage(`Saved ${result.variable} locally. Restart the backend to use it; the key is never shown again.`);
      await loadProviders();
    } catch (error) {
      setMessage(error.message || 'Could not save the key.');
    } finally {
      setBusy(false);
    }
  }

  async function removeKey(provider, slot) {
    if (!window.confirm(`Remove the stored ${provider} key in slot ${slot}?`)) return;
    setBusy(true);
    try {
      await api(`/api/settings/provider-key?provider=${encodeURIComponent(provider)}&slot=${slot}`, { method: 'DELETE' });
      setMessage('Removed. Restart the backend for the change to take effect.');
      await loadProviders();
    } catch (error) {
      setMessage(error.message || 'Could not remove the key.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label="Settings hub" className="space-y-3">
      <div className="flex flex-wrap gap-1" role="tablist" aria-label="Settings sections">
        {TABS.map((name) => (
          <button
            key={name}
            role="tab"
            aria-selected={tab === name}
            onClick={() => setTab(name)}
            className={`rounded border px-2.5 py-1.5 text-[8px] font-bold uppercase tracking-wider ${tab === name ? 'border-emerald-400/30 bg-emerald-500/10 text-emerald-200' : 'border-white/10 bg-white/[0.03] text-white/50 hover:text-white/80'}`}
          >
            {name}
          </button>
        ))}
      </div>

      {tab === 'General' && (
        <AssistantSettings
          onRecognitionLanguage={props.onRecognitionLanguage}
          reduceOrbMotion={props.reduceOrbMotion}
          onReduceOrbMotion={props.onReduceOrbMotion}
          lastVoiceRequestMs={props.lastVoiceRequestMs}
        />
      )}

      {tab === 'Provider' && (
        <div className="space-y-3 rounded-lg border border-white/[0.08] bg-black/15 p-3">
          <h3 className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-white/60">
            <KeyRound size={12} aria-hidden="true" /> AI provider keys
          </h3>
          <p className="text-[9px] leading-relaxed text-white/45">
            Keys are written to this machine's .env file with owner-only permissions. The API never returns a key.
            A saved key needs a backend restart. If local token protection is off, any program running as you can
            still read that file — this is a trusted-single-user setup.
          </p>
          <div className="grid gap-2 sm:grid-cols-3">
            {['groq', 'gemini', 'nvidia'].map((name) => (
              <div key={name} className="rounded border border-white/[0.08] p-2">
                <p className="text-[9px] font-bold uppercase text-white/60">{name}</p>
                <p className="mt-0.5 text-[9px] text-white/45">
                  {providers?.[name]?.configured ? 'A real key is configured.' : 'No real key configured.'}
                </p>
                {providers?.[name]?.configured && (
                  <button type="button" onClick={() => removeKey(name, 1)} disabled={busy} className="mt-1 text-[8px] text-rose-300 hover:underline">
                    Remove slot 1 key
                  </button>
                )}
              </div>
            ))}
          </div>
          <form onSubmit={saveKey} className="grid gap-2 sm:grid-cols-4">
            <select value={form.provider} onChange={(e) => setForm((c) => ({ ...c, provider: e.target.value }))} className="uw-select" aria-label="Provider">
              <option value="groq">groq</option><option value="gemini">gemini</option><option value="nvidia">nvidia</option>
            </select>
            <input type="number" min="1" max="4" value={form.slot} onChange={(e) => setForm((c) => ({ ...c, slot: Number(e.target.value) }))} className="uw-input" aria-label="Key slot" />
            <span className="relative">
              <input
                type={showKey ? 'text' : 'password'}
                value={form.key}
                onChange={(e) => setForm((c) => ({ ...c, key: e.target.value }))}
                maxLength={400}
                placeholder="Paste key"
                aria-label="Provider key"
                className="uw-input w-full pr-8"
              />
              <button type="button" onClick={() => setShowKey((v) => !v)} aria-label={showKey ? 'Hide key' : 'Show key'} className="absolute right-2 top-2 text-white/40">
                {showKey ? <EyeOff size={12} aria-hidden="true" /> : <Eye size={12} aria-hidden="true" />}
              </button>
            </span>
            <button type="submit" className="workspace-action" disabled={busy}>
              {busy ? <Loader2 size={12} className="animate-spin" aria-hidden="true" /> : <Save size={12} aria-hidden="true" />}
              Save locally
            </button>
          </form>
          <p role="status" className="text-[9px] text-white/50">{message}</p>
        </div>
      )}

      {tab === 'Model' && <ModelPage />}

      {tab === 'Character' && (
        <CharacterStudio sessionId={props.sessionId} activePersonality={props.activePersonality} onSelect={props.onSelectPersona} />
      )}

      {tab === 'Remote' && (
        <div className="space-y-3 rounded-lg border border-white/[0.08] bg-black/15 p-3">
          <h3 className="text-[10px] font-bold uppercase tracking-wider text-white/60">Remote pairing (partial)</h3>
          <p className="text-[9px] leading-relaxed text-white/45">
            Create a short-lived code so another browser on this account can open a chat relay to this machine.
            This is <strong>not</strong> a phone call, not a mobile app and not end-to-end encrypted. Use it only with
            local token protection enabled and on a trusted network.
          </p>
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" className="workspace-action" onClick={createRemoteSession} disabled={busy}>Create pairing code</button>
            <button type="button" className="workspace-action" onClick={verifyRemote} disabled={busy || !remote.code}>Verify this device</button>
          </div>
          {remote.code && (
            <div className="rounded border border-white/[0.08] p-2 font-mono text-[10px] text-white/75">
              <p>Code: <strong>{remote.code}</strong></p>
              <p className="mt-1 break-all text-[8px] text-white/40">Token (shown once): {remote.token}</p>
              <p className="mt-1 text-[8px] text-white/40">{remote.paired ? 'Paired.' : 'Not verified yet.'}</p>
            </div>
          )}
          <p role="status" className="text-[9px] text-white/50">{remoteMessage}</p>
        </div>
      )}

      {tab === 'Remote' && <RemoteCall code={remote.code} token={remote.token} />}

      {tab === 'Memory' && (
        <div className="space-y-2 rounded-lg border border-white/[0.08] bg-black/15 p-3">
          <h3 className="text-[10px] font-bold uppercase tracking-wider text-white/60">Memory</h3>
          <p className="text-[9px] leading-relaxed text-white/45">
            Pause automatic learning, set a retention window, keep photo memories, correct or forget individual facts,
            and export everything. Open the Memory console to use these controls.
          </p>
          <button type="button" className="workspace-action" onClick={() => props.onOpenMemory?.()}>Open memory console</button>
        </div>
      )}

      {tab === 'Privacy' && (
        <>
        <div className="space-y-2 rounded-lg border border-white/[0.08] bg-black/15 p-3 text-[9px] leading-relaxed text-white/50">
          <h3 className="text-[10px] font-bold uppercase tracking-wider text-white/60">Privacy & truth</h3>
          <p>Memory, visual memories and provider keys stay on this machine. A provider key is required for real AI replies; until one is configured the assistant says so instead of pretending.</p>
          <p>Browser speech recognition may use the browser's own service. Local token protection is optional and can be enabled in config.yaml (security.require_auth).</p>
          <p>Deleting a memory does not prove removal from chat history, exports or backups.</p>
        </div>
        <div className="space-y-2 rounded-lg border border-white/[0.08] bg-black/15 p-3 text-[9px] leading-relaxed text-white/50">
          <h3 className="text-[10px] font-bold uppercase tracking-wider text-white/60">Face lock (local, experimental)</h3>
          <p>Face images stay on this machine and are never uploaded. LBPH is convenient unlocking, not a security control. Off until you enrol.</p>
          <p className="font-mono text-white/40">{face ? `Status: ${face.enrolled ? `enrolled (${face.samples} images)` : 'not enrolled'}` : 'Status: checking…'}</p>
          <div className="flex flex-wrap gap-2">
            <button type="button" className="workspace-action" onClick={enrollFace} disabled={busy}>Enrol from camera</button>
            <button type="button" className="workspace-action" onClick={verifyFace} disabled={busy || !face?.enrolled}>Check face</button>
            <button type="button" className="workspace-action" onClick={disableFace} disabled={busy || !face?.enrolled}>Disable</button>
          </div>
          {faceMessage && <p role="status" className="text-white/45">{faceMessage}</p>}
        </div>
        </>
      )}

      {tab === 'About' && (
        <div className="space-y-1 rounded-lg border border-white/[0.08] bg-black/15 p-3 text-[9px] leading-relaxed text-white/50">
          <h3 className="text-[10px] font-bold uppercase tracking-wider text-white/60">About this assistant</h3>
          <p>Ultron is the focused engineering partner; Zora is the calm study/planning companion. Both use the same tools, approvals and truth rules.</p>
          <p>Custom personas change wording, not permissions. No feature here claims feelings, hidden listening or proof of action without a real result.</p>
        </div>
      )}
    </section>
  );
}

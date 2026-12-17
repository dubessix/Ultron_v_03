import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { PROGRESS_KEY, readProgressPreferences } from '../progressPreferences';

// Reply language and browser speech recognition are different settings.
export default function AssistantSettings({ onRecognitionLanguage, reduceOrbMotion = false, onReduceOrbMotion, lastVoiceRequestMs = null }) {
  const [reply, setReply] = useState('');
  const [replyStyle, setReplyStyle] = useState('');
  const [recognition, setRecognition] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [progress, setProgress] = useState(() => readProgressPreferences());
  const [devices, setDevices] = useState(null);
  const [deviceStatus, setDeviceStatus] = useState('Not checked.');

  useEffect(() => {
    let active = true;
    Promise.all([api('/api/settings/ultron-language'), api('/api/voice/language'), api('/api/settings/reply-style')])
      .then(([r, v, style]) => { if (active) { setReply(r.language); setRecognition(v.language); setReplyStyle(style.style || 'natural'); } })
      .catch(() => { if (active) setMessage('Settings unavailable. Connect the backend and reopen Settings.'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  async function save(path, language, update) {
    setSaving(true); setMessage('Saving…');
    try {
      const result = await api(path, { method: 'POST', body: JSON.stringify({ language }) });
      if (!result.success || result.language !== language) throw new Error('Setting was not accepted.');
      update(result.language);
      if (path === '/api/voice/language') onRecognitionLanguage?.(result.language);
      setMessage('Saved.');
    } catch (_error) { setMessage('Save could not be confirmed. Reopen Settings to check.'); }
    finally { setSaving(false); }
  }

  async function saveReplyStyle(value) {
    setSaving(true); setMessage('Saving…');
    try {
      const result = await api('/api/settings/reply-style', { method: 'POST', body: JSON.stringify({ style: value }) });
      if (!result.success || result.style !== value) throw new Error('Setting was not accepted.');
      setReplyStyle(result.style); setMessage('Saved.');
    } catch (_error) { setMessage('Save could not be confirmed. Reopen Settings to check.'); }
    finally { setSaving(false); }
  }

  async function inspectAudioDevices() {
    if (!navigator.mediaDevices?.enumerateDevices) {
      setDeviceStatus('This browser does not expose audio device enumeration.');
      return;
    }
    setDeviceStatus('Checking browser-visible devices…');
    try {
      // Never call getUserMedia here: this inspection must not start the microphone.
      const list = await navigator.mediaDevices.enumerateDevices();
      setDevices(list.filter(item => item.kind === 'audioinput' || item.kind === 'audiooutput')
        .map(item => ({ kind: item.kind, label: item.label || 'Unnamed device (browser may require permission)' })));
      setDeviceStatus('Device list received. Presence does not prove that audio works.');
    } catch (_error) { setDevices(null); setDeviceStatus('Device information unavailable in this browser or context.'); }
  }

  function saveProgress(update) {
    const next = { ...progress, ...update };
    try {
      window.localStorage.setItem(PROGRESS_KEY, JSON.stringify(next));
      setProgress(next); setMessage('Spoken progress preference saved in this browser.');
    } catch (_error) { setMessage('Could not save spoken progress preference.'); }
  }

  const style = { display: 'grid', gap: '0.45rem', margin: '0.9rem 0', color: '#d8e9ed', fontSize: '12px' };
  const selectStyle = { background: '#122027', color: '#e5f6f5', padding: '0.5rem', border: '1px solid #45646b', borderRadius: '6px', maxWidth: '100%' };
  return <section aria-label="Assistant settings">
    <label style={style}>Ultron reply language
      <select aria-label="Ultron reply language" value={reply} disabled={loading || saving || !reply} style={selectStyle}
        onChange={e => save('/api/settings/ultron-language', e.target.value, setReply)}>
        {!reply && <option value="">Unavailable</option>}
        <option value="auto">Auto — match English, Hindi or Hinglish</option>
        <option value="english">English</option><option value="hindi">Hindi</option><option value="hinglish">Hinglish</option>
      </select>
      <span>For Ultron only. Zora keeps her existing personality and language behavior. AI language matching may vary.</span>
    </label>
    <label style={style}>Reply detail
      <select aria-label="Reply detail" value={replyStyle} disabled={loading || saving || !replyStyle} style={selectStyle}
        onChange={e => saveReplyStyle(e.target.value)}>
        {!replyStyle && <option value="">Unavailable</option>}
        <option value="natural">Natural</option><option value="concise">Concise</option><option value="detailed">Detailed</option>
      </select>
      <span>Applies to Ultron and Zora without changing their personalities. Actual replies depend on the model.</span>
    </label>
    <label style={style}>Microphone recognition language
      <select aria-label="Microphone recognition language" value={recognition} disabled={loading || saving || !recognition} style={selectStyle}
        onChange={e => save('/api/voice/language', e.target.value, setRecognition)}>
        {!recognition && <option value="">Unavailable</option>}
        <option value="en-IN">English (India)</option><option value="hi-IN">Hindi (India)</option>
        <option value="en-GB">English (UK)</option><option value="en-US">English (US)</option>
      </select>
      <span>Browser speech recognition uses one language at a time; this setting does not change the reply language or turn on the mic.</span>
    </label>
    <fieldset style={style}>
      <legend>Audio diagnostics</legend>
      <p>The browser may send recognition audio to its speech service. A local language model does not make speech recognition or synthesis offline. Microphone listening starts only through the existing voice controls.</p>
      <button type="button" onClick={inspectAudioDevices}>Show browser-visible audio devices</button>
      <p role="status">{deviceStatus}</p>
      {devices && <ul>{devices.map((device, index) => <li key={`${device.kind}-${index}`}>{device.kind === 'audioinput' ? 'Input' : 'Output'}: {device.label}</li>)}</ul>}
      <p>Last successful voice-chat HTTP round trip: {lastVoiceRequestMs == null ? 'not measured yet' : `${lastVoiceRequestMs} ms`}. This excludes wake detection, browser recognition, speech playback and failed requests; it is not an end-to-end latency measurement.</p>
      <p>This list does not select a device or request microphone permission. Choose input/output in your browser or XFCE sound settings; Web Speech may not allow app-level device selection.</p>
    </fieldset>
    <fieldset style={style}>
      <legend>Spoken work updates</legend>
      <label><input type="checkbox" checked={progress.enabled} onChange={e => saveProgress({ enabled: e.target.checked })} /> Speak tool progress while I work</label>
      <label><input type="checkbox" checked={progress.quietEnabled} onChange={e => saveProgress({ quietEnabled: e.target.checked })} /> Use quiet hours for tool progress</label>
      <label>Quiet start <input aria-label="Quiet start" type="time" value={progress.start} onChange={e => { if (e.target.value) saveProgress({ start: e.target.value }); }} /></label>
      <label>Quiet end <input aria-label="Quiet end" type="time" value={progress.end} onChange={e => { if (e.target.value) saveProgress({ end: e.target.value }); }} /></label>
      <span>Browser-local and device time. Equal start/end means no quiet window. This does not silence normal replies, reminders or alarms.</span>
    </fieldset>
    <label style={style}>Orb animation
      <select aria-label="Orb animation" value={reduceOrbMotion ? 'reduced' : 'system'} style={selectStyle} onChange={e => {
        const next = e.target.value === 'reduced';
        try {
          window.localStorage.setItem('ultron.reduceOrbMotion', next ? '1' : '0');
          onReduceOrbMotion?.(next);
          setMessage('Orb animation preference saved in this browser.');
        } catch (_error) { setMessage('Could not save the animation preference.'); }
      }}>
        <option value="system">Follow system setting</option><option value="reduced">Reduce motion</option>
      </select>
      <span>The system reduced-motion setting is always respected. This only changes the orb in this browser.</span>
    </label>
    <p role="status">{loading ? 'Loading settings…' : message}</p>
  </section>;
}

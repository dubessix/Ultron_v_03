import React, { useEffect, useRef, useState } from 'react';
import { ImagePlus, Loader2, Trash2 } from 'lucide-react';
import { api, apiBase, getLocalToken } from '../api';

/**
 * Phase 1: local visual memories. A photo plus a short caption stays on this
 * machine; it is sent to a model only when the owner opens that memory.
 */
export default function VisualMemories({ project = 'personal', accent = 'emerald' }) {
  const [items, setItems] = useState(null);
  const [caption, setCaption] = useState('');
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState('');
  const fileRef = useRef(null);
  const accentText = accent === 'pink' ? 'text-pink-300' : 'text-emerald-300';

  const load = async () => {
    try {
      const result = await api(`/api/memory/visual?project_id=${encodeURIComponent(project)}`);
      setItems(result.memories || []);
      setStatus('');
    } catch (error) {
      setItems([]);
      setStatus(error.message || 'Visual memories unavailable.');
    }
  };

  useEffect(() => { load(); }, [project]);

  async function upload(event) {
    event.preventDefault();
    if (!file || !caption.trim()) {
      setStatus('Choose an image and write a short caption.');
      return;
    }
    setBusy(true);
    setStatus('Storing locally…');
    try {
      const form = new FormData();
      form.append('file', file);
      form.append('caption', caption.trim());
      form.append('project_id', project);
      const token = getLocalToken();
      const response = await fetch(`${apiBase}/api/memory/visual`, {
        method: 'POST',
        body: form,
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || 'Upload failed.');
      setCaption('');
      setFile(null);
      if (fileRef.current) fileRef.current.value = '';
      setStatus('Saved on this device. It is not sent to any provider yet.');
      await load();
    } catch (error) {
      setStatus(error.message || 'Could not store the visual memory.');
    } finally {
      setBusy(false);
    }
  }

  async function remove(item) {
    if (!window.confirm(`Forget this visual memory? "${item.caption}"`)) return;
    setBusy(true);
    try {
      await api(`/api/memory/visual/${item.id}?project_id=${encodeURIComponent(project)}`, { method: 'DELETE' });
      setStatus('Deleted from this device.');
      await load();
    } catch (error) {
      setStatus(error.message || 'Delete failed.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label="Visual memories" className="space-y-2">
      <p className="text-[10px] text-white/45">
        Photos stay on this device with a short caption. A photo is sent to a model only when you open that memory later.
        Nothing here is uploaded automatically.
      </p>
      <form onSubmit={upload} className="flex flex-wrap items-center gap-2">
        <input
          ref={fileRef}
          type="file"
          accept="image/png,image/jpeg,image/webp,image/gif"
          onChange={(event) => setFile(event.target.files?.[0] || null)}
          className="max-w-[45%] text-[9px] text-white/60"
          aria-label="Choose a photo"
        />
        <input
          value={caption}
          onChange={(event) => setCaption(event.target.value)}
          maxLength={500}
          placeholder="Who is in it, what it shows, how it felt"
          className="uw-input min-w-0 flex-1"
          aria-label="Caption for the visual memory"
        />
        <button type="submit" className="workspace-action" disabled={busy}>
          {busy ? <Loader2 size={12} className="animate-spin" aria-hidden="true" /> : <ImagePlus size={12} aria-hidden="true" />}
          Keep photo
        </button>
      </form>
      <p role="status" className="text-[9px] text-white/50">{status}</p>
      {items === null ? (
        <p className="text-[10px] text-white/40">Loading…</p>
      ) : items.length === 0 ? (
        <p className="text-[10px] text-white/40">No visual memories yet.</p>
      ) : (
        <ul className="grid gap-2 sm:grid-cols-2">
          {items.map((item) => (
            <li key={item.id} className="rounded border border-white/10 bg-white/[0.02] p-2">
              <img src={item.image_url} alt={item.caption} className="h-24 w-full rounded object-cover" />
              <p className="mt-1 text-[9px] text-white/70">{item.caption}</p>
              <p className="text-[8px] text-white/35">{item.bytes} bytes · sha256 {item.sha256.slice(0, 12)}…</p>
              <button type="button" onClick={() => remove(item)} disabled={busy} className={`mt-1 inline-flex items-center gap-1 text-[8px] ${accentText} hover:underline`}>
                <Trash2 size={10} aria-hidden="true" /> Forget
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

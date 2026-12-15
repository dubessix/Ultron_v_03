import React, { useRef, useState } from 'react';
import { api } from '../api';

const escapeXml = value => String(value).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' }[c]));
// Preview and export share a small, bounded layout. Four or fewer steps flow
// horizontally like the approved concept; larger diagrams remain scrollable.
function diagramLayout(source) {
  const labels = source.split('\n').map(s => s.trim()).filter(Boolean).slice(0, 12).map(s => s.slice(0, 80));
  const horizontal = labels.length <= 4;
  const wrap = label => {
    const chunks = label.match(/.{1,24}(?:\s|$)|.{1,24}/g) || [label];
    return chunks.map(line => line.trim()).filter(Boolean).slice(0, 4);
  };
  const boxes = labels.map((label, i) => ({ label, lines: wrap(label), x: horizontal ? 15 + i * 180 : 25, y: horizontal ? 12 : 12 + i * 100 }));
  return { boxes, horizontal, width: horizontal ? Math.max(180, labels.length * 180) : 400, height: horizontal ? 100 : Math.max(100, labels.length * 100) };
}
function DiagramArt({ layout }) {
  const { boxes, horizontal, width, height } = layout;
  return <svg role="img" aria-label="Sequential diagram preview" viewBox={`0 0 ${width} ${height}`} className="draft-diagram">
    {boxes.map((box, i) => <g key={i}>
      <rect x={box.x} y={box.y} width={horizontal ? 150 : 350} height="72" rx="9" fill="#102a32" stroke="#5c978c" />
      <text x={box.x + (horizontal ? 75 : 175)} y={box.y + 36 - (box.lines.length - 1) * 7} textAnchor="middle" dominantBaseline="middle" fill="#e6f6f3" fontSize="11">
        {box.lines.map((line, j) => <tspan key={j} x={box.x + (horizontal ? 75 : 175)} dy={j === 0 ? 0 : 14}>{line}</tspan>)}
      </text>
      {i < boxes.length - 1 && (horizontal ? <path d={`M ${box.x + 153} 48 h 21 m -5 -5 l 5 5 -5 5`} stroke="#83b9b0" fill="none" /> : <path d={`M 200 ${box.y + 74} v 20 m -5 -5 l 5 5 5 -5`} stroke="#83b9b0" fill="none" />)}
    </g>)}
  </svg>;
}
export function diagramSvg(source) {
  const { boxes, horizontal, width, height } = diagramLayout(source);
  const blocks = boxes.map((box, i) => {
    const center = box.x + (horizontal ? 75 : 175);
    const lines = box.lines.map((line, j) => `<tspan x="${center}" dy="${j === 0 ? 0 : 14}">${escapeXml(line)}</tspan>`).join('');
    const arrow = i === boxes.length - 1 ? '' : horizontal ? `<path d="M ${box.x + 153} 48 h 21 m -5 -5 l 5 5 -5 5" stroke="#83b9b0" fill="none"/>` : `<path d="M 200 ${box.y + 74} v 20 m -5 -5 l 5 5 5 -5" stroke="#83b9b0" fill="none"/>`;
    return `<rect x="${box.x}" y="${box.y}" width="${horizontal ? 150 : 350}" height="72" rx="9" fill="#102a32" stroke="#5c978c"/><text x="${center}" y="${box.y + 36 - (box.lines.length - 1) * 7}" text-anchor="middle" dominant-baseline="middle" fill="#e6f6f3" font-family="sans-serif" font-size="11">${lines}</text>${arrow}`;
  }).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}"><rect width="100%" height="100%" fill="#09141b"/>${blocks}</svg>`;
}
function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const link = document.createElement('a'); link.href = url; link.download = name; document.body.appendChild(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// Phase 6: richer board — sections (#), decision nodes (?) and a grid/vertical
// layout. The plain sequential layout above stays the default and stays stable.
const NODE_COLORS = {
  section: { fill: '#0b1a20', stroke: '#3d6b74' },
  decision: { fill: '#2a2310', stroke: '#d9a441' },
  start: { fill: '#123d3c', stroke: '#6ee7b7' },
  end: { fill: '#1b2a33', stroke: '#93c5fd' },
  process: { fill: '#102a32', stroke: '#5c978c' },
};
function parseBoard(source) {
  return String(source || '').split('\n').map(line => line.trim()).filter(Boolean).slice(0, 24).map(line => {
    const text = line.slice(0, 80);
    if (text.startsWith('#')) return { label: text.replace(/^#+\s*/, ''), kind: 'section' };
    if (text.startsWith('?') || /^(start|begin)\s+.*\?$/i.test(text)) return { label: text.replace(/^\?+\s*/, '').replace(/^(start|begin)\s*/i, ''), kind: 'decision' };
    if (/^(start|begin)\b/i.test(text)) return { label: text.replace(/^(start|begin)\s*/i, ''), kind: 'start' };
    if (/^(end|finish|done)\b/i.test(text)) return { label: text.replace(/^(end|finish|done)\s*/i, ''), kind: 'end' };
    return { label: text, kind: 'process' };
  });
}
function boardLayout(source, mode = 'vertical') {
  const items = parseBoard(source);
  const steps = items.filter(item => item.kind !== 'section').length;
  const wrap = label => (label.match(/.{1,26}(?:\s|$)|.{1,26}/g) || [label]).map(s => s.trim()).filter(Boolean).slice(0, 4);
  const boxes = [];
  let y = 12;
  let x = 25;
  let column = 0;
  items.forEach(item => {
    if (item.kind === 'section') {
      if (boxes.length) { y += 12; x = 25; column = 0; }
      boxes.push({ ...item, lines: [item.label], x: 15, y, width: 370, height: 30, band: true });
      y += 38;
      return;
    }
    if (mode === 'grid' && column >= 3) { column = 0; x = 25; y += 104; }
    const width = mode === 'grid' ? 160 : 350;
    boxes.push({ ...item, lines: wrap(item.label), x, y, width, height: item.kind === 'decision' ? 78 : 72 });
    column += 1;
    if (mode === 'grid') { x += width + 16; }
    else { y += item.kind === 'decision' ? 106 : 100; }
  });
  const width = mode === 'grid' ? Math.max(200, 25 + 4 * 176) : 400;
  return { boxes, mode, width, steps, height: Math.max(100, y + 20) };
}
function BoardArt({ layout }) {
  const { boxes, width, height, mode, steps } = layout;
  return <svg role="img" aria-label={`Board diagram, ${steps} steps`} viewBox={`0 0 ${width} ${height}`} className="draft-diagram">
    {boxes.map((box, i) => {
      const colors = NODE_COLORS[box.kind] || NODE_COLORS.process;
      const center = box.x + box.width / 2;
      const previous = boxes[i - 1];
      const arrow = !box.band && previous && previous.kind !== 'section' && !previous.band ? (mode === 'grid'
        ? <path d={`M ${previous.x + previous.width + 4} ${previous.y + previous.height / 2} h 9 m -4 -4 l 4 4 -4 4`} stroke="#83b9b0" fill="none" />
        : <path d={`M ${center} ${previous.y + previous.height + 2} v 15 m -5 -5 l 5 5 5 -5`} stroke="#83b9b0" fill="none" />) : null;
      return <g key={i}>
        {arrow}
        {box.band
          ? <><rect x={box.x} y={box.y} width={box.width} height={box.height} rx="4" fill={colors.fill} stroke={colors.stroke} strokeDasharray="4 3" /><text x={box.x + 10} y={box.y + 20} fill="#9fd8d0" fontSize="11" fontWeight="600">SECTION · {escapeXml(box.label)}</text></>
          : <><rect x={box.x} y={box.y} width={box.width} height={box.height} rx={box.kind === 'decision' ? 4 : 9} fill={colors.fill} stroke={colors.stroke} />
             <text x={box.x + box.width - 8} y={box.y + 14} textAnchor="end" fill={colors.stroke} fontSize="8" fontFamily="sans-serif" letterSpacing="1">{box.kind === 'decision' ? 'DECISION' : box.kind.toUpperCase()}</text>
             <text x={center} y={box.y + box.height / 2 - (box.lines.length - 1) * 7} textAnchor="middle" dominantBaseline="middle" fill="#e6f6f3" fontSize="11">
               {box.lines.map((line, j) => <tspan key={j} x={center} dy={j === 0 ? 0 : 14}>{escapeXml(line)}</tspan>)}
             </text></>}
      </g>;
    })}
  </svg>;
}
export function boardSvg(source, mode = 'vertical') {
  const { boxes, width, height } = boardLayout(source, mode);
  const blocks = boxes.map((box, i) => {
    const colors = NODE_COLORS[box.kind] || NODE_COLORS.process;
    const center = box.x + box.width / 2;
    const previous = boxes[i - 1];
    const isSection = box.kind === 'section' || box.band;
    const arrow = !isSection && previous && previous.kind !== 'section' && !previous.band
      ? (mode === 'grid'
          ? `<path d="M ${previous.x + previous.width + 4} ${previous.y + previous.height / 2} h 9 m -4 -4 l 4 4 -4 4" stroke="#83b9b0" fill="none"/>`
          : `<path d="M ${center} ${previous.y + previous.height + 2} v 15 m -5 -5 l 5 5 5 -5" stroke="#83b9b0" fill="none"/>`)
      : '';
    const label = box.lines.map((line, j) => `<tspan x="${center}" dy="${j === 0 ? 0 : 14}">${escapeXml(line)}</tspan>`).join('');
    const rect = box.band
      ? `<rect x="${box.x}" y="${box.y}" width="${box.width}" height="${box.height}" rx="4" fill="${colors.fill}" stroke="${colors.stroke}" stroke-dasharray="4 3"/><text x="${box.x + 10}" y="${box.y + 20}" fill="#9fd8d0" font-family="sans-serif" font-size="11" font-weight="600">SECTION · ${escapeXml(box.label)}</text>`
      : `<rect x="${box.x}" y="${box.y}" width="${box.width}" height="${box.height}" rx="${box.kind === 'decision' ? 4 : 9}" fill="${colors.fill}" stroke="${colors.stroke}"/><text x="${box.x + box.width - 8}" y="${box.y + 14}" text-anchor="end" fill="${colors.stroke}" font-family="sans-serif" font-size="8" letter-spacing="1">${box.kind === 'decision' ? 'DECISION' : box.kind.toUpperCase()}</text><text x="${center}" y="${box.y + box.height / 2 - (box.lines.length - 1) * 7}" text-anchor="middle" dominant-baseline="middle" fill="#e6f6f3" font-family="sans-serif" font-size="11">${label}</text>`;
    return arrow + rect;
  }).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}"><rect width="100%" height="100%" fill="#09141b"/>${blocks}</svg>`;
}
function downloadPng(source, mode) {
  const svg = boardSvg(source, mode);
  const url = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml;charset=utf-8' }));
  const image = new Image();
  image.onload = () => {
    try {
      const canvas = document.createElement('canvas');
      canvas.width = Math.max(1, image.width * 2);
      canvas.height = Math.max(1, image.height * 2);
      const context = canvas.getContext('2d');
      if (!context) throw new Error('no canvas context');
      context.fillStyle = '#09141b';
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.drawImage(image, 0, 0, canvas.width, canvas.height);
      canvas.toBlob(blob => {
        if (blob) {
          const pngUrl = URL.createObjectURL(blob);
          const link = document.createElement('a'); link.href = pngUrl; link.download = 'ultron-diagram.png';
          document.body.appendChild(link); link.click(); link.remove();
          setTimeout(() => URL.revokeObjectURL(pngUrl), 1000);
        }
      }, 'image/png');
    } catch { /* canvas unavailable; the SVG download still works */ }
    URL.revokeObjectURL(url);
  };
  image.onerror = () => URL.revokeObjectURL(url);
  image.src = url;
}

function LocalDraftControls({ label, storageKey, value, onRestore }) {
  const [message, setMessage] = useState('');
  const save = () => {
    try {
      if (localStorage.getItem(storageKey) !== null && !window.confirm(`Replace the saved ${label.toLowerCase()} on this browser?`)) return;
      localStorage.setItem(storageKey, value);
      setMessage('Saved in this browser on this device.');
    } catch { setMessage('Browser storage unavailable or full. Your current draft is unchanged.'); }
  };
  const restore = () => {
    try {
      const saved = localStorage.getItem(storageKey);
      if (saved === null) { setMessage('No saved draft was found in this browser.'); return; }
      if (value && !window.confirm('Replace the current unsaved draft with the saved draft?')) return;
      onRestore(saved); setMessage('Saved browser draft restored.');
    } catch { setMessage('Browser storage is unavailable. Your current draft is unchanged.'); }
  };
  return <div><button type="button" className="workspace-action" disabled={!value.trim()} onClick={save}>Save {label} in browser</button><button type="button" className="workspace-action" onClick={restore}>Restore saved {label.toLowerCase()}</button><p className="workspace-hint">Browser storage is local to this browser profile and is not encrypted by Ultron. Do not save secrets. It is not a project file or backup.</p>{message && <p role="status">{message}</p>}</div>;
}

function OpenTextFile({ label, current, onOpen, limit = 1024 * 1024 }) {
  const [message, setMessage] = useState('');
  const open = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (file.size > limit) { setMessage('File is too large. The current draft is unchanged.'); return; }
    if (current && !window.confirm('Replace the current draft with the selected file?')) return;
    try {
      const text = await file.text();
      if (text.includes('\0')) { setMessage('This is not a supported plain text file.'); return; }
      onOpen(text); setMessage(`Opened ${file.name} in this editor; original file was not changed.`);
    } catch { setMessage('Could not read the selected file. The current draft is unchanged.'); }
  };
  return <div><label htmlFor={`open-${label}`}>Open {label.toLowerCase()} text file</label><input id={`open-${label}`} type="file" accept=".txt,.md,text/plain,text/markdown" onChange={open} />{message && <p role="status">{message}</p>}</div>;
}

export function DiagramDraft() {
  const [source, setSource] = useState('');
  const sourceRef = useRef(source);
  sourceRef.current = source;
  const [description, setDescription] = useState('');
  const [generating, setGenerating] = useState(false);
  const [generationMessage, setGenerationMessage] = useState('');
  const generateSteps = async () => {
    const prompt = description.trim();
    if (!prompt || generating) return;
    if (sourceRef.current.trim() && !window.confirm('Replace your current diagram steps with AI suggestions?')) return;
    const original = sourceRef.current;
    setGenerating(true); setGenerationMessage('Asking the configured AI provider…');
    try {
      const result = await api('/api/visual/flowchart', { method: 'POST', body: JSON.stringify({ description: prompt }) });
      if (!result.success || !Array.isArray(result.steps) || result.steps.length < 2 || result.steps.length > 12 || result.steps.some(step => typeof step !== 'string' || !step.trim() || step.length > 80 || /[\r\n]/.test(step))) throw new Error('Invalid response');
      if (sourceRef.current !== original) { setGenerationMessage('Your diagram changed while AI was working, so it was not replaced.'); return; }
      setSource(result.steps.join('\n'));
      setGenerationMessage('');
    } catch (_error) { setGenerationMessage('AI generation unavailable or invalid. Your current steps were not changed.'); }
    finally { setGenerating(false); }
  };
  const [mode, setMode] = useState('vertical');
  const layout = boardLayout(source, mode);
  const labels = layout.boxes;
  return <div className="draft-workspace board-workspace">
    <form className="board-ai" onSubmit={event => { event.preventDefault(); generateSteps(); }}>
      <label htmlFor="diagram-description">Ask to draw</label>
      <div className="board-ai-row"><input id="diagram-description" aria-label="Describe a flowchart" value={description} maxLength={1000} onChange={e => setDescription(e.target.value)} placeholder="Describe a flowchart…" />
        <button type="submit" className="board-create" disabled={generating || !description.trim()}>{generating ? 'Creating…' : 'Create'}</button></div>
      <p className="board-privacy">May be sent to an AI provider. No secrets, please.</p>
      {generationMessage && <p role="status" className="board-message">{generationMessage}</p>}
    </form>
    <div className="board-preview" aria-label="Diagram board">
      {labels.length ? <><div className="board-preview-heading">YOUR BOARD <span>{layout.steps} steps · {mode}</span></div><BoardArt layout={layout} /></> : <div className="board-blank" aria-label="Empty board"><svg aria-hidden="true" viewBox="0 0 180 150" fill="none" stroke="currentColor" strokeWidth="1.2"><path d="M10 48L90 8l80 40-80 40L10 48z M10 74l80 40 80-40 M10 100l80 40 80-40"/><circle cx="90" cy="48" r="12" fill="#123d3c"/></svg><span>Your visual appears here</span></div>}
    </div>
    <div className="board-toolbar">
      <div className="board-layout" role="group" aria-label="Board layout">
        {['vertical', 'grid'].map(option => <button type="button" key={option} className="workspace-action" aria-pressed={mode === option} onClick={() => setMode(option)}>{option === 'vertical' ? 'Vertical flow' : 'Grid'}</button>)}
      </div>
      {labels.length > 0 && <button className="workspace-action" onClick={() => download('ultron-diagram.svg', boardSvg(source, mode), 'image/svg+xml')}>Download SVG</button>}
      {labels.length > 0 && <button className="workspace-action" onClick={() => downloadPng(source, mode)}>Download PNG</button>}
      <details className="board-details"><summary>Edit &amp; save</summary>
        <div className="board-editor">
          <label htmlFor="diagram-steps">Diagram steps</label>
          <textarea id="diagram-steps" value={source} maxLength={1000} onChange={e => setSource(e.target.value)} placeholder={'Request\nReview\nBuild'} />
        </div>
        <button className="workspace-action" disabled={!labels.length} onClick={() => download('ultron-diagram-steps.txt', source, 'text/plain;charset=utf-8')}>Download editable steps</button>
        <OpenTextFile label="Diagram" current={source} onOpen={text => setSource(text.slice(0, 1000))} limit={1000} />
        <LocalDraftControls label="Diagram" storageKey="ultron.v3.diagramDraft" value={source} onRestore={setSource} />
        <p className="workspace-hint">Unsaved drafts clear on reload. Voice-to-board is not connected. AI suggestions do not inspect files or run commands.</p>
      </details>
    </div>
  </div>;
}
export function WritingDraft() {
  const [text, setText] = useState('');
  return <div className="draft-workspace"><p>Write or paste a draft here. This editor does not automatically save to a project; choose an explicit download or browser save.</p>
    <label htmlFor="writing-draft">Writing draft</label><textarea id="writing-draft" value={text} onChange={e => setText(e.target.value)} placeholder="Start writing…" />
    <button className="workspace-action" disabled={!text.trim()} onClick={() => download('ultron-draft.txt', text, 'text/plain;charset=utf-8')}>Download text</button>
    <OpenTextFile label="Draft" current={text} onOpen={setText} />
    <LocalDraftControls label="Draft" storageKey="ultron.v3.writingDraft" value={text} onRestore={setText} />
    <p className="workspace-hint">The browser controls the download destination. Reloading clears a draft that was not saved in this browser.</p>
  </div>;
}

import React, { useEffect, useState } from 'react';
import { api, executeTool } from '../api';

const ROUTINE_STATES = {
  may_run: 'May run without a further approval',
  requires_approval_or_skipped: 'Requires approval; routine currently skips this step',
  other_os: 'Skipped on this OS', blocked: 'Blocked in routines', unavailable: 'Tool unavailable', invalid: 'Invalid step',
};

/** Git status and informational routine previews through existing tools. */
export default function DeveloperMission({ toggleWidget, projectId = 'personal', onChooseProject, projectSwitchDisabled = false }) {
  const [projects, setProjects] = useState(null);
  const [projectError, setProjectError] = useState('Loading configured projects…');
  useEffect(() => {
    let active = true;
    api('/api/projects').then(result => {
      if (!Array.isArray(result?.projects)) throw new Error('Invalid project list');
      if (active) { setProjects(result.projects); setProjectError(''); }
    }).catch(() => { if (active) setProjectError('Project list unavailable; no new selection applied.'); });
    return () => { active = false; };
  }, []);
  const [path, setPath] = useState('.');
  const [status, setStatus] = useState(null);
  const [gitLoading, setGitLoading] = useState(false);
  const [gitMessage, setGitMessage] = useState('Not checked.');
  const [routines, setRoutines] = useState(null);
  const [selected, setSelected] = useState('');
  const [preview, setPreview] = useState(null);
  const [routineBusy, setRoutineBusy] = useState(false);
  const [routineMessage, setRoutineMessage] = useState('Not loaded.');

  async function inspect(event) {
    event.preventDefault(); setGitLoading(true); setStatus(null); setGitMessage('Checking Git status…');
    try {
      const result = await executeTool('git_status', { directory: path.trim() || '.' }, { sessionId: 'mission_git' });
      if (!result?.success || !Array.isArray(result?.data?.uncommitted_files)) throw new Error(result?.error || 'Invalid Git result');
      setStatus(result.data); setGitMessage('Git status returned by the existing tool.');
    } catch (error) { setGitMessage(`Unavailable: ${error.message || 'Git status failed'}`); }
    finally { setGitLoading(false); }
  }

  async function loadRoutines() {
    setRoutineBusy(true); setPreview(null); setRoutineMessage('Loading routines…');
    try {
      const result = await executeTool('routine', { action: 'list' }, { sessionId: 'mission_routines' });
      if (!result?.success || !result.data?.routines || typeof result.data.routines !== 'object') throw new Error(result?.error || 'Unavailable');
      const names = Object.keys(result.data.routines);
      setRoutines(names); setSelected(names[0] || ''); setRoutineMessage(names.length ? 'Select a routine to preview.' : 'No saved routines.');
    } catch (error) { setRoutines(null); setRoutineMessage(`Unavailable: ${error.message || 'Cannot load routines'}`); }
    finally { setRoutineBusy(false); }
  }

  async function previewRoutine() {
    if (!selected) return;
    setRoutineBusy(true); setPreview(null); setRoutineMessage('Loading preview…');
    try {
      const result = await executeTool('routine', { action: 'preview', name: selected }, { sessionId: 'mission_routines' });
      if (!result?.success || !Array.isArray(result?.data?.steps)) throw new Error(result?.error || 'Invalid preview');
      setPreview(result.data); setRoutineMessage('Preview only; no routine step was run.');
    } catch (error) { setRoutineMessage(`Preview unavailable: ${error.message || 'Cannot preview'}`); }
    finally { setRoutineBusy(false); }
  }

  return <section aria-label="Developer mission" className="space-y-3">
    <p>Inspect → plan → approve → act → verify. This panel reads Git status and previews routines; actual edits and tests remain in existing chat/tools. Loading routines can create the default file.</p>
    <section aria-label="Active project" className="rounded border border-white/10 p-3">
      <label htmlFor="mission-project">Project for new chat turns</label>
      <select id="mission-project" className="uw-select" value={projectId} disabled={!projects || projectSwitchDisabled}
        onChange={e => onChooseProject?.(e.target.value)}>
        {!projects?.some(item => item.project_id === projectId) && <option value={projectId}>Current: {projectId} (not validated)</option>}
        {projects?.map(item => <option key={item.project_id} value={item.project_id}>{item.project_id}</option>)}
      </select>
      <p>Canonical root: {projects?.find(item => item.project_id === projectId)?.path || 'Unavailable'}</p>
      <p>Changing project starts a new chat session and clears this view; prior conversations remain stored. Existing approvals must be resolved first. Memory and separate widgets do not automatically switch scope. This is not read-only isolation.</p>
      {projectError && <p role="status">{projectError}</p>}
    </section>
    <form onSubmit={inspect} className="space-y-2">
      <label htmlFor="mission-repo">Folder for Git status only</label>
      <input id="mission-repo" className="uw-input" value={path} onChange={e => setPath(e.target.value)} maxLength={1000} />
      <button className="workspace-action" disabled={gitLoading}>Check Git status</button>
      <p>This Git-status field is independent of the selected chat project. Existing path guards still apply.</p>
    </form>
    <div role="status">{gitMessage}</div>
    {status && <section aria-label="Git result" className="rounded border border-white/10 p-2">
      <p>Folder: {status.directory || 'Not reported'}</p><p>Branch: {status.branch || 'Not reported'}</p>
      <p>Changed paths shown: {status.uncommitted_files.length} (up to 50)</p>
      <ul>{status.uncommitted_files.map((file, i) => <li key={`${file}-${i}`}>{file}</li>)}</ul>
      <p>Tests: not run by this panel.</p>
    </section>}
    <button type="button" className="workspace-action" onClick={() => toggleWidget?.('coding')}>Toggle coding tool</button>
    <section aria-label="Routine preview" className="rounded border border-white/10 p-3">
      <h3>Routine preview</h3><p>Preview is informational, not authorization. Routine contents can change before execution. Arguments are not displayed, but labels come from the routine file and may contain sensitive text; inspect routines.yaml for exact values. Loading may create the default routines file if it does not exist.</p>
      <button type="button" className="workspace-action" disabled={routineBusy} onClick={loadRoutines}>Load routine names</button>
      {routines?.length > 0 && <><label htmlFor="mission-routine">Routine</label><select id="mission-routine" className="uw-select" value={selected} onChange={e => { setSelected(e.target.value); setPreview(null); }}>
        {routines.map(name => <option key={name} value={name}>{name}</option>)}
      </select><button type="button" className="workspace-action" disabled={routineBusy} onClick={previewRoutine}>Preview routine</button></>}
      <p role="status">{routineMessage}</p>
      {preview && <ol>{preview.steps.map(step => <li key={step.number}>{step.number}. {step.label} · {step.tool || 'No tool'} — {ROUTINE_STATES[step.status] || 'Unknown'}</li>)}</ol>}
      {preview?.ignored_steps > 0 && <p>{preview.ignored_steps} invalid or other-OS entries ignored, as by the runner.</p>}
      {preview?.truncated && <p>Only the first 20 runnable entries are shown, matching the routine limit.</p>}
      <p>Some policy decisions depend on execution-time checks. Existing routine execution may run low-risk steps immediately and skip steps requiring approval.</p>
    </section>
  </section>;
}

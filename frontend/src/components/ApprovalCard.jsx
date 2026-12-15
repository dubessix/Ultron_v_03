import React from 'react';

// Render only backend-provided safe metadata. Never expose the token or raw arguments.
export default function ApprovalCard({ action, busy, onApprove, onCancel }) {
  if (!action?.confirmation_token) return null;
  const fields = ['command', 'cwd', 'directory', 'filepath', 'folderpath', 'source_path', 'destination_path', 'action', 'task_id', 'project_name', 'url', 'save_path', 'backup_path', 'repo_name', 'image_path', 'question', 'image_sha256'];
  const summary = action.summary || {};
  return <section className="approval-card" aria-label="Action approval" aria-live="polite" aria-busy={Boolean(busy)}>
    <div className="approval-heading"><strong>{busy ? 'Action in progress' : 'Your approval is required'}</strong><span>{action.tool_id || 'Pending action'}</span></div>
    <p>{action.message || 'Review this exact action before continuing.'}</p>
    <dl>{fields.filter(key => typeof summary[key] === 'string').map(key => <React.Fragment key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{summary[key]}</dd></React.Fragment>)}</dl>
    {action.tool_id === 'screenshot' && <p className="approval-hint">{summary.image_path
      ? 'This sends the selected file to Google Gemini. Provider retention is outside Ultron’s control. Review the image first. A changed image must be approved again.'
      : 'This captures the screen and saves a local file. The file remains on disk until you delete it. No cloud image analysis is included in this capture approval.'}</p>}
    <p className="approval-hint">{Number.isFinite(action.expires_in_seconds) ? `Approval expires in up to ${Math.ceil(action.expires_in_seconds / 60)} minute(s) from when it was issued. ` : ''}Approve this stored action once. You can say “yes” or “no” with the microphone enabled. Stop cannot undo completed changes.</p>
    <div className="approval-buttons"><button type="button" onClick={() => onApprove?.()} disabled={busy} aria-label="Yes, do it">{busy ? 'Waiting for outcome…' : 'Yes, do it'}</button><button type="button" onClick={() => onCancel?.()} disabled={busy} aria-label="No, cancel">No, cancel</button></div>
  </section>;
}

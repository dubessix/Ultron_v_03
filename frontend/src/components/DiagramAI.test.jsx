// @vitest-environment jsdom
import React from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { DiagramDraft } from './DraftWorkspaces';
vi.mock('../api', () => ({ api: vi.fn() }));
import { api } from '../api';

beforeEach(() => { api.mockReset(); });
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

describe('AI-assisted local flowchart', () => {
  it('only sends the description on explicit click and renders editable suggestions', async () => {
    api.mockResolvedValue({ success: true, steps: ['Plan', 'Build', 'Verify'] });
    render(<DiagramDraft />);
    fireEvent.change(screen.getByLabelText('Describe a flowchart'), { target: { value: 'Make a workflow' } });
    expect(api).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Create' }));
    await waitFor(() => expect(screen.getByLabelText('Diagram steps').value).toBe('Plan\nBuild\nVerify'));
    expect(api).toHaveBeenCalledWith('/api/visual/flowchart', expect.objectContaining({ method: 'POST', body: JSON.stringify({ description: 'Make a workflow' }) }));
    expect(screen.getByRole('img', { name: 'Board diagram, 3 steps' })).toBeTruthy();
  });
  it('does not replace an existing draft when confirmation is denied', () => {
    render(<DiagramDraft />);
    fireEvent.change(screen.getByLabelText('Diagram steps'), { target: { value: 'Keep my work' } });
    fireEvent.change(screen.getByLabelText('Describe a flowchart'), { target: { value: 'New flow' } });
    vi.spyOn(window, 'confirm').mockReturnValue(false);
    fireEvent.click(screen.getByRole('button', { name: 'Create' }));
    expect(api).not.toHaveBeenCalled();
    expect(screen.getByLabelText('Diagram steps').value).toBe('Keep my work');
  });
  it('does not overwrite edits made while an AI request is in flight', async () => {
    let finish;
    api.mockImplementation(() => new Promise(resolve => { finish = resolve; }));
    render(<DiagramDraft />);
    fireEvent.change(screen.getByLabelText('Describe a flowchart'), { target: { value: 'Example flow' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create' }));
    fireEvent.change(screen.getByLabelText('Diagram steps'), { target: { value: 'A fresh manual draft' } });
    finish({ success: true, steps: ['First', 'Second'] });
    await waitFor(() => expect(screen.getByText(/changed while AI was working/)).toBeTruthy());
    expect(screen.getByLabelText('Diagram steps').value).toBe('A fresh manual draft');
  });
  it('preserves a draft if the provider fails', async () => {
    api.mockRejectedValue(new Error('offline'));
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    render(<DiagramDraft />);
    fireEvent.change(screen.getByLabelText('Diagram steps'), { target: { value: 'Do not lose this' } });
    fireEvent.change(screen.getByLabelText('Describe a flowchart'), { target: { value: 'New flow' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create' }));
    await waitFor(() => expect(screen.getByText(/AI generation unavailable/)).toBeTruthy());
    expect(screen.getByLabelText('Diagram steps').value).toBe('Do not lose this');
  });
});

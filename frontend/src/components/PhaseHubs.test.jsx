// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, cleanup, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import SkillsLibrary from './SkillsLibrary';
import CharacterStudio from './CharacterStudio';
import SettingsHub from './SettingsHub';
import VisualMemories from './VisualMemories';
import PairGate from './PairGate';

const api = vi.fn(() => Promise.resolve({}));
const setLocalToken = vi.fn();
vi.mock('../api', () => ({
  api: (...args) => api(...args),
  apiBase: 'http://127.0.0.1:8000',
  getLocalToken: () => '',
  setLocalToken: (...args) => setLocalToken(...args),
  withToken: (url) => url,
}));

afterEach(cleanup);
beforeEach(() => {
  api.mockReset();
  setLocalToken.mockClear();
  api.mockResolvedValue({});
});

describe('Phase 1-5 hubs', () => {
  it('lists real skill cards and sends a request to chat instead of running anything', async () => {
    api.mockResolvedValue({
      success: true,
      summary: { total: 2, requires_approval_or_higher: 1 },
      skills: [
        { id: 'notes', name: 'Notes', description: 'Save a note', category: 'notes', category_label: 'Notes', risk: { level: 1, label: 'Write', note: 'Creates local content.' }, tags: [] },
        { id: 'system', name: 'System', description: 'Read metrics', category: 'system', category_label: 'System', risk: { level: 0, label: 'Read-only', note: 'Reads only.' }, tags: [] },
      ],
    });
    const use = vi.fn();
    render(<SkillsLibrary onUseSkill={use} />);
    await screen.findByText(/2 registered capabilities/);
    expect(screen.getAllByText('Notes').length).toBeGreaterThan(0);
    fireEvent.click(screen.getAllByRole('button', { name: 'Use in chat' })[0]);
    expect(use).toHaveBeenCalledWith(expect.objectContaining({ id: 'notes' }));
  });

  it('creates a custom persona but never deletes built-ins', async () => {
    api.mockImplementation((path, options) => {
      if (path === '/api/personas' && options?.method === 'POST') {
        return Promise.resolve({ success: true, persona: { id: 'friday', name: 'Friday' } });
      }
      if (path === '/api/personas') {
        return Promise.resolve({ success: true, personas: [
          { id: 'ultron', name: 'Ultron', builtin: true, voice: '', personality_prompt: 'Built-in.' },
          { id: 'friday', name: 'Friday', builtin: false, voice: 'brisk', personality_prompt: 'Short.' },
        ] });
      }
      return Promise.resolve({ success: true });
    });
    render(<CharacterStudio sessionId="s1" activePersonality="ultron" onSelect={vi.fn()} />);
    expect(await screen.findByText('Ultron')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Delete Ultron' })).toBeNull();
    fireEvent.change(screen.getByLabelText('Persona name'), { target: { value: 'Friday' } });
    fireEvent.change(screen.getByLabelText('Persona behaviour'), { target: { value: 'Be brief.' } });
    fireEvent.click(screen.getByRole('button', { name: /Create persona/ }));
    await waitFor(() => expect(api).toHaveBeenCalledWith('/api/personas', expect.objectContaining({ method: 'POST' })));
  });

  it('shows the provider tab and saves a key locally without displaying it again', async () => {
    api.mockImplementation((path) => {
      if (path === '/api/settings/provider-key') return Promise.resolve({ success: true, providers: { groq: { configured: false } } });
      if (path === '/api/providers/status') return Promise.resolve({ providers: {} });
      return Promise.resolve({ language: 'auto', style: 'natural' });
    });
    render(<SettingsHub />);
    fireEvent.click(screen.getByRole('tab', { name: 'Provider' }));
    expect(await screen.findByText(/owner-only permissions/)).toBeTruthy();
    fireEvent.change(screen.getByLabelText('Provider key'), { target: { value: 'gsk_demo' } });
    fireEvent.click(screen.getByRole('button', { name: /Save locally/ }));
    await waitFor(() => expect(api).toHaveBeenCalledWith('/api/settings/provider-key', expect.objectContaining({ method: 'POST' })));
  });

  it('keeps visual memories local and forgets only after confirmation', async () => {
    api.mockImplementation((path, options) => {
      if (options?.method === 'DELETE') return Promise.resolve({ success: true });
      return Promise.resolve({ success: true, memories: [{ id: 'v1', caption: 'A quiet desk', bytes: 12, sha256: 'abc', image_url: '/api/memory/visual/v1/image' }] });
    });
    window.confirm = vi.fn(() => true);
    render(<VisualMemories project="personal" />);
    expect(await screen.findByText('A quiet desk')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /Forget/ }));
    await waitFor(() => expect(window.confirm).toHaveBeenCalled());
    await waitFor(() => expect(api).toHaveBeenCalledWith('/api/memory/visual/v1?project_id=personal', { method: 'DELETE' }));
  });

  it('pairs the device when the backend requires a token', async () => {
    api.mockImplementation((path, options) => {
      if (path === '/api/auth/status') return Promise.resolve({ require_auth: true });
      if (path === '/api/auth/pair') return Promise.resolve({ success: true, paired: true });
      return Promise.resolve({});
    });
    render(<PairGate onPaired={vi.fn()} />);
    fireEvent.change(await screen.findByLabelText('Local token'), { target: { value: 'tok-12345678' } });
    fireEvent.click(screen.getByRole('button', { name: 'Pair' }));
    await waitFor(() => expect(api).toHaveBeenCalledWith('/api/auth/pair', expect.objectContaining({ method: 'POST' })));
    await waitFor(() => expect(setLocalToken).toHaveBeenCalledWith('tok-12345678'));
  });
});

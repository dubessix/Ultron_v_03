// @vitest-environment jsdom
import React from 'react';
import { act, cleanup, render, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
const harness = vi.hoisted(() => ({ props: null, api: vi.fn(), sockets: [] }));
vi.mock('./components/AppShell', () => ({ default: props => { harness.props = props; return <div />; } }));
vi.mock('./components/NotificationToast', () => ({ default: () => null }));
vi.mock('./api', () => ({ api: harness.api, apiBase: 'http://127.0.0.1:8000',
  websocketBase: () => 'ws://127.0.0.1:8000', executeTool: vi.fn(),
  withToken: (url) => url, getLocalToken: () => '', setLocalToken: vi.fn() }));
import App from './App';

beforeEach(() => {
  localStorage.clear(); sessionStorage.clear(); harness.props = null; harness.sockets = [];
  harness.api.mockReset();
  harness.api.mockImplementation(async path => path === '/api/actions/history'
    ? { items: [{ action_id: 'action-1', tool_id: 'file_read', state: 'reported_success', sequence: 2 }] }
    : { success: true, providers: {}, data: null });
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({ system_metrics: {} }) })));
  vi.stubGlobal('WebSocket', class { constructor(url) { this.url = url; harness.sockets.push(this); } close() {} });
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); sessionStorage.clear(); });

it('restores a tab session and recent reported history when events reconnect', async () => {
  sessionStorage.setItem('ultron.activeSession.v1', 'session-1');
  render(<App />);
  await waitFor(() => expect(harness.sockets.length).toBeGreaterThan(0));
  const eventsSocket = harness.sockets.find(socket => socket.url.includes('/ws/events'));
  act(() => eventsSocket.onopen());
  await waitFor(() => expect(harness.props.historyStatus).toBe('available'));
  expect(harness.api).toHaveBeenCalledWith('/api/actions/history', expect.objectContaining({
    body: JSON.stringify({ session_id: 'session-1' }),
  }));
  expect(harness.props.actionTimeline[0].state).toBe('reported_success');
});

it('does not imply empty history if the history request fails', async () => {
  sessionStorage.setItem('ultron.activeSession.v1', 'session-2');
  harness.api.mockImplementation(async path => { if (path === '/api/actions/history') throw Error('offline'); return { success: true, providers: {} }; });
  render(<App />);
  await waitFor(() => expect(harness.sockets.length).toBeGreaterThan(0));
  const eventsSocket = harness.sockets.find(socket => socket.url.includes('/ws/events'));
  act(() => eventsSocket.onopen());
  await waitFor(() => expect(harness.props.historyStatus).toBe('unavailable'));
});

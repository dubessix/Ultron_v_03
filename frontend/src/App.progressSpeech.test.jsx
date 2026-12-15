// @vitest-environment jsdom
//
// Owner request: Ultron must say what he is doing while he works ("if he is
// searching, tell me") instead of staying silent until the answer. This tests
// the wiring: a tool-progress event during a running turn reaches the speaker.

import React from 'react';
import { act, cleanup, render, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const shellCapture = vi.hoisted(() => ({ props: null }));
const eventsCapture = vi.hoisted(() => ({ handler: null }));

const apiMocks = vi.hoisted(() => ({
  api: vi.fn(async () => ({ success: true })),
  apiBase: 'http://127.0.0.1:8000',
  websocketBase: vi.fn(() => 'ws://127.0.0.1:8000'),
  withToken: (url) => url,
  getLocalToken: () => '',
  setLocalToken: vi.fn(),
}));

vi.mock('./components/AppShell', () => ({
  default: (props) => {
    shellCapture.props = props;
    return <div data-testid="mock-app-shell" />;
  },
}));
vi.mock('./components/NotificationToast', () => ({ default: () => null }));
vi.mock('./api', () => ({
  api: apiMocks.api,
  apiBase: apiMocks.apiBase,
  executeTool: vi.fn(),
  websocketBase: apiMocks.websocketBase,
  withToken: apiMocks.withToken,
  getLocalToken: apiMocks.getLocalToken,
  setLocalToken: apiMocks.setLocalToken,
}));
vi.mock('./reminderAlerts', () => ({
  connectEvents: (_url, onEvent) => {
    eventsCapture.handler = onEvent;
    return () => {};
  },
  planForEvent: () => ({ action: 'none' }),
  planForReturn: () => ({ action: 'none' }),
}));

import App from './App';

function jsonResponse(data, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => data,
    blob: async () => new Blob(),
  };
}

function setBriefingAlreadySeen() {
  const now = new Date();
  const dateKey = [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, '0'),
    String(now.getDate()).padStart(2, '0'),
  ].join('-');
  localStorage.setItem('ultron_daily_briefing_date', dateKey);
}

beforeEach(() => {
  shellCapture.props = null;
  eventsCapture.handler = null;
  apiMocks.api.mockClear();
  localStorage.clear();
  sessionStorage.clear();
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  delete global.fetch;
});

describe('Ultron narrates while he works', () => {
  it('speaks the tool activity line during a running turn', async () => {
    setBriefingAlreadySeen();
    let releaseChat;
    const chatGate = new Promise((resolve) => { releaseChat = resolve; });

    global.fetch = vi.fn(async (url) => {
      if (String(url).endsWith('/api/health')) {
        return jsonResponse({ status: 'healthy', system_metrics: {} });
      }
      if (String(url).endsWith('/api/speak')) {
        return jsonResponse({ ok: true });
      }
      if (String(url).endsWith('/api/chat')) {
        await chatGate;
        return jsonResponse({
          id: 'm1', session_id: 's1', project_id: 'personal', content: 'Done, Sir.',
          personality: 'ultron', response_ms: 10, structured_action: { action: 'none' },
          coding: false, intent: 'WEB_SEARCH', events: [], pending_confirmation: null,
          provider_route: {}, input_source: 'text',
        });
      }
      throw new Error(`Unexpected fetch: ${url}`);
    });

    render(<App />);
    await waitFor(() => expect(shellCapture.props?.backendStatus).toBe('CONNECTED'));

    await act(async () => {
      void shellCapture.props.handleVoiceCommand('search the web for arch linux');
    });
    await waitFor(() => expect(shellCapture.props.isProcessing).toBe(true));
    await waitFor(() => expect(eventsCapture.handler).toBeTypeOf('function'));

    const sessionId = shellCapture.props.sessionId;
    expect(sessionId).toBeTruthy();

    await act(async () => {
      eventsCapture.handler({
        type: 'ultron_progress',
        text: 'Processing a web search',
        speak: true,
        session_id: sessionId,
      });
    });

    const speakCall = global.fetch.mock.calls.find(([url]) => String(url).endsWith('/api/speak'));
    expect(speakCall).toBeTruthy();
    expect(JSON.parse(speakCall[1].body).text).toBe('Processing a web search');
    expect(shellCapture.props.activityText).toContain('Processing a web search');

    await act(async () => { releaseChat(); });
  });
});

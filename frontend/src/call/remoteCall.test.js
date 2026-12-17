// The peer-call URL must reach the BACKEND websocket, not the static frontend
// server (which has no WS proxy and answers an upgrade with text/html).
import { describe, expect, it } from 'vitest';
import { websocketBase } from '../api';
import { callUrl } from './remoteCall';

describe('callUrl', () => {
  it('defaults to the backend websocket base', () => {
    expect(callUrl(null, 'ABC123', 'tok en'))
      .toBe(`${websocketBase()}/ws/call?code=ABC123&token=tok%20en`);
  });

  it('accepts an explicit base and upgrades http to ws', () => {
    expect(callUrl('http://127.0.0.1:8000', 'C1', 'T1'))
      .toBe('ws://127.0.0.1:8000/ws/call?code=C1&token=T1');
  });

  it('never leaks an empty code or token', () => {
    expect(callUrl(null, '', '')).toBe(`${websocketBase()}/ws/call?code=&token=`);
  });
});

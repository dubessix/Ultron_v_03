import { describe, it, expect } from 'vitest';
import { updateActionTimeline, ACTION_LABELS } from './actionTimeline';

describe('tool activity', () => {
  const event = { type: 'ultron_action_event', session_id: 's1', action_id: 'a1', tool: 'file_read', state: 'running' };
  it('only accepts events for the current known session', () => {
    expect(updateActionTimeline([], event, null)).toEqual([]);
    expect(updateActionTimeline([], event, 'other')).toEqual([]);
    expect(updateActionTimeline([], event, 's1')).toHaveLength(1);
  });
  it('updates the same call and never labels a timeout as success', () => {
    let list = updateActionTimeline([], event, 's1');
    list = updateActionTimeline(list, { ...event, state: 'unknown' }, 's1');
    expect(list).toHaveLength(1);
    expect(ACTION_LABELS[list[0].state]).toBe('Outcome unknown');
  });
  it('rejects arbitrary statuses and bounds the history', () => {
    expect(updateActionTimeline([], { ...event, state: 'success' }, 's1')).toEqual([]);
    let list = [];
    for (let i = 0; i < 50; i++) list = updateActionTimeline(list, { ...event, action_id: String(i) }, 's1');
    expect(list).toHaveLength(40);
  });
});

it('rejects stale events, isolates sessions, and reports stream loss as unknown', async () => {
  const { markUncertainAfterDisconnect } = await import('./actionTimeline');
  const first = { type:'ultron_action_event', session_id:'s', action_id:'a', tool:'file_read', state:'running', sequence:1 };
  let list = updateActionTimeline([], first, 's');
  list = markUncertainAfterDisconnect(list);
  expect(list[0].state).toBe('unknown');
  list = updateActionTimeline(list, first, 's');
  expect(list[0].state).toBe('unknown');
  list = updateActionTimeline(list, { ...first, state:'reported_success', sequence:2 }, 's');
  expect(list[0].state).toBe('reported_success');
  expect(updateActionTimeline(list, first, 's')[0].state).toBe('reported_success');
  expect(updateActionTimeline(list, { ...first, session_id:'other' }, 's')).toEqual(list);
});

it('keeps newer live events when a full history response arrives late', async () => {
  const { mergeRecoveredActionTimeline } = await import('./actionTimeline');
  const live = [{ id: 'new-live', tool: 'file_read', state: 'running', sequence: 1 }];
  const rows = Array.from({ length: 40 }, (_, index) => ({
    action_id: `old-${index}`, tool_id: 'file_read', state: 'reported_success', sequence: 2,
  }));
  const merged = mergeRecoveredActionTimeline(live, rows, 's');
  expect(merged).toHaveLength(40);
  expect(merged.at(-1).id).toBe('new-live');
  expect(merged.some(item => item.id === 'old-0')).toBe(false);
});

it('does not let a stale live event overwrite a newer recovered outcome', async () => {
  const { mergeRecoveredActionTimeline } = await import('./actionTimeline');
  const live = [{ id: 'a', tool: 'file_read', state: 'running', sequence: 1 }];
  const history = [{ action_id: 'a', tool_id: 'file_read', state: 'reported_success', sequence: 2 }];
  expect(mergeRecoveredActionTimeline(live, history, 's')[0].state).toBe('reported_success');
});

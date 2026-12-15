// @vitest-environment jsdom
import React from 'react';
import { render, screen, waitFor, within, fireEvent, cleanup } from '@testing-library/react';
import { vi, it, expect, afterEach } from 'vitest';
import TodayDashboard from './TodayDashboard';
import { executeTool } from '../api';
vi.mock('../api', () => ({ executeTool: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });

it('shows independent real results, errors, timestamps and widget actions', async () => {
  const today = new Date().toISOString();
  executeTool.mockImplementation((tool) => {
    if (tool === 'manage_task') return Promise.resolve({ success: true, data: { tasks: [{ id: 'a', title: 'Draft plan', status: 'todo' }, { id: 'b', status: 'done' }] } });
    if (tool === 'manage_calendar') return Promise.resolve({ success: true, data: { events: [{ id: 'c', title: 'Review', start_time: today }] } });
    return Promise.resolve({ success: false, error: 'offline' });
  });
  const toggleWidget = vi.fn();
  render(<TodayDashboard toggleWidget={toggleWidget} />);
  await waitFor(() => expect(within(screen.getByLabelText('Open tasks')).getByText('1 found')).toBeTruthy());
  expect(within(screen.getByLabelText('Open tasks')).getByText('Draft plan')).toBeTruthy();
  expect(within(screen.getByLabelText("Today's calendar")).getByText(/Review/)).toBeTruthy();
  expect(within(screen.getByLabelText('Pending reminders')).getByText(/Unavailable — no count assumed/)).toBeTruthy();
  expect(within(screen.getByLabelText('Open tasks')).getByText(/Refreshed/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Toggle memory controls' }));
  expect(toggleWidget).toHaveBeenCalledWith('memory');
  expect(executeTool).toHaveBeenCalledTimes(3);
  expect(executeTool.mock.calls.map(call => call[0])).not.toContain('weather_tool');
});

it('does not turn malformed successful data into a zero', async () => {
  executeTool.mockResolvedValue({ success: true, data: {} });
  render(<TodayDashboard />);
  await waitFor(() => expect(screen.getAllByText(/Unavailable — no count assumed/)).toHaveLength(3));
});

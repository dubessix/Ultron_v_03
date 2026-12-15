// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { vi, it, expect, afterEach } from 'vitest';
import AssistantSettings from './AssistantSettings';
import { api } from '../api';
vi.mock('../api', () => ({ api: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });

it('loads and saves separate Ultron reply and microphone settings', async () => {
  api.mockImplementation((path, options) => {
    if (options?.method === 'POST') return Promise.resolve({ success: true, language: JSON.parse(options.body).language });
    return Promise.resolve({ language: path.includes('ultron-language') ? 'auto' : 'en-IN' });
  });
  const onRecognitionLanguage = vi.fn();
  render(<AssistantSettings onRecognitionLanguage={onRecognitionLanguage} />);
  const reply = await screen.findByLabelText('Ultron reply language');
  await waitFor(() => expect(reply.value).toBe('auto'));
  fireEvent.change(reply, { target: { value: 'hinglish' } });
  await waitFor(() => expect(reply.value).toBe('hinglish'));
  expect(onRecognitionLanguage).not.toHaveBeenCalled();
  fireEvent.change(screen.getByLabelText('Microphone recognition language'), { target: { value: 'hi-IN' } });
  await waitFor(() => expect(onRecognitionLanguage).toHaveBeenCalledWith('hi-IN'));
  expect(screen.getByText(/Zora keeps her existing/)).toBeTruthy();
});

it('reports a failed save and retains the previous value', async () => {
  api.mockImplementation((path, options) => options ? Promise.reject(new Error('offline')) : Promise.resolve({ language: path.includes('ultron-language') ? 'auto' : 'en-IN' }));
  render(<AssistantSettings />);
  const reply = await screen.findByLabelText('Ultron reply language');
  await waitFor(() => expect(reply.value).toBe('auto'));
  fireEvent.change(reply, { target: { value: 'hindi' } });
  await waitFor(() => expect(screen.getByText(/Save could not be confirmed/).textContent).toMatch(/Save could not be confirmed/));
  expect(reply.value).toBe('auto');
});

it('saves reduced orb motion locally and informs the shell', async () => {
  api.mockImplementation(path => Promise.resolve({ language: path.includes('ultron-language') ? 'auto' : 'en-IN' }));
  const onReduceOrbMotion = vi.fn();
  render(<AssistantSettings onReduceOrbMotion={onReduceOrbMotion} />);
  fireEvent.change(screen.getByLabelText('Orb animation'), { target: { value: 'reduced' } });
  expect(onReduceOrbMotion).toHaveBeenCalledWith(true);
  expect(window.localStorage.getItem('ultron.reduceOrbMotion')).toBe('1');
  window.localStorage.removeItem('ultron.reduceOrbMotion');
});

it('saves the shared reply-detail preference without changing voice language', async () => {
  api.mockImplementation((path, options) => {
    if (path.includes('reply-style')) return Promise.resolve(options ? { success: true, style: JSON.parse(options.body).style } : { style: 'natural' });
    return Promise.resolve({ language: path.includes('ultron-language') ? 'auto' : 'en-IN' });
  });
  const onRecognitionLanguage = vi.fn();
  render(<AssistantSettings onRecognitionLanguage={onRecognitionLanguage} />);
  const select = await screen.findByLabelText('Reply detail');
  await waitFor(() => expect(select.value).toBe('natural'));
  fireEvent.change(select, { target: { value: 'concise' } });
  await waitFor(() => expect(select.value).toBe('concise'));
  expect(onRecognitionLanguage).not.toHaveBeenCalled();
});

it('saves quiet-hours settings without changing reminders or voice language', () => {
  api.mockResolvedValue({ language: 'auto', style: 'natural' });
  window.localStorage.removeItem('ultron.progressVoice.v1');
  render(<AssistantSettings />);
  fireEvent.click(screen.getByRole('checkbox', { name: 'Use quiet hours for tool progress' }));
  const stored = JSON.parse(window.localStorage.getItem('ultron.progressVoice.v1'));
  expect(stored.quietEnabled).toBe(true);
  expect(screen.getByText(/does not silence normal replies, reminders or alarms/)).toBeTruthy();
  window.localStorage.removeItem('ultron.progressVoice.v1');
});

it('lists audio devices on request without starting microphone capture', async () => {
  api.mockResolvedValue({ language: 'auto', style: 'natural' });
  const enumerateDevices = vi.fn().mockResolvedValue([{kind: 'audioinput', label: 'Dummy microphone'}]);
  const getUserMedia = vi.fn();
  Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { enumerateDevices, getUserMedia } });
  render(<AssistantSettings lastVoiceRequestMs={123} />);
  fireEvent.click(screen.getByRole('button', {name: 'Show browser-visible audio devices'}));
  await screen.findByText('Input: Dummy microphone');
  expect(getUserMedia).not.toHaveBeenCalled();
  expect(screen.getByText(/123 ms/)).toBeTruthy();
  delete navigator.mediaDevices;
});

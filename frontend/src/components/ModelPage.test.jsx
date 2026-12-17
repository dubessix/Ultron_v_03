// @vitest-environment jsdom
import React from 'react';
import { render, screen, cleanup, waitFor } from '@testing-library/react';
import { vi, it, expect, afterEach } from 'vitest';
import ModelPage from './ModelPage';
import { api } from '../api';

vi.mock('../api', () => ({ api: vi.fn() }));

afterEach(() => { cleanup(); vi.resetAllMocks(); });

const catalog = {
  models: {
    groq: 'openai/gpt-oss-120b',
    gemini: 'gemini-2.5-flash',
    nvidia: 'nvidia/nemotron-3-ultra-550b-a55b',
    embedding: 'gemini-embedding-001',
    embedding_dims: 768,
  },
  providers: {
    groq: { model: 'openai/gpt-oss-120b', candidates: ['openai/gpt-oss-120b'], configured: true },
    gemini: { model: 'gemini-2.5-flash', candidates: ['gemini-2.5-flash'], configured: true },
    nvidia: { model: 'nvidia/nemotron-3-ultra-550b-a55b', candidates: ['nvidia/nemotron-3-ultra-550b-a55b'], configured: false },
    embedding: { model: 'gemini-embedding-001', candidates: ['gemini-embedding-001'], configured: true, embedding_dims: 768 },
  },
  primary_provider: 'groq',
  secondary_provider: 'gemini',
  valid: true,
  errors: [],
};

it('shows every effective model and the embedding dimensions', async () => {
  api.mockResolvedValue(catalog);
  render(<ModelPage />);
  expect(await screen.findByText('openai/gpt-oss-120b')).toBeTruthy();
  expect(screen.getByText('gemini-2.5-flash')).toBeTruthy();
  expect(screen.getByText('nvidia/nemotron-3-ultra-550b-a55b')).toBeTruthy();
  expect(screen.getByText('gemini-embedding-001')).toBeTruthy();
  expect(screen.getByText(/dimensions: 768/)).toBeTruthy();
  expect(screen.getByText(/Primary: groq · Secondary: gemini/)).toBeTruthy();
});

it('reports config problems instead of hiding them', async () => {
  api.mockResolvedValue({ ...catalog, valid: false, errors: ['Groq model is retired: llama-3.1-8b-instant'] });
  render(<ModelPage />);
  expect(await screen.findByText(/Config problems/)).toBeTruthy();
  expect(screen.getByText('Groq model is retired: llama-3.1-8b-instant')).toBeTruthy();
});

it('shows an honest error when the catalog cannot be read', async () => {
  api.mockRejectedValue(new Error('backend offline'));
  render(<ModelPage />);
  expect(await screen.findByText(/backend offline/)).toBeTruthy();
});

it('refresh re-reads the catalog', async () => {
  api.mockResolvedValue(catalog);
  render(<ModelPage />);
  await screen.findByText('openai/gpt-oss-120b');
  const { fireEvent } = await import('@testing-library/react');
  fireEvent.click(screen.getByRole('button', { name: /refresh/i }));
  await waitFor(() => expect(api).toHaveBeenCalledTimes(2));
});

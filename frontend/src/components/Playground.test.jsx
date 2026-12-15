// @vitest-environment jsdom
import React from 'react';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { WorkspaceDeck } from './WorkspacePanels';
vi.mock('../api', () => ({ executeTool: vi.fn(), api: vi.fn() }));
afterEach(cleanup);

describe('Visual playground', () => {
  it('shows a real local board and keeps the same draft across workspace tabs', () => {
    render(<WorkspaceDeck onCoreSection={vi.fn()} />);
    expect(screen.getByRole('tab', { name: 'Board' }).getAttribute('aria-selected')).toBe('true');
    expect(screen.getByText(/May be sent to an AI provider/)).toBeTruthy();
    expect(screen.getByText('Edit & save').parentElement.open).toBe(false);
    fireEvent.click(screen.getByText('Edit & save'));
    const input = screen.getByLabelText('Diagram steps');
    fireEvent.change(input, { target: { value: 'Request\nInspect\nVerify' } });
    expect(screen.getByRole('img', { name: 'Board diagram, 3 steps' })).toBeTruthy();
    expect(screen.getByText(/3 steps · vertical/)).toBeTruthy();
    fireEvent.click(screen.getByRole('tab', { name: 'Write' }));
    fireEvent.click(screen.getByRole('tab', { name: 'Board' }));
    expect(screen.getByLabelText('Diagram steps').value).toBe('Request\nInspect\nVerify');
    fireEvent.click(screen.getByRole('tab', { name: 'Diagram' }));
    expect(screen.getByLabelText('Diagram steps').value).toBe('Request\nInspect\nVerify');
  });
});

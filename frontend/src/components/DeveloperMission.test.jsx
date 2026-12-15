// @vitest-environment jsdom
import React from 'react';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { vi, it, expect, afterEach } from 'vitest';
import DeveloperMission from './DeveloperMission';
import { api, executeTool } from '../api';
vi.mock('../api', () => ({ executeTool: vi.fn(), api: vi.fn().mockResolvedValue({projects: [{project_id:'personal', path:'/repo'}]}) }));
afterEach(() => { cleanup(); vi.resetAllMocks(); api.mockResolvedValue({projects: [{project_id:'personal', path:'/repo'}]}); });

it('inspects status and previews but never runs a routine', async () => {
  executeTool.mockImplementation((tool, args) => {
    if (tool === 'git_status') return Promise.resolve({success:true, data:{directory:'/repo', branch:'main', uncommitted_files:['src/a.js']}});
    if (args.action === 'list') return Promise.resolve({success:true, data:{routines:{demo:1}}});
    return Promise.resolve({success:true, data:{steps:[{number:1,label:'Build',tool:'terminal_run',status:'requires_approval_or_skipped'}]}});
  });
  const toggle = vi.fn();
  render(<DeveloperMission toggleWidget={toggle} />);
  fireEvent.click(screen.getByRole('button', {name:'Check Git status'}));
  await screen.findByText('Branch: main');
  fireEvent.click(screen.getByRole('button', {name:'Load routine names'}));
  await screen.findByText('Select a routine to preview.');
  fireEvent.click(screen.getByRole('button', {name:'Preview routine'}));
  await screen.findByText(/Requires approval; routine currently skips/);
  expect(executeTool.mock.calls.map(call => call[1].action).filter(Boolean)).toEqual(['list','preview']);
  fireEvent.click(screen.getByRole('button', {name:'Toggle coding tool'}));
  expect(toggle).toHaveBeenCalledWith('coding');
});

it('shows failure rather than an empty git status', async () => {
  executeTool.mockResolvedValue({success:false,error:'denied'});
  render(<DeveloperMission />);
  fireEvent.click(screen.getByRole('button', {name:'Check Git status'}));
  await waitFor(() => expect(screen.getByText('Unavailable: denied')).toBeTruthy());
  expect(screen.queryByLabelText('Git result')).toBeNull();
});

it('shows only backend-provided projects and disables switching during work', async () => {
  api.mockResolvedValue({projects: [{project_id:'personal',path:'/repo'}, {project_id:'demo',path:'/demo'}]});
  const onChooseProject = vi.fn();
  const view = render(<DeveloperMission projectId="personal" onChooseProject={onChooseProject} />);
  const chooser = await screen.findByLabelText('Project for new chat turns');
  await waitFor(() => expect(chooser.options.length).toBe(2));
  fireEvent.change(chooser, { target: { value: 'demo' } });
  expect(onChooseProject).toHaveBeenCalledWith('demo');
  view.rerender(<DeveloperMission projectId="personal" onChooseProject={onChooseProject} projectSwitchDisabled />);
  expect(chooser.disabled).toBe(true);
});

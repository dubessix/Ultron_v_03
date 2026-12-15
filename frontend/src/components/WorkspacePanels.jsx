import React, { useState } from 'react';
import { Brain, Wrench, FolderCode, Settings2 } from 'lucide-react';
import { DiagramDraft, WritingDraft } from './DraftWorkspaces';
// Load optional workspaces only when first opened. Drafts stay mounted so
// switching tabs cannot silently erase unsaved text.
const FetchPageCard = React.lazy(() => import('./FetchPageCard'));
const VisualDraw = React.lazy(() => import('./VisualDraw'));
const TodayDashboard = React.lazy(() => import('./TodayDashboard'));
const DeveloperMission = React.lazy(() => import('./DeveloperMission'));
import YourWorldPanel from './YourWorldPanel';
import { WIDGET_REGISTRY } from './widgets/WidgetManager';
import SettingsHub from './SettingsHub';
import SkillsLibrary from './SkillsLibrary';
import CharacterStudio from './CharacterStudio';

/**
 * SidebarTabs — the left column of the ref layout: YOUR WORLD | SYSTEM.
 * (All widgets stay reachable through the docked rail; the tool-list tabs
 * retired here live on as rail icons — nothing was removed.)
 */
export function SidebarTabs({ systemMetrics, backendStatus, activePersonality }) {
  return (
    <YourWorldPanel
      systemMetrics={systemMetrics}
      backendStatus={backendStatus}
      activePersonality={activePersonality}
    />
  );
}

export function CoreLinks({ onNavigate }) {
  return <div className="core-links" aria-label="Core feature shortcuts">
    {[['Memory', Brain], ['Skills', Wrench], ['Projects', FolderCode], ['Settings', Settings2]].map(([name, Icon], i) => <button type="button" key={name} className={`core-link core-link-${i}`} onClick={() => onNavigate(name)}><span className="core-link-icon" aria-hidden="true"><Icon size={17} strokeWidth={1.7} /></span><span className="core-link-name">{name}</span><span className="core-link-dot" aria-hidden="true">•</span></button>)}
  </div>;
}

export function WorkspaceDeck({ toggleWidget, codingLog = [], coreSection, onCoreSection, onRecognitionLanguage, reduceOrbMotion, onReduceOrbMotion, projectId, onChooseProject, projectSwitchDisabled, lastVoiceRequestMs, sessionId, activePersonality, onSelectPersona, onUseSkill, onOpenMemory }) {
  const [tab, setTab] = useState('Board');
  const tabs = ['Board', 'Diagram', 'Write', 'Sources', 'Code', 'Today'];
  const content = {
    Board: ['Visual playground', 'Enter steps yourself or ask a configured AI to suggest them. Voice-to-board is not connected.', 'semantic_code_graph', 'Open existing code graph'],
    Diagram: ['Diagram workspace', 'Create a simple sequential diagram from your own steps.', 'semantic_code_graph', 'Open existing code graph'],
    Write: ['Writing workspace', 'Create a local draft and download it as text.'],
    Sources: ['Research workspace', 'Fetch a page and read its real text, then save it as a local note. Or open the existing research tool.', 'deep_research', 'Open existing research'],
    Code: ['Development workspace', 'Open the existing coding tool. Commands and file changes remain subject to backend permissions.', 'coding', 'Open existing coding tool'],
    Today: ['Today command center', 'Your local tasks, calendar and reminders in one place.'],
  };
  const core = {
    Memory: ['Memory console', 'Review project-scoped stored memories and summaries. Correct or forget individual memories with the existing confirmation flow. Chat history and backups are separate.', 'memory', 'Open memory console'],
    Skills: ['Skills library', 'Browse every registered capability with its real risk level. Nothing runs from this page; approvals still apply in chat.', null, null],
    Projects: ['Project tools', 'Select a configured project in the Code workspace; file explorer and memory widget remain independently scoped.', 'file_explorer', 'Open file explorer'],
    Settings: ['Controls and privacy', 'Provider keys, voice, character, memory and privacy in one hub. Keys stay on this machine.', null, null],
    Character: ['Character studio', 'Ultron and Zora are built-in. Add your own assistant with a name, voice hint and behaviour instruction.', null, null],
  };
  const [title, description, widget, label] = coreSection ? core[coreSection] : content[tab];
  return <section className="workspace-deck" aria-label="Visual Hub">
    <div className="hub-header" aria-label="Visual Hub status">
      <span className="hub-dot" aria-hidden="true" />
      <span className="hub-name">VISUAL PLAYGROUND</span>
      {coreSection && <span className="hub-status">Module</span>}
      <span className="hub-tabs-hint">{tabs.join(' · ')}</span>
    </div>
    <div className="deck-tabs" role="tablist" aria-label="Workspace views">{tabs.map((name, index) => <button key={name} id={`deck-${name}`} role="tab" tabIndex={tab === name ? 0 : -1} aria-selected={!coreSection && tab === name} aria-controls="deck-content" onClick={() => { setTab(name); onCoreSection(null); }} onKeyDown={event => {
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
      event.preventDefault();
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
      setTab(tabs[next]); onCoreSection(null); event.currentTarget.parentElement.children[next].focus();
    }}>{name}</button>)}</div>
    <div id="deck-content" role={coreSection ? 'region' : 'tabpanel'} aria-label={coreSection || undefined} aria-labelledby={coreSection ? undefined : `deck-${tab}`} tabIndex={0}>
      {(coreSection || tab !== 'Board') && <><div className="deck-title"><h2>{title}</h2><span>{coreSection ? 'Module' : ((!coreSection && ['Diagram', 'Write'].includes(tab)) ? 'Local draft' : 'Existing tools')}</span></div><p>{description}</p></>}
      <div hidden={Boolean(coreSection) || !['Board', 'Diagram'].includes(tab)}><DiagramDraft /></div>
      <div hidden={Boolean(coreSection) || tab !== 'Write'}><WritingDraft /></div>
      <React.Suspense fallback={<p role="status">Loading workspace…</p>}>
      {!coreSection && tab === 'Diagram' && <VisualDraw toggleWidget={toggleWidget} />}
      {!coreSection && tab === 'Sources' && <FetchPageCard />}
      {!coreSection && tab === 'Today' && <TodayDashboard toggleWidget={toggleWidget} />}
      {coreSection === 'Settings' && <SettingsHub onRecognitionLanguage={onRecognitionLanguage} reduceOrbMotion={reduceOrbMotion} onReduceOrbMotion={onReduceOrbMotion} lastVoiceRequestMs={lastVoiceRequestMs} sessionId={sessionId} activePersonality={activePersonality} onSelectPersona={onSelectPersona} onOpenMemory={onOpenMemory} />}
      {coreSection === 'Skills' && <SkillsLibrary onUseSkill={onUseSkill} />}
      {coreSection === 'Character' && <CharacterStudio sessionId={sessionId} activePersonality={activePersonality} onSelect={onSelectPersona} />}
      {!coreSection && tab === 'Code' && <DeveloperMission toggleWidget={toggleWidget} projectId={projectId} onChooseProject={onChooseProject} projectSwitchDisabled={projectSwitchDisabled} />}
      </React.Suspense>
      {!coreSection && tab === 'Code' && codingLog.length > 0 && <pre>{codingLog.slice(-3).join('\n')}</pre>}
      {(coreSection || tab !== 'Board') && widget && WIDGET_REGISTRY[widget] && <button className="workspace-action" onClick={() => toggleWidget?.(widget)}>{label} ↗</button>}
      {coreSection && <button className="workspace-action" onClick={() => onCoreSection(null)}>Back to workspace</button>}
    </div>
  </section>;
}

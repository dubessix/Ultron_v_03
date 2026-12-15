import React, { useCallback, useEffect, useRef, useState } from 'react';
import { executeTool } from '../api';

const SOURCES = [
  { id: 'tasks', title: 'Open tasks', tool: 'manage_task', field: 'tasks', widget: 'todo' },
  { id: 'calendar', title: "Today's calendar", tool: 'manage_calendar', field: 'events', widget: 'calendar' },
  { id: 'reminders', title: 'Pending reminders', tool: 'manage_reminder', field: 'reminders', widget: 'reminder' },
];

function inLocalToday(value, now = new Date()) {
  if (!value) return false;
  const date = new Date(value);
  return !Number.isNaN(date.getTime()) && date.getFullYear() === now.getFullYear()
    && date.getMonth() === now.getMonth() && date.getDate() === now.getDate();
}

function formatWhen(value) {
  if (!value) return '';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Time unavailable' : date.toLocaleString();
}

// Each source is independent; an error is never converted into a zero count.
export default function TodayDashboard({ toggleWidget }) {
  const [cards, setCards] = useState({});
  const [loading, setLoading] = useState(false);
  const latestRequest = useRef(0);
  const mounted = useRef(false);

  const refresh = useCallback(async () => {
    const request = ++latestRequest.current;
    setLoading(true);
    const results = await Promise.allSettled(SOURCES.map(async source => {
      const result = await executeTool(source.tool, { action: 'list' }, { sessionId: 'today_dashboard' });
      if (!result?.success || !Array.isArray(result?.data?.[source.field])
          || result.data[source.field].some(item => !item || typeof item !== 'object')) throw new Error('Source unavailable');
      return { items: result.data[source.field], updatedAt: new Date() };
    }));
    if (!mounted.current || request !== latestRequest.current) return;
    setCards(Object.fromEntries(results.map((result, index) => [SOURCES[index].id,
      result.status === 'fulfilled' ? { ...result.value, available: true } : { available: false },
    ])));
    setLoading(false);
  }, []);

  useEffect(() => {
    mounted.current = true;
    refresh();
    return () => { mounted.current = false; latestRequest.current += 1; };
  }, [refresh]);

  return <section aria-label="Today command center" className="space-y-3">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <span className="text-xs text-white/60">Local task, calendar and reminder records</span>
      <button type="button" className="workspace-action" disabled={loading} onClick={refresh}>Refresh today</button>
    </div>
    <div className="grid gap-2 sm:grid-cols-3">
      {SOURCES.map(source => {
        const card = cards[source.id];
        const items = card?.available ? card.items.filter(item => {
          if (source.id === 'tasks') return item.status !== 'done';
          if (source.id === 'calendar') return inLocalToday(item.start_time);
          return item.status === 'pending' || item.status === 'snoozed';
        }) : [];
        return <article key={source.id} aria-label={source.title} className="min-w-0 rounded-lg border border-white/10 bg-black/20 p-3 text-xs">
          <h3 className="font-semibold text-emerald-200">{source.title}</h3>
          {!card && <p>Loading…</p>}
          {card && !card.available && <p role="status">Unavailable — no count assumed.</p>}
          {card?.available && <>
            <p className="text-white/80">{items.length} {source.id === 'reminders' ? 'shown (up to 50)' : 'found'}</p>
            {items.length === 0 ? <p>None found in this source.</p> : <ul className="space-y-1 text-white/75">
              {items.slice(0, 3).map((item, index) => <li key={item.id || index} className="break-words">
                {item.title || 'Untitled'}{source.id === 'calendar' ? ` · ${formatWhen(item.start_time)}` : ''}
                {source.id === 'reminders' ? ` · ${formatWhen(item.target_time)}` : ''}
              </li>)}
            </ul>}
            <p>Refreshed {card.updatedAt.toLocaleTimeString()} · local records</p>
          </>}
          <button type="button" className="workspace-action" onClick={() => toggleWidget?.(source.widget)}>Toggle {source.id}</button>
        </article>;
      })}
    </div>
    <p>Tasks cover the returned list across projects. Calendar shows events starting today in your local time. Reminders are limited by the existing source.</p>
    <div className="flex flex-wrap gap-2">
      <button type="button" className="workspace-action" onClick={() => toggleWidget?.('daily_briefing')}>Toggle full briefing</button>
      <button type="button" className="workspace-action" onClick={() => toggleWidget?.('weather')}>Toggle weather</button>
      <button type="button" className="workspace-action" onClick={() => toggleWidget?.('memory')}>Toggle memory controls</button>
    </div>
    <p>Weather and news may use external services when you open their tools; this panel does not fetch them itself. No active project is inferred.</p>
  </section>;
}

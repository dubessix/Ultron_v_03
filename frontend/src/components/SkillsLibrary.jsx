import React, { useEffect, useState } from 'react';
import { Loader2, ShieldCheck, Wrench } from 'lucide-react';
import { api } from '../api';

const RISK_STYLE = {
  0: 'border-emerald-400/25 bg-emerald-500/10 text-emerald-200',
  1: 'border-sky-400/25 bg-sky-500/10 text-sky-200',
  2: 'border-amber-400/25 bg-amber-500/10 text-amber-200',
  3: 'border-rose-400/25 bg-rose-500/10 text-rose-200',
};

/**
 * Phase 3: a read-only catalogue of the real registered tools. Cards describe
 * capabilities; they do not run anything. "Use in chat" puts a request in the
 * message box so Ultron still decides and the approval flow still applies.
 */
export default function SkillsLibrary({ onUseSkill }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [filter, setFilter] = useState('');

  useEffect(() => {
    let active = true;
    api('/api/skills/catalog')
      .then((result) => { if (active) setData(result); })
      .catch((err) => { if (active) setError(err.message || 'Skills catalogue unavailable.'); });
    return () => { active = false; };
  }, []);

  if (error) return <p className="text-[10px] text-rose-200">{error}</p>;
  if (!data) return <p className="flex items-center gap-2 text-[10px] text-white/40"><Loader2 size={12} className="animate-spin" aria-hidden="true" /> Loading capabilities…</p>;

  const skills = (data.skills || []).filter((skill) => {
    const needle = filter.trim().toLowerCase();
    if (!needle) return true;
    return `${skill.name} ${skill.description} ${skill.category_label}`.toLowerCase().includes(needle);
  });
  const groups = skills.reduce((acc, skill) => {
    (acc[skill.category_label] = acc[skill.category_label] || []).push(skill);
    return acc;
  }, {});

  return (
    <section aria-label="Skills library" className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-[10px] text-white/45">
          {data.summary.total} registered capabilities · {data.summary.requires_approval_or_higher} need approval or higher.
          Descriptions come from the real tool registry; a card is not proof a tool ran.
        </p>
        <input
          value={filter}
          onChange={(event) => setFilter(event.target.value)}
          maxLength={120}
          placeholder="Filter capabilities"
          aria-label="Filter capabilities"
          className="uw-input h-8 w-44"
        />
      </div>
      {Object.entries(groups).map(([category, items]) => (
        <div key={category}>
          <h3 className="mb-1.5 text-[9px] font-bold uppercase tracking-widest text-white/40">{category}</h3>
          <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
            {items.map((skill) => (
              <article key={skill.id} className="flex flex-col rounded-lg border border-white/[0.08] bg-white/[0.02] p-2.5">
                <div className="flex items-start justify-between gap-2">
                  <h4 className="flex items-center gap-1.5 text-[10px] font-bold text-white/85">
                    <Wrench size={11} aria-hidden="true" />
                    {skill.name}
                  </h4>
                  <span className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[7px] font-bold uppercase ${RISK_STYLE[skill.risk.level] || RISK_STYLE[1]}`}>
                    <ShieldCheck size={9} aria-hidden="true" />
                    {skill.risk.label}
                  </span>
                </div>
                <p className="mt-1 flex-1 text-[9px] leading-relaxed text-white/55">{skill.description}</p>
                <p className="mt-1 text-[8px] text-white/35">{skill.risk.note}</p>
                <button
                  type="button"
                  onClick={() => onUseSkill?.(skill)}
                  className="workspace-action mt-2 self-start"
                >
                  Use in chat
                </button>
              </article>
            ))}
          </div>
        </div>
      ))}
    </section>
  );
}

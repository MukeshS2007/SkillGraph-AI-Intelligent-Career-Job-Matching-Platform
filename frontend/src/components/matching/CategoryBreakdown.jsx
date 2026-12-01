import React from 'react';
import Badge from '../common/Badge';

const CATEGORY_LABELS = {
  programming_languages: 'Programming Languages',
  frameworks: 'Frameworks & Libraries',
  databases: 'Databases & Storage',
  cloud: 'Cloud & Infrastructure',
  machine_learning: 'Machine Learning & AI',
  tools: 'Tools & Methodologies',
};

function CategoryBreakdown({ breakdown = {}, className = '' }) {
  const entries = Object.entries(breakdown);

  if (entries.length === 0) {
    return (
      <div className="text-center py-6 text-sm text-slate-500">
        No category breakdown available for this match.
      </div>
    );
  }

  return (
    <div className={`space-y-4 ${className}`}>
      {entries.map(([catKey, stats]) => {
        const pct = typeof stats === 'number' ? stats : (stats?.coverage_pct ?? 0);
        const matched = typeof stats === 'object' ? (stats?.matched ?? stats?.matched_skills?.length ?? 0) : 0;
        const required = typeof stats === 'object' ? (stats?.required ?? stats?.required_count ?? 0) : 0;
        const label = CATEGORY_LABELS[catKey] || catKey;

        return (
          <div key={catKey} className="space-y-1.5">
            <div className="flex items-center justify-between text-xs">
              <div className="flex items-center gap-2">
                <Badge category={catKey} size="sm">
                  {label}
                </Badge>
              </div>
              <div className="flex items-center gap-3">
                <span className="text-slate-500 font-medium">
                  {matched} / {required} skills
                </span>
                <span className="font-semibold text-slate-900 w-12 text-right">
                  {Math.round(pct)}%
                </span>
              </div>
            </div>
            <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
              <div
                className={`h-2 rounded-full transition-all duration-500 ${
                  pct === 100
                    ? 'bg-emerald-500'
                    : pct >= 50
                    ? 'bg-brand-500'
                    : 'bg-amber-500'
                }`}
                style={{ width: `${Math.min(100, pct)}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export default React.memo(CategoryBreakdown);

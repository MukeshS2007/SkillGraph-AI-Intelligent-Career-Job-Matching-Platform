import React from 'react';
import Badge from '../common/Badge';

function FitScoreGauge({
  score = 0,
  tier = 'Moderate Alignment',
  coverageScore = 0,
  semanticScore = 0,
  tfidfScore = 0,
  className = '',
}) {
  const getScoreColor = (val) => {
    if (val >= 80) return 'text-emerald-600 stroke-emerald-500';
    if (val >= 60) return 'text-brand-600 stroke-brand-500';
    if (val >= 40) return 'text-amber-500 stroke-amber-500';
    return 'text-rose-600 stroke-rose-500';
  };

  const getTierVariant = (t) => {
    if (t?.includes('Strong')) return 'success';
    if (t?.includes('Moderate')) return 'brand';
    if (t?.includes('Developing')) return 'warning';
    return 'danger';
  };

  const radius = 64;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  return (
    <div className={`flex flex-col sm:flex-row items-center gap-8 ${className}`}>
      {/* Circular Gauge */}
      <div className="relative flex items-center justify-center shrink-0">
        <svg className="w-40 h-40 transform -rotate-90">
          <circle
            cx="80"
            cy="80"
            r={radius}
            className="stroke-slate-100"
            strokeWidth="12"
            fill="transparent"
          />
          <circle
            cx="80"
            cy="80"
            r={radius}
            className={`transition-all duration-1000 ease-out ${getScoreColor(score)}`}
            strokeWidth="12"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            fill="transparent"
          />
        </svg>
        <div className="absolute flex flex-col items-center justify-center text-center">
          <span className="text-3xl font-extrabold tracking-tight text-slate-900">
            {Math.round(score)}%
          </span>
          <span className="text-[11px] font-medium text-slate-500 uppercase tracking-wider mt-0.5">
            Match Index
          </span>
        </div>
      </div>

      {/* Metric Breakdown Details */}
      <div className="flex-1 w-full space-y-3">
        <div className="flex items-center justify-between pb-2 border-b border-slate-100">
          <div>
            <span className="text-xs text-slate-500 font-medium">Alignment Tier</span>
            <div className="mt-0.5">
              <Badge variant={getTierVariant(tier)} size="md">
                {tier}
              </Badge>
            </div>
          </div>
          <div className="text-right">
            <span className="text-xs text-slate-500 font-medium">Evaluation Model</span>
            <div className="text-xs font-semibold text-slate-700 mt-0.5">
              SkillGraph Hybrid ML
            </div>
          </div>
        </div>

        {/* Breakdown Sub-scores */}
        <div className="space-y-2 pt-1">
          <div>
            <div className="flex justify-between text-xs font-medium mb-1">
              <span className="text-slate-600">Weighted Skill Coverage (50%)</span>
              <span className="text-slate-900 font-semibold">{coverageScore.toFixed(1)}%</span>
            </div>
            <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
              <div
                className="bg-brand-500 h-2 rounded-full transition-all duration-700"
                style={{ width: `${Math.min(100, coverageScore)}%` }}
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-xs font-medium mb-1">
              <span className="text-slate-600">Semantic Embedding Alignment (35%)</span>
              <span className="text-slate-900 font-semibold">{semanticScore.toFixed(1)}%</span>
            </div>
            <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
              <div
                className="bg-indigo-500 h-2 rounded-full transition-all duration-700"
                style={{ width: `${Math.min(100, semanticScore)}%` }}
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-xs font-medium mb-1">
              <span className="text-slate-600">TF-IDF Lexical Similarity (15%)</span>
              <span className="text-slate-900 font-semibold">{tfidfScore.toFixed(1)}%</span>
            </div>
            <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
              <div
                className="bg-sky-500 h-2 rounded-full transition-all duration-700"
                style={{ width: `${Math.min(100, tfidfScore)}%` }}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default React.memo(FitScoreGauge);

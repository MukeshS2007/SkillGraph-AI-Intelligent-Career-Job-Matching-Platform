import React, { useState } from 'react';
import Badge from '../common/Badge';
import { CheckCircle2, AlertTriangle, Sparkles, Check } from 'lucide-react';

function SkillComparisonTable({
  matchedSkills = [],
  missingSkills = [],
  bonusSkills = [],
  className = '',
}) {
  const [activeTab, setActiveTab] = useState('all');

  return (
    <div className={`space-y-4 ${className}`}>
      {/* Tabs */}
      <div className="flex border-b border-slate-200 gap-6 text-sm font-medium">
        <button
          onClick={() => setActiveTab('all')}
          className={`pb-3 border-b-2 transition-colors ${
            activeTab === 'all'
              ? 'border-brand-600 text-brand-600 font-semibold'
              : 'border-transparent text-slate-500 hover:text-slate-700'
          }`}
        >
          Overview ({matchedSkills.length + missingSkills.length + bonusSkills.length})
        </button>
        <button
          onClick={() => setActiveTab('matched')}
          className={`pb-3 border-b-2 transition-colors flex items-center gap-1.5 ${
            activeTab === 'matched'
              ? 'border-emerald-600 text-emerald-600 font-semibold'
              : 'border-transparent text-slate-500 hover:text-slate-700'
          }`}
        >
          <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          Matched ({matchedSkills.length})
        </button>
        <button
          onClick={() => setActiveTab('missing')}
          className={`pb-3 border-b-2 transition-colors flex items-center gap-1.5 ${
            activeTab === 'missing'
              ? 'border-rose-600 text-rose-600 font-semibold'
              : 'border-transparent text-slate-500 hover:text-slate-700'
          }`}
        >
          <AlertTriangle className="w-4 h-4 text-rose-500" />
          Missing Gaps ({missingSkills.length})
        </button>
        <button
          onClick={() => setActiveTab('bonus')}
          className={`pb-3 border-b-2 transition-colors flex items-center gap-1.5 ${
            activeTab === 'bonus'
              ? 'border-purple-600 text-purple-600 font-semibold'
              : 'border-transparent text-slate-500 hover:text-slate-700'
          }`}
        >
          <Sparkles className="w-4 h-4 text-purple-500" />
          Bonus Value ({bonusSkills.length})
        </button>
      </div>

      {/* Content */}
      <div className="space-y-6 pt-2">
        {/* Matched Skills */}
        {(activeTab === 'all' || activeTab === 'matched') && (
          <div>
            <div className="flex items-center gap-2 mb-3">
              <span className="flex items-center justify-center w-5 h-5 rounded-full bg-emerald-100 text-emerald-700 text-xs">
                <Check className="w-3 h-3 stroke-3" />
              </span>
              <h4 className="text-sm font-semibold text-slate-900">
                Matched Technical Competencies ({matchedSkills.length})
              </h4>
            </div>
            {matchedSkills.length === 0 ? (
              <p className="text-xs text-slate-400 italic">No direct skill matches detected.</p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {matchedSkills.map((item, idx) => (
                  <Badge key={idx} category={item.category} size="md">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 shrink-0" />
                    {item.skill}
                  </Badge>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Missing Skills */}
        {(activeTab === 'all' || activeTab === 'missing') && (
          <div>
            <div className="flex items-center gap-2 mb-3">
              <span className="flex items-center justify-center w-5 h-5 rounded-full bg-rose-100 text-rose-700 text-xs">
                <AlertTriangle className="w-3 h-3" />
              </span>
              <h4 className="text-sm font-semibold text-slate-900">
                Identified Skill Gaps to Bridge ({missingSkills.length})
              </h4>
            </div>
            {missingSkills.length === 0 ? (
              <p className="text-xs text-emerald-600 font-medium">
                Outstanding! No missing technical skills identified for this position.
              </p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {missingSkills.map((item, idx) => (
                  <div
                    key={idx}
                    className="flex items-center gap-1.5 bg-white border border-slate-200 rounded-lg p-1.5 pr-2.5 shadow-2xs"
                  >
                    <Badge category={item.category} size="sm">
                      {item.skill}
                    </Badge>
                    <Badge priority={item.priority} size="sm">
                      {item.priority}
                    </Badge>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Bonus Skills */}
        {(activeTab === 'all' || activeTab === 'bonus') && (
          <div>
            <div className="flex items-center gap-2 mb-3">
              <span className="flex items-center justify-center w-5 h-5 rounded-full bg-purple-100 text-purple-700 text-xs">
                <Sparkles className="w-3 h-3" />
              </span>
              <h4 className="text-sm font-semibold text-slate-900">
                Candidate Bonus Competencies ({bonusSkills.length})
              </h4>
            </div>
            {bonusSkills.length === 0 ? (
              <p className="text-xs text-slate-400 italic">No additional bonus skills outside job requirements.</p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {bonusSkills.map((item, idx) => (
                  <Badge key={idx} category={item.category} size="md">
                    <Sparkles className="w-3 h-3 text-purple-500 shrink-0" />
                    {item.skill}
                  </Badge>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default React.memo(SkillComparisonTable);

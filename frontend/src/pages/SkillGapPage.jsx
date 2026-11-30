import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { matchesApi } from '../api/matches';
import { roadmapsApi } from '../api/roadmaps';
import { getErrorMessage } from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import Alert from '../components/common/Alert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import EmptyState from '../components/common/EmptyState';
import { GitFork, AlertTriangle, Compass, ArrowRight, Sparkles } from 'lucide-react';

export default function SkillGapPage() {
  const navigate = useNavigate();

  const [matches, setMatches] = useState([]);
  const [aggregatedGaps, setAggregatedGaps] = useState({ HIGH: [], MEDIUM: [], LOW: [] });
  const [isLoading, setIsLoading] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    async function loadMatches() {
      setIsLoading(true);
      try {
        const list = await matchesApi.listMatches(0, 50);
        setMatches(list || []);

        // Aggregate unique gaps across matches with count and category
        const gapMap = new Map();

        (list || []).forEach((m) => {
          (m.missing_skills || []).forEach((item) => {
            const key = item.skill;
            if (!gapMap.has(key)) {
              gapMap.set(key, {
                skill: item.skill,
                category: item.category || 'tools',
                priority: item.priority || 'MEDIUM',
                frequency: 1,
                jobs: [m.job_title],
              });
            } else {
              const existing = gapMap.get(key);
              existing.frequency += 1;
              if (!existing.jobs.includes(m.job_title)) {
                existing.jobs.push(m.job_title);
              }
            }
          });
        });

        const high = [];
        const medium = [];
        const low = [];

        gapMap.forEach((val) => {
          if (val.priority === 'HIGH') high.push(val);
          else if (val.priority === 'LOW') low.push(val);
          else medium.push(val);
        });

        // Sort by frequency descending
        high.sort((a, b) => b.frequency - a.frequency);
        medium.sort((a, b) => b.frequency - a.frequency);
        low.sort((a, b) => b.frequency - a.frequency);

        setAggregatedGaps({ HIGH: high, MEDIUM: medium, LOW: low });
      } catch (err) {
        setErrorMessage(getErrorMessage(err));
      } finally {
        setIsLoading(false);
      }
    }
    loadMatches();
  }, []);

  const handleGenerateBridgingRoadmap = async () => {
    const allGaps = [...aggregatedGaps.HIGH, ...aggregatedGaps.MEDIUM, ...aggregatedGaps.LOW];
    if (allGaps.length === 0) return;

    setIsGenerating(true);
    try {
      const skillsPayload = allGaps.slice(0, 8).map((g) => ({
        skill: g.skill,
        priority: g.priority,
        category: g.category,
      }));

      const roadmap = await roadmapsApi.generateCustomRoadmap({
        target_role: 'Target Technical Mastery',
        skills: skillsPayload,
        title: 'Bridging High-Impact Skill Gaps',
      });

      navigate(`/roadmaps/${roadmap.id}`);
    } catch (err) {
      setErrorMessage(getErrorMessage(err));
      setIsGenerating(false);
    }
  };

  if (isLoading) {
    return <LoadingSpinner fullPage message="Aggregating missing skill frequencies across job matches..." />;
  }

  const totalGapsCount =
    aggregatedGaps.HIGH.length + aggregatedGaps.MEDIUM.length + aggregatedGaps.LOW.length;

  if (matches.length === 0 || totalGapsCount === 0) {
    return (
      <EmptyState
        icon={GitFork}
        title="No skill gaps detected yet"
        description="Run compatibility matches between your resume and target job descriptions to identify missing technical skills."
        actionText="Evaluate Job Matches"
        onAction={() => navigate('/matching')}
      />
    );
  }

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Cross-Job Skill Gap Matrix
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Aggregated technical skill deficiencies weighted by criticality and demand frequency.
          </p>
        </div>
        <Button
          variant="primary"
          size="md"
          isLoading={isGenerating}
          onClick={handleGenerateBridgingRoadmap}
        >
          <Compass className="w-4 h-4 mr-1.5" />
          Generate Bridging Roadmap
        </Button>
      </div>

      {errorMessage && (
        <Alert type="error" onClose={() => setErrorMessage('')}>
          {errorMessage}
        </Alert>
      )}

      {/* Critical High Priority Gaps */}
      {aggregatedGaps.HIGH.length > 0 && (
        <Card
          title="Critical Competency Gaps (High Priority)"
          subtitle="Core programming languages and key framework requirements"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {aggregatedGaps.HIGH.map((item, idx) => (
              <div
                key={idx}
                className="p-4 rounded-xl border border-rose-200 bg-rose-50/20 flex items-start justify-between gap-3"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-sm text-slate-900">{item.skill}</span>
                    <Badge category={item.category} size="sm">
                      {item.category.replace('_', ' ')}
                    </Badge>
                  </div>
                  <p className="text-xs text-slate-500 mt-1">
                    Demanded in {item.frequency} analyzed position{item.frequency > 1 ? 's' : ''}: {item.jobs.join(', ')}
                  </p>
                </div>
                <Badge priority="HIGH" size="sm">
                  HIGH
                </Badge>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Secondary Medium Priority Gaps */}
      {aggregatedGaps.MEDIUM.length > 0 && (
        <Card
          title="Important Secondary Gaps (Medium Priority)"
          subtitle="Databases, containerization, cloud, and machine learning infrastructure"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {aggregatedGaps.MEDIUM.map((item, idx) => (
              <div
                key={idx}
                className="p-4 rounded-xl border border-amber-200 bg-amber-50/20 flex items-start justify-between gap-3"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-sm text-slate-900">{item.skill}</span>
                    <Badge category={item.category} size="sm">
                      {item.category.replace('_', ' ')}
                    </Badge>
                  </div>
                  <p className="text-xs text-slate-500 mt-1">
                    Demanded in {item.frequency} position{item.frequency > 1 ? 's' : ''}
                  </p>
                </div>
                <Badge priority="MEDIUM" size="sm">
                  MEDIUM
                </Badge>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Supporting Low Priority Gaps */}
      {aggregatedGaps.LOW.length > 0 && (
        <Card
          title="Supporting Tools & Workflows (Low Priority)"
          subtitle="Collaboration tools, version control, and developer workflows"
        >
          <div className="flex flex-wrap gap-2.5">
            {aggregatedGaps.LOW.map((item, idx) => (
              <div
                key={idx}
                className="flex items-center gap-2 p-2 px-3 rounded-lg border border-slate-200 bg-white"
              >
                <span className="text-sm font-semibold text-slate-800">{item.skill}</span>
                <span className="text-[11px] text-slate-400">({item.frequency}x)</span>
                <Badge category={item.category} size="sm">
                  {item.category}
                </Badge>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

import React, { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { matchesApi } from '../api/matches';
import { roadmapsApi } from '../api/roadmaps';
import { getErrorMessage } from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import Alert from '../components/common/Alert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import FitScoreGauge from '../components/matching/FitScoreGauge';
import CategoryBreakdown from '../components/matching/CategoryBreakdown';
import SkillComparisonTable from '../components/matching/SkillComparisonTable';
import {
  Compass,
  ArrowRight,
  ShieldAlert,
  ArrowLeft,
  Calendar,
  Building,
  Target,
} from 'lucide-react';

export default function MatchResultPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [matchData, setMatchData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isGeneratingRoadmap, setIsGeneratingRoadmap] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    async function fetchMatch() {
      setIsLoading(true);
      try {
        const data = await matchesApi.getMatch(id);
        setMatchData(data);
      } catch (err) {
        setErrorMessage(getErrorMessage(err));
      } finally {
        setIsLoading(false);
      }
    }
    fetchMatch();
  }, [id]);

  const handleGenerateRoadmap = async () => {
    if (!matchData) return;
    setIsGeneratingRoadmap(true);
    try {
      const roadmap = await roadmapsApi.generateRoadmapFromMatch({
        match_id: matchData.id,
      });
      navigate(`/roadmaps/${roadmap.id}`);
    } catch (err) {
      setErrorMessage(getErrorMessage(err));
      setIsGeneratingRoadmap(false);
    }
  };

  if (isLoading) {
    return <LoadingSpinner fullPage message="Analyzing multi-tier skill vectors and embeddings..." />;
  }

  if (!matchData) {
    return (
      <div className="text-center py-12">
        <h3 className="text-lg font-bold text-slate-800">Match Record Not Found</h3>
        <p className="text-sm text-slate-500 mt-1 mb-4">
          The requested compatibility assessment could not be retrieved.
        </p>
        <Link to="/matching">
          <Button variant="primary">Return to Job Matching</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      {/* Navigation back and Actions */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-200">
        <div>
          <Link
            to="/history"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800 mb-2"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Analysis History
          </Link>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">
            {matchData.job_title}
          </h1>
          <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 mt-1">
            <span className="flex items-center gap-1">
              <Building className="w-3.5 h-3.5 text-slate-400" />
              {matchData.company || 'Enterprise Position'}
            </span>
            <span>•</span>
            <span className="flex items-center gap-1">
              <Calendar className="w-3.5 h-3.5 text-slate-400" />
              {new Date(matchData.created_at).toLocaleDateString()}
            </span>
          </div>
        </div>

        {/* Action Button: Generate Roadmap */}
        <Button
          variant="primary"
          size="lg"
          isLoading={isGeneratingRoadmap}
          onClick={handleGenerateRoadmap}
          className="shadow-lg shadow-brand-500/20"
        >
          <Compass className="w-4 h-4 mr-2" />
          Generate Learning Roadmap <ArrowRight className="w-4 h-4 ml-1.5" />
        </Button>
      </div>

      {errorMessage && (
        <Alert type="error" onClose={() => setErrorMessage('')}>
          {errorMessage}
        </Alert>
      )}

      {/* Main Score & Fit Tier Card */}
      <Card>
        <FitScoreGauge
          score={matchData.overall_score}
          tier={matchData.fit_tier}
          coverageScore={matchData.skill_coverage_score}
          semanticScore={matchData.semantic_score}
          tfidfScore={matchData.tfidf_score}
        />

        {matchData.summary_statement && (
          <div className="mt-6 pt-5 border-t border-slate-100">
            <p className="text-xs text-slate-400 font-semibold uppercase tracking-wider mb-1">
              Executive Evaluation Summary
            </p>
            <p className="text-sm text-slate-700 leading-relaxed font-normal">
              {matchData.summary_statement}
            </p>
          </div>
        )}
      </Card>

      {/* Detailed Skill Breakdown Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Category Progress (1 col) */}
        <div className="space-y-6">
          <Card title="Category Coverage" subtitle="Direct coverage per skill category">
            <CategoryBreakdown breakdown={matchData.category_breakdown} />
          </Card>
        </div>

        {/* Right Column: Matched, Missing, Bonus Skills (2 cols) */}
        <div className="lg:col-span-2 space-y-6">
          <Card title="Technical Competency Breakdown" subtitle="Detailed overlap analysis">
            <SkillComparisonTable
              matchedSkills={matchData.matched_skills || []}
              missingSkills={matchData.missing_skills || []}
              bonusSkills={matchData.bonus_skills || []}
            />
          </Card>
        </div>
      </div>

      {/* Mandatory Non-Hiring Probability Disclaimer Banner */}
      <div className="p-4 rounded-xl bg-slate-100 border border-slate-200 text-xs text-slate-600 flex items-start gap-3">
        <ShieldAlert className="w-5 h-5 text-slate-500 shrink-0 mt-0.5" />
        <div className="leading-relaxed">
          <span className="font-semibold text-slate-800">Ethical AI Assessment Notice: </span>
          {matchData.disclaimer ||
            'The SkillGraph compatibility score measures technical qualification overlap, domain alignment, and skill coverage between the candidate profile and job requirements. It is an objective competency assessment and is not a prediction of hiring decisions, interview performance, or job offer probability.'}
        </div>
      </div>
    </div>
  );
}

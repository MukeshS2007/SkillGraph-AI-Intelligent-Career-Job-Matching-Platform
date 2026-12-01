import React, { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { resumesApi } from '../api/resumes';
import { jobsApi } from '../api/jobs';
import { matchesApi } from '../api/matches';
import { roadmapsApi } from '../api/roadmaps';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import LoadingSpinner from '../components/common/LoadingSpinner';
import EmptyState from '../components/common/EmptyState';
import {
  FileText,
  Briefcase,
  Target,
  Compass,
  ArrowRight,
  TrendingUp,
  Clock,
  CheckCircle2,
  AlertCircle,
} from 'lucide-react';

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [resumes, setResumes] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [matches, setMatches] = useState([]);
  const [roadmaps, setRoadmaps] = useState([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;
    async function loadDashboardData() {
      setIsLoading(true);
      try {
        const [resList, jobList, matchList, roadmapList] = await Promise.all([
          resumesApi.listResumes(0, 5),
          jobsApi.listJobs(0, 5),
          matchesApi.listMatches(0, 5),
          roadmapsApi.listRoadmaps(0, 5),
        ]);
        if (!isMounted) return;
        setResumes(resList || []);
        setJobs(jobList || []);
        setMatches(matchList || []);
        setRoadmaps(roadmapList || []);
      } catch (err) {
        console.error('Failed to load dashboard data:', err);
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }
    loadDashboardData();
    return () => {
      isMounted = false;
    };
  }, []);

  const activeRoadmap = useMemo(
    () => roadmaps.find((r) => r.status === 'IN_PROGRESS') || roadmaps[0],
    [roadmaps]
  );

  const totalMasteredSkills = useMemo(
    () => roadmaps.reduce((acc, r) => acc + (r.completed_skills || 0), 0),
    [roadmaps]
  );

  if (isLoading) {
    return <LoadingSpinner fullPage message="Aggregating career intelligence metrics..." />;
  }

  return (
    <div className="space-y-8">
      {/* Welcome Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Welcome back, {user?.full_name?.split(' ')[0] || 'Engineer'}
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Real-time technical competencies, job fit analyses, and skill progression.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Link to="/resumes/upload">
            <Button variant="outline" size="md">
              Upload Resume
            </Button>
          </Link>
          <Link to="/matching">
            <Button variant="primary" size="md">
              <Target className="w-4 h-4 mr-1.5" />
              Evaluate Job Match
            </Button>
          </Link>
        </div>
      </div>

      {/* Metric Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6">
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Resumes Extracted</p>
              <h3 className="text-2xl font-extrabold text-slate-900 mt-1">{resumes.length}</h3>
            </div>
            <div className="w-10 h-10 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center">
              <FileText className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-xs text-slate-400">
            {resumes.length > 0 ? 'NLP parsed & categorized' : 'No resumes uploaded yet'}
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Target Positions</p>
              <h3 className="text-2xl font-extrabold text-slate-900 mt-1">{jobs.length}</h3>
            </div>
            <div className="w-10 h-10 rounded-xl bg-purple-50 text-purple-600 flex items-center justify-center">
              <Briefcase className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-xs text-slate-400">
            {jobs.length > 0 ? 'Requirements indexed' : 'No jobs added yet'}
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Match Analyses</p>
              <h3 className="text-2xl font-extrabold text-slate-900 mt-1">{matches.length}</h3>
            </div>
            <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <Target className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-xs text-slate-400">
            {matches.length > 0 ? 'Hybrid scoring computed' : 'No analyses run yet'}
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Active Roadmaps</p>
              <h3 className="text-2xl font-extrabold text-slate-900 mt-1">{roadmaps.length}</h3>
            </div>
            <div className="w-10 h-10 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
              <Compass className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-xs text-slate-400">
            {roadmaps.length > 0 ? `${totalMasteredSkills} skills mastered` : 'No roadmaps generated'}
          </div>
        </Card>
      </div>

      {/* Main Two-Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Recent Matches (2 cols) */}
        <div className="lg:col-span-2 space-y-6">
          <Card
            title="Recent Match Analyses"
            subtitle="Recent multi-tier compatibility assessments"
            action={
              matches.length > 0 && (
                <Link to="/history" className="text-xs font-medium text-brand-600 hover:text-brand-700">
                  View all ({matches.length})
                </Link>
              )
            }
          >
            {matches.length === 0 ? (
              <EmptyState
                icon={Target}
                title="No match analyses yet"
                description="Upload a resume and enter a target job description to run your first hybrid AI compatibility match."
                actionText="Evaluate First Match"
                onAction={() => navigate('/matching')}
              />
            ) : (
              <div className="divide-y divide-slate-100">
                {matches.map((item) => (
                  <div
                    key={item.id}
                    className="py-4 first:pt-0 last:pb-0 flex items-center justify-between gap-4"
                  >
                    <div className="min-w-0">
                      <h4 className="text-sm font-semibold text-slate-900 truncate">
                        {item.job_title}
                      </h4>
                      <p className="text-xs text-slate-500 mt-0.5">
                        {item.company || 'Enterprise Position'} • {new Date(item.created_at).toLocaleDateString()}
                      </p>
                    </div>

                    <div className="flex items-center gap-4 shrink-0">
                      <div className="text-right">
                        <div className="text-base font-bold text-slate-900">
                          {Math.round(item.overall_score)}%
                        </div>
                        <Badge
                          variant={
                            item.overall_score >= 80
                              ? 'success'
                              : item.overall_score >= 60
                              ? 'brand'
                              : 'warning'
                          }
                          size="sm"
                        >
                          {item.fit_tier || 'Analyzed'}
                        </Badge>
                      </div>

                      <Link to={`/matching/results/${item.id}`}>
                        <Button variant="outline" size="sm">
                          Details
                        </Button>
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>

          {/* Quick Resumes Card */}
          <Card
            title="Uploaded Resumes"
            subtitle="Parsed candidate profiles ready for evaluation"
            action={
              <Link to="/resumes/upload" className="text-xs font-medium text-brand-600 hover:text-brand-700">
                Upload New
              </Link>
            }
          >
            {resumes.length === 0 ? (
              <EmptyState
                icon={FileText}
                title="No resumes on file"
                description="Upload your PDF resume to extract programming languages, frameworks, cloud tools, and databases."
                actionText="Upload PDF Resume"
                onAction={() => navigate('/resumes/upload')}
              />
            ) : (
              <div className="divide-y divide-slate-100">
                {resumes.map((r) => (
                  <div key={r.id} className="py-3 first:pt-0 last:pb-0 flex items-center justify-between">
                    <div>
                      <h5 className="text-sm font-medium text-slate-900">{r.file_name}</h5>
                      <p className="text-xs text-slate-400 mt-0.5">
                        {r.total_skills_count ?? r.skills_count ?? 0} technical skills extracted • {Math.round(r.file_size_bytes / 1024)} KB
                      </p>
                    </div>
                    <Link to={`/resumes/${r.id}`}>
                      <Button variant="ghost" size="sm">
                        View Skills <ArrowRight className="w-3.5 h-3.5 ml-1" />
                      </Button>
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>

        {/* Right Column: Active Learning Roadmap (1 col) */}
        <div className="space-y-6">
          <Card
            title="Active Learning Roadmap"
            subtitle="DAG-scheduled skill gap bridging"
            action={
              roadmaps.length > 0 && (
                <Link to="/roadmaps" className="text-xs font-medium text-brand-600 hover:text-brand-700">
                  All Paths
                </Link>
              )
            }
          >
            {!activeRoadmap ? (
              <EmptyState
                icon={Compass}
                title="No roadmap in progress"
                description="Generate a personalized roadmap directly from missing skills detected in your job match analyses."
                actionText="View Matching"
                onAction={() => navigate('/matching')}
              />
            ) : (
              <div className="space-y-4">
                <div>
                  <h4 className="text-sm font-bold text-slate-900">{activeRoadmap.title}</h4>
                  <p className="text-xs text-slate-500 mt-0.5">Target: {activeRoadmap.target_role}</p>
                </div>

                {/* Progress bar */}
                <div>
                  <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1.5">
                    <span>Mastery Progress</span>
                    <span>{Math.round(activeRoadmap.completion_percentage)}%</span>
                  </div>
                  <div className="w-full bg-slate-100 h-2.5 rounded-full overflow-hidden">
                    <div
                      className="bg-brand-600 h-2.5 rounded-full transition-all duration-700"
                      style={{ width: `${activeRoadmap.completion_percentage}%` }}
                    />
                  </div>
                </div>

                {/* Hours and counts */}
                <div className="grid grid-cols-2 gap-3 py-3 border-y border-slate-100 text-center">
                  <div>
                    <span className="text-[11px] text-slate-400 block uppercase">Completed</span>
                    <span className="text-sm font-bold text-slate-800">
                      {activeRoadmap.completed_skills} / {activeRoadmap.total_skills} skills
                    </span>
                  </div>
                  <div>
                    <span className="text-[11px] text-slate-400 block uppercase">Time Invested</span>
                    <span className="text-sm font-bold text-slate-800">
                      {activeRoadmap.completed_hours} hrs
                    </span>
                  </div>
                </div>

                <Link to={`/roadmaps/${activeRoadmap.id}`}>
                  <Button variant="primary" size="md" className="w-full">
                    Continue Learning <ArrowRight className="w-4 h-4 ml-1.5" />
                  </Button>
                </Link>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}

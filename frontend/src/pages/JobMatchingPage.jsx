import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { resumesApi } from '../api/resumes';
import { jobsApi } from '../api/jobs';
import { matchesApi } from '../api/matches';
import { getErrorMessage } from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import Alert from '../components/common/Alert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import { Target, FileText, Briefcase, Settings2, ArrowRight, PlusCircle } from 'lucide-react';

export default function JobMatchingPage() {
  const navigate = useNavigate();

  const [resumes, setResumes] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState('');
  const [selectedJobId, setSelectedJobId] = useState('');
  const [jobMode, setJobMode] = useState('existing'); // 'existing' | 'new'

  // New Job fields
  const [newJobTitle, setNewJobTitle] = useState('');
  const [newJobCompany, setNewJobCompany] = useState('');
  const [newJobText, setNewJobText] = useState('');

  // Config weights
  const [showConfig, setShowConfig] = useState(false);
  const [weightSkill, setWeightSkill] = useState(0.50);
  const [weightSemantic, setWeightSemantic] = useState(0.35);
  const [weightTfidf, setWeightTfidf] = useState(0.15);

  const [isLoading, setIsLoading] = useState(true);
  const [isMatching, setIsMatching] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    async function loadData() {
      setIsLoading(true);
      try {
        const [resList, jobList] = await Promise.all([
          resumesApi.listResumes(),
          jobsApi.listJobs(),
        ]);
        setResumes(resList || []);
        setJobs(jobList || []);
        if (resList && resList.length > 0) setSelectedResumeId(resList[0].id);
        if (jobList && jobList.length > 0) setSelectedJobId(jobList[0].id);
        else setJobMode('new');
      } catch (err) {
        setErrorMessage(getErrorMessage(err));
      } finally {
        setIsLoading(false);
      }
    }
    loadData();
  }, []);

  const handleRunMatch = async (e) => {
    e.preventDefault();
    setErrorMessage('');

    if (!selectedResumeId) {
      setErrorMessage('Please select a resume profile to evaluate.');
      return;
    }

    let targetJobId = selectedJobId;

    setIsMatching(true);

    try {
      // If user is adding a new job description on the fly
      if (jobMode === 'new') {
        if (!newJobTitle.trim() || !newJobText.trim()) {
          setErrorMessage('Please provide a job title and description text.');
          setIsMatching(false);
          return;
        }
        const createdJob = await jobsApi.createJob({
          title: newJobTitle.trim(),
          company: newJobCompany.trim() || null,
          raw_text: newJobText.trim(),
        });
        targetJobId = createdJob.id;
      }

      if (!targetJobId) {
        setErrorMessage('Please select or create a job posting.');
        setIsMatching(false);
        return;
      }

      const config = showConfig
        ? {
            weight_skill_coverage: parseFloat(weightSkill),
            weight_semantic: parseFloat(weightSemantic),
            weight_tfidf: parseFloat(weightTfidf),
          }
        : null;

      const matchResult = await matchesApi.computeMatch({
        resume_id: selectedResumeId,
        job_id: targetJobId,
        config,
      });

      navigate(`/matching/results/${matchResult.id}`);
    } catch (err) {
      setErrorMessage(getErrorMessage(err));
      setIsMatching(false);
    }
  };

  if (isLoading) {
    return <LoadingSpinner fullPage message="Loading resumes and position profiles..." />;
  }

  if (resumes.length === 0) {
    return (
      <div className="max-w-xl mx-auto py-12 text-center">
        <div className="w-16 h-16 rounded-2xl bg-brand-50 border border-brand-200 text-brand-600 mx-auto flex items-center justify-center mb-4">
          <FileText className="w-8 h-8" />
        </div>
        <h2 className="text-xl font-bold text-slate-900 mb-2">Resume Required for Matching</h2>
        <p className="text-sm text-slate-500 mb-6">
          You haven't uploaded any resumes yet. Upload a PDF resume to extract technical skills before running compatibility matches.
        </p>
        <Link to="/resumes/upload">
          <Button variant="primary" size="lg">
            Upload PDF Resume
          </Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Job Fit & Compatibility Engine
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Compute multi-tier hybrid match scores combining skill coverage, semantic embedding alignment, and TF-IDF similarity.
        </p>
      </div>

      {errorMessage && (
        <Alert type="error" onClose={() => setErrorMessage('')}>
          {errorMessage}
        </Alert>
      )}

      <form onSubmit={handleRunMatch} className="space-y-6">
        {/* Step 1: Select Candidate Resume */}
        <Card title="1. Select Candidate Profile" subtitle="Select an extracted resume from your repository">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {resumes.map((r) => (
              <label
                key={r.id}
                className={`flex items-start gap-3 p-3.5 rounded-xl border cursor-pointer transition-all ${
                  selectedResumeId === r.id
                    ? 'border-brand-600 bg-brand-50/40 ring-1 ring-brand-500 shadow-xs'
                    : 'border-slate-200 bg-white hover:bg-slate-50'
                }`}
              >
                <input
                  type="radio"
                  name="resume_select"
                  checked={selectedResumeId === r.id}
                  onChange={() => setSelectedResumeId(r.id)}
                  className="mt-1 text-brand-600 focus:ring-brand-500"
                />
                <div className="min-w-0">
                  <div className="font-semibold text-sm text-slate-900 truncate">
                    {r.file_name}
                  </div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    {r.skills_count} skills extracted • {new Date(r.created_at).toLocaleDateString()}
                  </div>
                </div>
              </label>
            ))}
          </div>
        </Card>

        {/* Step 2: Target Job Description */}
        <Card title="2. Specify Target Position" subtitle="Select an existing job description or paste a new one">
          {jobs.length > 0 && (
            <div className="flex gap-4 border-b border-slate-100 pb-4 mb-4 text-xs font-semibold">
              <button
                type="button"
                onClick={() => setJobMode('existing')}
                className={`pb-1 border-b-2 transition-colors ${
                  jobMode === 'existing'
                    ? 'border-brand-600 text-brand-600'
                    : 'border-transparent text-slate-400 hover:text-slate-600'
                }`}
              >
                Choose Existing ({jobs.length})
              </button>
              <button
                type="button"
                onClick={() => setJobMode('new')}
                className={`pb-1 border-b-2 transition-colors flex items-center gap-1 ${
                  jobMode === 'new'
                    ? 'border-brand-600 text-brand-600'
                    : 'border-transparent text-slate-400 hover:text-slate-600'
                }`}
              >
                <PlusCircle className="w-3.5 h-3.5" />
                Add New Job Description
              </button>
            </div>
          )}

          {jobMode === 'existing' && jobs.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {jobs.map((j) => (
                <label
                  key={j.id}
                  className={`flex items-start gap-3 p-3.5 rounded-xl border cursor-pointer transition-all ${
                    selectedJobId === j.id
                      ? 'border-brand-600 bg-brand-50/40 ring-1 ring-brand-500 shadow-xs'
                      : 'border-slate-200 bg-white hover:bg-slate-50'
                  }`}
                >
                  <input
                    type="radio"
                    name="job_select"
                    checked={selectedJobId === j.id}
                    onChange={() => setSelectedJobId(j.id)}
                    className="mt-1 text-brand-600 focus:ring-brand-500"
                  />
                  <div className="min-w-0">
                    <div className="font-semibold text-sm text-slate-900 truncate">
                      {j.title}
                    </div>
                    <div className="text-xs text-slate-500 mt-0.5">
                      {j.company || 'Enterprise Position'} • {j.required_skills_count} requirements
                    </div>
                  </div>
                </label>
              ))}
            </div>
          ) : (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                    Job Title *
                  </label>
                  <input
                    type="text"
                    required
                    value={newJobTitle}
                    onChange={(e) => setNewJobTitle(e.target.value)}
                    placeholder="e.g. Senior Backend Engineer"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                    Company Name (Optional)
                  </label>
                  <input
                    type="text"
                    value={newJobCompany}
                    onChange={(e) => setNewJobCompany(e.target.value)}
                    placeholder="e.g. Stripe, Airbnb"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Full Job Description & Requirements *
                </label>
                <textarea
                  required
                  rows={5}
                  value={newJobText}
                  onChange={(e) => setNewJobText(e.target.value)}
                  placeholder="Paste complete job requirements, required technologies (Python, FastAPI, Docker, Kubernetes, etc.), responsibilities..."
                  className="w-full p-3 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 font-mono text-xs leading-relaxed"
                />
              </div>
            </div>
          )}
        </Card>

        {/* Step 3: Optional Scoring Weights Toggle */}
        <div className="p-4 rounded-xl bg-white border border-slate-200">
          <button
            type="button"
            onClick={() => setShowConfig(!showConfig)}
            className="flex items-center justify-between w-full text-xs font-semibold text-slate-700 hover:text-slate-900"
          >
            <span className="flex items-center gap-1.5">
              <Settings2 className="w-4 h-4 text-slate-500" />
              Advanced Algorithm Weight Tuning (Optional)
            </span>
            <span className="text-brand-600 underline">
              {showConfig ? 'Hide Config' : 'Customize Weights'}
            </span>
          </button>

          {showConfig && (
            <div className="mt-4 pt-4 border-t border-slate-100 grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
              <div>
                <label className="font-medium text-slate-700">Skill Coverage Weight: {weightSkill}</label>
                <input
                  type="range"
                  min="0.1"
                  max="0.8"
                  step="0.05"
                  value={weightSkill}
                  onChange={(e) => setWeightSkill(parseFloat(e.target.value))}
                  className="w-full mt-1.5"
                />
              </div>
              <div>
                <label className="font-medium text-slate-700">Semantic Alignment: {weightSemantic}</label>
                <input
                  type="range"
                  min="0.1"
                  max="0.6"
                  step="0.05"
                  value={weightSemantic}
                  onChange={(e) => setWeightSemantic(parseFloat(e.target.value))}
                  className="w-full mt-1.5"
                />
              </div>
              <div>
                <label className="font-medium text-slate-700">TF-IDF Lexical: {weightTfidf}</label>
                <input
                  type="range"
                  min="0.05"
                  max="0.4"
                  step="0.05"
                  value={weightTfidf}
                  onChange={(e) => setWeightTfidf(parseFloat(e.target.value))}
                  className="w-full mt-1.5"
                />
              </div>
            </div>
          )}
        </div>

        {/* Submit */}
        <div className="flex justify-end pt-2">
          <Button
            type="submit"
            variant="primary"
            size="lg"
            isLoading={isMatching}
            className="px-8 shadow-lg shadow-brand-500/20"
          >
            <Target className="w-4 h-4 mr-2" />
            Compute Hybrid Compatibility Match <ArrowRight className="w-4 h-4 ml-1.5" />
          </Button>
        </div>
      </form>
    </div>
  );
}

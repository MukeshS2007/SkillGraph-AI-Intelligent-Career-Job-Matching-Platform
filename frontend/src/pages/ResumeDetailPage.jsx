import React, { useEffect, useRef, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { resumesApi } from '../api/resumes';
import { getErrorMessage } from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import LoadingSpinner from '../components/common/LoadingSpinner';
import EmptyState from '../components/common/EmptyState';
import Alert from '../components/common/Alert';
import {
  FileText,
  Trash2,
  ArrowRight,
  Calendar,
  Layers,
  FileCheck,
  Target,
} from 'lucide-react';

export default function ResumeDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [resumes, setResumes] = useState([]);
  const [selectedResume, setSelectedResume] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState('');
  const [deleteLoading, setDeleteLoading] = useState(false);
  const activeDetailIdRef = useRef(null);

  // Fetch resume inventory once on mount (or alongside initial detail if :id is provided)
  useEffect(() => {
    let isMounted = true;
    async function initResumes() {
      setIsLoading(true);
      try {
        if (id) {
          const [list, detail] = await Promise.all([
            resumesApi.listResumes(0, 50),
            resumesApi.getResume(id),
          ]);
          if (!isMounted) return;
          setResumes(list || []);
          setSelectedResume(detail);
          activeDetailIdRef.current = detail?.id || id;
        } else {
          const list = await resumesApi.listResumes(0, 50);
          if (!isMounted) return;
          setResumes(list || []);
          if (list && list.length > 0) {
            const detail = await resumesApi.getResume(list[0].id);
            if (!isMounted) return;
            setSelectedResume(detail);
            activeDetailIdRef.current = detail?.id || list[0].id;
          }
        }
      } catch (err) {
        if (isMounted) setErrorMessage(getErrorMessage(err));
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }
    initResumes();
    return () => {
      isMounted = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Fetch only the selected resume detail when route :id changes
  useEffect(() => {
    if (!id || activeDetailIdRef.current === id) return;
    let isMounted = true;
    async function loadDetail() {
      setIsLoading(true);
      try {
        const detail = await resumesApi.getResume(id);
        if (!isMounted) return;
        setSelectedResume(detail);
        activeDetailIdRef.current = detail?.id || id;
      } catch (err) {
        if (isMounted) setErrorMessage(getErrorMessage(err));
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }
    loadDetail();
    return () => {
      isMounted = false;
    };
  }, [id]);

  const handleSelectResume = (resumeId) => {
    if (resumeId === activeDetailIdRef.current) return;
    navigate(`/resumes/${resumeId}`, { replace: true });
  };

  const handleDelete = async (resumeId) => {
    if (!window.confirm('Are you sure you want to delete this resume?')) return;
    setDeleteLoading(true);
    try {
      await resumesApi.deleteResume(resumeId);
      const remaining = resumes.filter((r) => r.id !== resumeId);
      setResumes(remaining);
      if (remaining.length > 0) {
        const nextId = remaining[0].id;
        activeDetailIdRef.current = null;
        if (id === nextId) {
          const detail = await resumesApi.getResume(nextId);
          setSelectedResume(detail);
          activeDetailIdRef.current = nextId;
        } else {
          navigate(`/resumes/${nextId}`, { replace: true });
        }
      } else {
        activeDetailIdRef.current = null;
        setSelectedResume(null);
      }
    } catch (err) {
      setErrorMessage(getErrorMessage(err));
    } finally {
      setDeleteLoading(false);
    }
  };

  if (isLoading && !selectedResume) {
    return <LoadingSpinner fullPage message="Loading resume profiles..." />;
  }

  if (resumes.length === 0) {
    return (
      <EmptyState
        icon={FileText}
        title="No resumes uploaded yet"
        description="Upload your PDF resume to extract structured technical competencies."
        actionText="Upload Resume"
        onAction={() => navigate('/resumes/upload')}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Resume Skill Extraction Details
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Inspecting canonical technical competencies extracted from PDF documents.
          </p>
        </div>
        <Link to="/resumes/upload">
          <Button variant="primary" size="md">
            Upload Another Resume
          </Button>
        </Link>
      </div>

      {errorMessage && (
        <Alert type="error" onClose={() => setErrorMessage('')}>
          {errorMessage}
        </Alert>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Left List Column */}
        <div className="lg:col-span-1 space-y-2">
          <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
            Uploaded Documents ({resumes.length})
          </h3>
          <div className="space-y-1.5">
            {resumes.map((r) => (
              <button
                key={r.id}
                onClick={() => handleSelectResume(r.id)}
                className={`w-full text-left p-3 rounded-xl border text-sm transition-all ${
                  selectedResume?.id === r.id
                    ? 'border-brand-500 bg-brand-50/50 shadow-xs'
                    : 'border-slate-200 bg-white hover:bg-slate-50'
                }`}
              >
                <div className="font-semibold text-slate-900 truncate">{r.file_name}</div>
                <div className="text-xs text-slate-400 mt-1 flex items-center justify-between">
                  <span>{r.skills_count} skills</span>
                  <span>{new Date(r.created_at).toLocaleDateString()}</span>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Right Detail Column */}
        <div className="lg:col-span-3 space-y-6">
          {selectedResume && (
            <>
              {/* Document Summary Card */}
              <Card>
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-100">
                  <div>
                    <h2 className="text-lg font-bold text-slate-900">
                      {selectedResume.file_name}
                    </h2>
                    <p className="text-xs text-slate-500 mt-0.5 flex items-center gap-2">
                      <Calendar className="w-3.5 h-3.5" />
                      Uploaded on {new Date(selectedResume.created_at).toLocaleString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Link to="/matching">
                      <Button variant="primary" size="sm">
                        <Target className="w-4 h-4 mr-1.5" /> Run Job Match
                      </Button>
                    </Link>
                    <Button
                      variant="danger"
                      size="sm"
                      isLoading={deleteLoading}
                      onClick={() => handleDelete(selectedResume.id)}
                    >
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                </div>

                {/* Metadata stats */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 py-4 border-b border-slate-100 text-center">
                  <div>
                    <span className="text-[11px] text-slate-400 uppercase font-medium">Skills Extracted</span>
                    <div className="text-xl font-bold text-slate-900 mt-0.5">
                      {selectedResume.metadata?.total_skills_count || 0}
                    </div>
                  </div>
                  <div>
                    <span className="text-[11px] text-slate-400 uppercase font-medium">Page Count</span>
                    <div className="text-xl font-bold text-slate-900 mt-0.5">
                      {selectedResume.metadata?.page_count || 1}
                    </div>
                  </div>
                  <div>
                    <span className="text-[11px] text-slate-400 uppercase font-medium">Word Count</span>
                    <div className="text-xl font-bold text-slate-900 mt-0.5">
                      {selectedResume.metadata?.word_count || 0}
                    </div>
                  </div>
                  <div>
                    <span className="text-[11px] text-slate-400 uppercase font-medium">File Size</span>
                    <div className="text-xl font-bold text-slate-900 mt-0.5">
                      {Math.round((selectedResume.file_size_bytes || 0) / 1024)} KB
                    </div>
                  </div>
                </div>

                {/* Categorized Skills */}
                <div className="pt-5 space-y-4">
                  <h3 className="text-sm font-bold text-slate-900">
                    Categorized Technical Skill Graph
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {Object.entries(selectedResume.parsed_skills || {}).map(([category, skills]) => (
                      <div key={category} className="p-4 rounded-xl bg-slate-50 border border-slate-200/80">
                        <div className="flex items-center justify-between mb-2.5">
                          <span className="text-xs font-bold text-slate-700 capitalize">
                            {category.replace('_', ' ')}
                          </span>
                          <span className="text-xs font-semibold text-slate-400">
                            {skills.length}
                          </span>
                        </div>
                        {skills.length === 0 ? (
                          <p className="text-xs text-slate-400 italic">No skills in this category</p>
                        ) : (
                          <div className="flex flex-wrap gap-1.5">
                            {skills.map((s, idx) => (
                              <Badge key={idx} category={category} size="md">
                                {s}
                              </Badge>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              </Card>

              {/* Raw Text Preview Collapsible */}
              <Card title="Raw Extracted Resume Text" subtitle="Verified PyMuPDF text stream">
                <div className="bg-slate-900 text-slate-200 font-mono text-xs p-4 rounded-lg max-h-60 overflow-y-auto whitespace-pre-wrap leading-relaxed">
                  {selectedResume.raw_text}
                </div>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

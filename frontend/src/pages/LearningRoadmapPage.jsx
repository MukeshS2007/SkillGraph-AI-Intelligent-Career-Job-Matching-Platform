import React, { useEffect, useRef, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { roadmapsApi } from '../api/roadmaps';
import { getErrorMessage } from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import Alert from '../components/common/Alert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import EmptyState from '../components/common/EmptyState';
import {
  Compass,
  CheckCircle2,
  Clock,
  ExternalLink,
  ChevronDown,
  ChevronUp,
  FolderGit2,
  BookOpen,
  Trash2,
  Layers,
  ArrowRight,
  Circle,
  PlayCircle,
} from 'lucide-react';

export default function LearningRoadmapPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [roadmaps, setRoadmaps] = useState([]);
  const [selectedRoadmap, setSelectedRoadmap] = useState(null);
  const [expandedMilestones, setExpandedMilestones] = useState({});
  const [isLoading, setIsLoading] = useState(true);
  const [updatingMilestoneId, setUpdatingMilestoneId] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');
  const activeRoadmapIdRef = useRef(null);

  // Fetch roadmap list once on mount (in parallel with detail if :id is present)
  useEffect(() => {
    let isMounted = true;
    async function initRoadmaps() {
      setIsLoading(true);
      try {
        if (id) {
          const [list, detail] = await Promise.all([
            roadmapsApi.listRoadmaps(0, 50),
            roadmapsApi.getRoadmap(id),
          ]);
          if (!isMounted) return;
          setRoadmaps(list || []);
          setSelectedRoadmap(detail);
          activeRoadmapIdRef.current = detail?.id || id;
          if (detail.milestones?.length > 0) {
            setExpandedMilestones({ [detail.milestones[0].id]: true });
          }
        } else {
          const list = await roadmapsApi.listRoadmaps(0, 50);
          if (!isMounted) return;
          setRoadmaps(list || []);
          if (list && list.length > 0) {
            const detail = await roadmapsApi.getRoadmap(list[0].id);
            if (!isMounted) return;
            setSelectedRoadmap(detail);
            activeRoadmapIdRef.current = detail?.id || list[0].id;
            if (detail.milestones?.length > 0) {
              setExpandedMilestones({ [detail.milestones[0].id]: true });
            }
          }
        }
      } catch (err) {
        if (isMounted) setErrorMessage(getErrorMessage(err));
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }
    initRoadmaps();
    return () => {
      isMounted = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Fetch only the selected roadmap detail when :id changes
  useEffect(() => {
    if (!id || activeRoadmapIdRef.current === id) return;
    let isMounted = true;
    async function loadDetail() {
      setIsLoading(true);
      try {
        const detail = await roadmapsApi.getRoadmap(id);
        if (!isMounted) return;
        setSelectedRoadmap(detail);
        activeRoadmapIdRef.current = detail?.id || id;
        if (detail.milestones?.length > 0) {
          setExpandedMilestones({ [detail.milestones[0].id]: true });
        }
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

  const handleSelectRoadmap = (roadmapId) => {
    if (roadmapId === activeRoadmapIdRef.current) return;
    navigate(`/roadmaps/${roadmapId}`, { replace: true });
  };

  const toggleExpand = (milestoneId) => {
    setExpandedMilestones((prev) => ({
      ...prev,
      [milestoneId]: !prev[milestoneId],
    }));
  };

  const handleStatusChange = async (milestoneId, currentStatus) => {
    let nextStatus = 'IN_PROGRESS';
    if (currentStatus === 'NOT_STARTED') nextStatus = 'IN_PROGRESS';
    else if (currentStatus === 'IN_PROGRESS') nextStatus = 'COMPLETED';
    else if (currentStatus === 'COMPLETED') nextStatus = 'NOT_STARTED';

    setUpdatingMilestoneId(milestoneId);
    try {
      await roadmapsApi.updateMilestoneStatus(selectedRoadmap.id, milestoneId, nextStatus);
      // Reload updated roadmap to reflect recalculated percentages and hours
      const refreshed = await roadmapsApi.getRoadmap(selectedRoadmap.id);
      setSelectedRoadmap(refreshed);

      // Also update in roadmap list summary
      setRoadmaps((prev) =>
        prev.map((r) => (r.id === refreshed.id ? { ...r, ...refreshed } : r))
      );
    } catch (err) {
      setErrorMessage(getErrorMessage(err));
    } finally {
      setUpdatingMilestoneId(null);
    }
  };

  const handleDeleteRoadmap = async () => {
    if (!selectedRoadmap) return;
    if (!window.confirm(`Delete roadmap "${selectedRoadmap.title}"?`)) return;

    try {
      await roadmapsApi.deleteRoadmap(selectedRoadmap.id);
      const remaining = roadmaps.filter((r) => r.id !== selectedRoadmap.id);
      setRoadmaps(remaining);
      if (remaining.length > 0) {
        const nextId = remaining[0].id;
        activeRoadmapIdRef.current = null;
        if (id === nextId) {
          const detail = await roadmapsApi.getRoadmap(nextId);
          setSelectedRoadmap(detail);
          activeRoadmapIdRef.current = nextId;
        } else {
          navigate(`/roadmaps/${nextId}`, { replace: true });
        }
      } else {
        activeRoadmapIdRef.current = null;
        setSelectedRoadmap(null);
      }
    } catch (err) {
      setErrorMessage(getErrorMessage(err));
    }
  };

  if (isLoading && !selectedRoadmap) {
    return <LoadingSpinner fullPage message="Scheduling prerequisite DAG milestones..." />;
  }

  if (roadmaps.length === 0) {
    return (
      <EmptyState
        icon={Compass}
        title="No learning roadmaps yet"
        description="Run a job compatibility match to generate a personalized learning roadmap from your detected skill gaps."
        actionText="Evaluate Job Match"
        onAction={() => navigate('/matching')}
      />
    );
  }

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Personalized Learning Roadmaps
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            DAG-scheduled technical skill milestones with authentic official documentation and hands-on projects.
          </p>
        </div>
        <Link to="/matching">
          <Button variant="outline" size="md">
            New Match Analysis
          </Button>
        </Link>
      </div>

      {errorMessage && (
        <Alert type="error" onClose={() => setErrorMessage('')}>
          {errorMessage}
        </Alert>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Left Sidebar: Roadmap Selection */}
        <div className="lg:col-span-1 space-y-2">
          <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
            Your Roadmaps ({roadmaps.length})
          </h3>
          <div className="space-y-1.5">
            {roadmaps.map((r) => (
              <button
                key={r.id}
                onClick={() => handleSelectRoadmap(r.id)}
                className={`w-full text-left p-3.5 rounded-xl border text-sm transition-all ${
                  selectedRoadmap?.id === r.id
                    ? 'border-brand-500 bg-brand-50/50 shadow-xs ring-1 ring-brand-500'
                    : 'border-slate-200 bg-white hover:bg-slate-50'
                }`}
              >
                <div className="font-semibold text-slate-900 truncate">{r.title}</div>
                <div className="text-xs text-slate-500 mt-0.5">{r.target_role}</div>
                <div className="mt-2.5 flex items-center justify-between text-xs">
                  <span className="font-semibold text-brand-700">
                    {Math.round(r.completion_percentage)}% done
                  </span>
                  <Badge status={r.status} size="sm">
                    {r.status}
                  </Badge>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Right Main Column: Milestones */}
        <div className="lg:col-span-3 space-y-6">
          {selectedRoadmap && (
            <>
              {/* Progress Summary Card */}
              <Card>
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-100">
                  <div>
                    <h2 className="text-xl font-bold text-slate-900">
                      {selectedRoadmap.title}
                    </h2>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Target Role: <span className="font-medium text-slate-700">{selectedRoadmap.target_role}</span>
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge status={selectedRoadmap.status} size="md">
                      {selectedRoadmap.status}
                    </Badge>
                    <Button variant="ghost" size="sm" onClick={handleDeleteRoadmap} title="Delete Roadmap">
                      <Trash2 className="w-4 h-4 text-slate-400 hover:text-rose-600" />
                    </Button>
                  </div>
                </div>

                {/* Statistics Row */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 py-4 border-b border-slate-100 text-center">
                  <div>
                    <span className="text-[11px] text-slate-400 uppercase font-medium">Completed Skills</span>
                    <div className="text-xl font-bold text-slate-900 mt-0.5">
                      {selectedRoadmap.completed_skills} / {selectedRoadmap.total_skills}
                    </div>
                  </div>
                  <div>
                    <span className="text-[11px] text-slate-400 uppercase font-medium">Completion Rate</span>
                    <div className="text-xl font-bold text-emerald-600 mt-0.5">
                      {Math.round(selectedRoadmap.completion_percentage)}%
                    </div>
                  </div>
                  <div>
                    <span className="text-[11px] text-slate-400 uppercase font-medium">Time Invested</span>
                    <div className="text-xl font-bold text-brand-600 mt-0.5">
                      {selectedRoadmap.completed_hours} hrs
                    </div>
                  </div>
                  <div>
                    <span className="text-[11px] text-slate-400 uppercase font-medium">Total Est. Hours</span>
                    <div className="text-xl font-bold text-slate-900 mt-0.5">
                      {selectedRoadmap.total_estimated_hours} hrs
                    </div>
                  </div>
                </div>

                {/* Progress bar */}
                <div className="pt-4">
                  <div className="w-full bg-slate-100 h-2.5 rounded-full overflow-hidden">
                    <div
                      className="bg-brand-600 h-2.5 rounded-full transition-all duration-700"
                      style={{ width: `${selectedRoadmap.completion_percentage}%` }}
                    />
                  </div>
                </div>
              </Card>

              {/* Milestones List */}
              <div className="space-y-4">
                <h3 className="text-sm font-bold text-slate-900 flex items-center justify-between">
                  <span>Ordered Skill Milestones ({selectedRoadmap.milestones?.length || 0})</span>
                  <span className="text-xs font-normal text-slate-500">
                    Click status circle to advance progress
                  </span>
                </h3>

                <div className="space-y-3">
                  {(selectedRoadmap.milestones || []).map((m, idx) => {
                    const isExpanded = !!expandedMilestones[m.id];
                    const isUpdating = updatingMilestoneId === m.id;

                    return (
                      <div
                        key={m.id}
                        className={`rounded-xl border transition-all ${
                          m.status === 'COMPLETED'
                            ? 'border-emerald-200 bg-emerald-50/20'
                            : m.status === 'IN_PROGRESS'
                            ? 'border-brand-300 bg-white shadow-xs'
                            : 'border-slate-200 bg-white'
                        }`}
                      >
                        {/* Milestone Main Header */}
                        <div className="p-4 flex items-center justify-between gap-4">
                          <div className="flex items-center gap-3.5 min-w-0">
                            {/* Status Toggle Button */}
                            <button
                              type="button"
                              disabled={isUpdating}
                              onClick={() => handleStatusChange(m.id, m.status)}
                              className="shrink-0 p-1 rounded-full text-slate-400 hover:text-brand-600 focus:outline-none transition-colors"
                              title={`Current: ${m.status}. Click to change.`}
                            >
                              {m.status === 'COMPLETED' ? (
                                <CheckCircle2 className="w-6 h-6 text-emerald-600 fill-emerald-100" />
                              ) : m.status === 'IN_PROGRESS' ? (
                                <PlayCircle className="w-6 h-6 text-brand-600 fill-brand-100" />
                              ) : (
                                <Circle className="w-6 h-6 text-slate-300" />
                              )}
                            </button>

                            <div>
                              <div className="flex items-center gap-2">
                                <span className="text-xs font-mono font-bold text-slate-400">
                                  #{m.order_index}
                                </span>
                                <h4
                                  className={`text-base font-bold ${
                                    m.status === 'COMPLETED'
                                      ? 'line-through text-slate-400'
                                      : 'text-slate-900'
                                  }`}
                                >
                                  {m.skill_name}
                                </h4>
                                <Badge category={m.category} size="sm">
                                  {m.category}
                                </Badge>
                                <Badge priority={m.priority} size="sm">
                                  {m.priority}
                                </Badge>
                              </div>
                              <p className="text-xs text-slate-500 mt-1 line-clamp-1">
                                {m.why_recommended}
                              </p>
                            </div>
                          </div>

                          <div className="flex items-center gap-3 shrink-0">
                            <span className="text-xs font-medium text-slate-500 flex items-center gap-1">
                              <Clock className="w-3.5 h-3.5" />
                              {m.estimated_hours}h
                            </span>
                            <button
                              type="button"
                              onClick={() => toggleExpand(m.id)}
                              className="p-1 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100"
                            >
                              {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                            </button>
                          </div>
                        </div>

                        {/* Collapsible Milestone Details */}
                        {isExpanded && (
                          <div className="px-5 pb-5 pt-2 border-t border-slate-100/80 space-y-4 text-xs">
                            {/* Prerequisites */}
                            {m.prerequisites && m.prerequisites.length > 0 && (
                              <div>
                                <span className="font-semibold text-slate-700 block mb-1.5">
                                  Prerequisites & Dependencies:
                                </span>
                                <div className="flex flex-wrap gap-2">
                                  {m.prerequisites.map((p, pIdx) => (
                                    <span
                                      key={pIdx}
                                      className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-medium ${
                                        p.already_mastered
                                          ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                          : 'bg-amber-50 text-amber-700 border border-amber-200'
                                      }`}
                                    >
                                      {p.already_mastered ? '✓ Mastered' : 'Required First'}: {p.skill}
                                    </span>
                                  ))}
                                </div>
                              </div>
                            )}

                            {/* Authentic Curated Resources */}
                            {m.resources && m.resources.length > 0 && (
                              <div>
                                <span className="font-semibold text-slate-700 block mb-1.5 flex items-center gap-1.5">
                                  <BookOpen className="w-3.5 h-3.5 text-brand-600" />
                                  Official Documentation & Learning Guides:
                                </span>
                                <div className="space-y-2">
                                  {m.resources.map((res, rIdx) => (
                                    <a
                                      key={rIdx}
                                      href={res.url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 hover:bg-slate-100 border border-slate-200 text-slate-800 transition-colors group"
                                    >
                                      <div>
                                        <div className="font-semibold text-slate-900 group-hover:text-brand-600 flex items-center gap-1.5">
                                          {res.title}
                                          <ExternalLink className="w-3 h-3 text-slate-400 group-hover:text-brand-600" />
                                        </div>
                                        <p className="text-[11px] text-slate-500 mt-0.5">
                                          {res.description}
                                        </p>
                                      </div>
                                      <span className="text-[10px] font-semibold uppercase text-emerald-600 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded">
                                        Free / Official
                                      </span>
                                    </a>
                                  ))}
                                </div>
                              </div>
                            )}

                            {/* Practical Hands-on Capstone Project */}
                            {m.project && m.project.title && (
                              <div className="p-3.5 rounded-xl bg-brand-50/40 border border-brand-200/80">
                                <div className="flex items-center gap-1.5 font-bold text-slate-900 mb-1">
                                  <FolderGit2 className="w-4 h-4 text-brand-600" />
                                  Hands-on Capstone: {m.project.title}
                                </div>
                                <p className="text-slate-600 mb-2">{m.project.description}</p>
                                <div className="flex items-center justify-between text-[11px] pt-1 border-t border-brand-100 text-slate-500">
                                  <span>
                                    Deliverable: <strong className="text-slate-800">{m.project.deliverable}</strong>
                                  </span>
                                  <span className="font-mono text-slate-600">
                                    {(m.project.tech_stack || []).join(' • ')}
                                  </span>
                                </div>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

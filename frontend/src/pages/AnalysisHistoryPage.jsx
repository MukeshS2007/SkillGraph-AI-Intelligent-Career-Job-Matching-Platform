import React, { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { matchesApi } from '../api/matches';
import { getErrorMessage } from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import Alert from '../components/common/Alert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import EmptyState from '../components/common/EmptyState';
import { History, Search, ArrowRight, Target, Calendar, Building } from 'lucide-react';

const PAGE_SIZE = 20;

export default function AnalysisHistoryPage() {
  const navigate = useNavigate();
  const [matches, setMatches] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [page, setPage] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    let isMounted = true;
    async function loadMatches() {
      setIsLoading(true);
      try {
        const list = await matchesApi.listMatches(page * PAGE_SIZE, PAGE_SIZE);
        if (!isMounted) return;
        const items = list || [];
        setMatches(items);
        setHasMore(items.length === PAGE_SIZE);
      } catch (err) {
        if (isMounted) setErrorMessage(getErrorMessage(err));
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }
    loadMatches();
    return () => {
      isMounted = false;
    };
  }, [page]);

  const filteredMatches = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    if (!query) return matches;
    return matches.filter((m) => {
      const titleMatch = m.job_title?.toLowerCase().includes(query);
      const companyMatch = m.company?.toLowerCase().includes(query);
      return titleMatch || companyMatch;
    });
  }, [matches, searchQuery]);

  if (isLoading) {
    return <LoadingSpinner fullPage message="Loading historical compatibility evaluations..." />;
  }

  if (matches.length === 0 && page === 0) {
    return (
      <EmptyState
        icon={History}
        title="No analysis history"
        description="Run your first job matching assessment to start recording historical career intelligence data."
        actionText="Evaluate Job Match"
        onAction={() => navigate('/matching')}
      />
    );
  }

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Compatibility Analysis History
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Archived multi-tier evaluation logs, skill gaps, and match index trajectories.
          </p>
        </div>
        <Link to="/matching">
          <Button variant="primary" size="md">
            <Target className="w-4 h-4 mr-1.5" />
            New Evaluation
          </Button>
        </Link>
      </div>

      {errorMessage && (
        <Alert type="error" onClose={() => setErrorMessage('')}>
          {errorMessage}
        </Alert>
      )}

      {/* Filter / Search input */}
      <div className="relative max-w-md">
        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
          <Search className="w-4 h-4" />
        </div>
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Filter by job title or company name..."
          className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 bg-white"
        />
      </div>

      {/* History Table Card */}
      <Card bodyClassName="p-0">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-6 py-3.5">Target Position</th>
                <th className="px-6 py-3.5">Match Index</th>
                <th className="px-6 py-3.5">Alignment Tier</th>
                <th className="px-6 py-3.5">Matched / Missing</th>
                <th className="px-6 py-3.5">Date Analyzed</th>
                <th className="px-6 py-3.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredMatches.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-6 py-8 text-center text-sm text-slate-400 italic">
                    No matching records found for "{searchQuery}".
                  </td>
                </tr>
              ) : (
                filteredMatches.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/60 transition-colors">
                    <td className="px-6 py-4">
                      <div className="font-semibold text-slate-900">{item.job_title}</div>
                      <div className="text-xs text-slate-500 mt-0.5 flex items-center gap-1.5">
                        <Building className="w-3 h-3 text-slate-400" />
                        {item.company || 'Enterprise Position'}
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <span className="font-extrabold text-base text-slate-900">
                        {Math.round(item.overall_score)}%
                      </span>
                    </td>
                    <td className="px-6 py-4">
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
                    </td>
                    <td className="px-6 py-4 text-xs text-slate-600">
                      <span className="text-emerald-700 font-semibold">
                        {item.matched_skills_count ?? (item.matched_skills || []).length} matched
                      </span>{' '}
                      •{' '}
                      <span className="text-rose-700 font-semibold">
                        {item.missing_skills_count ?? (item.missing_skills || []).length} gaps
                      </span>
                    </td>
                    <td className="px-6 py-4 text-xs text-slate-500">
                      {new Date(item.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4 text-right">
                      <Link to={`/matching/results/${item.id}`}>
                        <Button variant="ghost" size="sm">
                          View Report <ArrowRight className="w-3.5 h-3.5 ml-1" />
                        </Button>
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {(page > 0 || hasMore) && (
          <div className="flex items-center justify-between px-6 py-3 border-t border-slate-200 bg-slate-50/50 text-xs">
            <span className="text-slate-500">
              Page {page + 1} • Showing {matches.length} record{matches.length === 1 ? '' : 's'}
            </span>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={page === 0}
                onClick={() => setPage((p) => Math.max(0, p - 1))}
              >
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={!hasMore}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}

import React from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  Sparkles,
  Target,
  Compass,
  FileCheck,
  BrainCircuit,
  ArrowRight,
  ShieldCheck,
  Cpu,
  BarChart3,
} from 'lucide-react';
import Button from '../components/common/Button';

export default function LandingPage() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="min-h-screen bg-slate-900 text-white selection:bg-brand-500 selection:text-white">
      {/* Top Navbar */}
      <header className="max-w-7xl mx-auto px-6 h-20 flex items-center justify-between border-b border-slate-800">
        <div className="flex items-center gap-2.5 font-bold text-xl">
          <div className="w-9 h-9 rounded-xl bg-brand-600 flex items-center justify-center text-white shadow-lg shadow-brand-500/20">
            <svg className="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <circle cx="18" cy="5" r="3" />
              <circle cx="6" cy="12" r="3" />
              <circle cx="18" cy="19" r="3" />
              <line x1="8.59" y1="13.51" x2="15.42" y2="17.49" />
              <line x1="15.41" y1="6.51" x2="8.59" y2="10.49" />
            </svg>
          </div>
          <span>SkillGraph<span className="text-brand-400"> AI</span></span>
        </div>

        <div className="flex items-center gap-3">
          {isAuthenticated ? (
            <Link to="/dashboard">
              <Button variant="primary" size="md">
                Go to Dashboard <ArrowRight className="w-4 h-4 ml-1" />
              </Button>
            </Link>
          ) : (
            <>
              <Link to="/login">
                <Button variant="ghost" size="md" className="text-slate-300 hover:text-white hover:bg-slate-800">
                  Sign In
                </Button>
              </Link>
              <Link to="/register">
                <Button variant="primary" size="md">
                  Get Started Free
                </Button>
              </Link>
            </>
          )}
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative pt-20 pb-24 px-6 text-center max-w-5xl mx-auto overflow-hidden">
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-brand-500/10 border border-brand-500/20 text-brand-300 text-xs font-semibold mb-8">
          <Sparkles className="w-3.5 h-3.5 text-brand-400" />
          <span>Next-Generation Career Intelligence & Matching Engine</span>
        </div>

        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white leading-tight sm:leading-none mb-6">
          Bridge Technical Skill Gaps with <span className="text-transparent bg-clip-text bg-gradient-to-r from-brand-400 to-indigo-300">Deterministic AI</span>
        </h1>

        <p className="text-lg sm:text-xl text-slate-400 max-w-3xl mx-auto mb-10 leading-relaxed font-normal">
          Upload resumes, extract technical skills using curated NLP taxonomies, calculate multi-tier hybrid match scores against job postings, and generate actionable DAG-scheduled learning roadmaps.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
          <Link to={isAuthenticated ? '/dashboard' : '/register'}>
            <Button size="lg" className="w-full sm:w-auto px-8 py-3.5 text-base font-semibold shadow-xl shadow-brand-600/30">
              {isAuthenticated ? 'Open Dashboard' : 'Start Free Analysis'} <ArrowRight className="w-5 h-5 ml-1.5" />
            </Button>
          </Link>
          <a href="#features">
            <Button variant="outline" size="lg" className="w-full sm:w-auto bg-slate-800 border-slate-700 text-slate-300 hover:text-white hover:bg-slate-700">
              Explore Engine Capabilities
            </Button>
          </a>
        </div>
      </section>

      {/* Feature Grid */}
      <section id="features" className="py-20 px-6 max-w-7xl mx-auto border-t border-slate-800/80">
        <div className="text-center mb-16">
          <h2 className="text-2xl sm:text-3xl font-bold text-white mb-3">Enterprise-Grade Career Intelligence</h2>
          <p className="text-slate-400 text-sm max-w-xl mx-auto">
            Grounded in mathematical rigor—no arbitrary match percentages or hallucinated course recommendations.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div className="p-8 rounded-2xl bg-slate-800/60 border border-slate-700/60 hover:border-brand-500/50 transition-colors">
            <div className="w-12 h-12 rounded-xl bg-brand-500/10 border border-brand-500/20 text-brand-400 flex items-center justify-center mb-6">
              <FileCheck className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-bold text-white mb-2">PyMuPDF Text & Skill Extraction</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Validates PDF headers, rejects scanned or textless documents, and normalizes skills across 6 core technical categories via spaCy PhraseMatcher.
            </p>
          </div>

          <div className="p-8 rounded-2xl bg-slate-800/60 border border-slate-700/60 hover:border-brand-500/50 transition-colors">
            <div className="w-12 h-12 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 flex items-center justify-center mb-6">
              <BrainCircuit className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-bold text-white mb-2">Multi-Tier Hybrid Scoring</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Combines category-weighted skill coverage (50%), dense semantic embeddings (35%), and TF-IDF lexical cosine similarity (15%) with complete explainability.
            </p>
          </div>

          <div className="p-8 rounded-2xl bg-slate-800/60 border border-slate-700/60 hover:border-brand-500/50 transition-colors">
            <div className="w-12 h-12 rounded-xl bg-purple-500/10 border border-purple-500/20 text-purple-400 flex items-center justify-center mb-6">
              <Compass className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-bold text-white mb-2">DAG Dependency Roadmaps</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Topologically schedules learning milestones based on prerequisite graphs (e.g. Docker before Kubernetes), with official documentation links and capstone projects.
            </p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-800 py-10 text-center text-xs text-slate-500">
        <p>© 2026 SkillGraph AI. Engineered with FastAPI, React, PostgreSQL, spaCy, and Tailwind CSS.</p>
      </footer>
    </div>
  );
}

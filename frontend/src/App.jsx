import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import AppLayout from './components/layout/AppLayout';
import LoadingSpinner from './components/common/LoadingSpinner';

// Route-level code-split page chunks
const LandingPage = lazy(() => import('./pages/LandingPage'));
const LoginPage = lazy(() => import('./pages/LoginPage'));
const RegisterPage = lazy(() => import('./pages/RegisterPage'));
const DashboardPage = lazy(() => import('./pages/DashboardPage'));
const ResumeUploadPage = lazy(() => import('./pages/ResumeUploadPage'));
const ResumeDetailPage = lazy(() => import('./pages/ResumeDetailPage'));
const JobMatchingPage = lazy(() => import('./pages/JobMatchingPage'));
const MatchResultPage = lazy(() => import('./pages/MatchResultPage'));
const SkillGapPage = lazy(() => import('./pages/SkillGapPage'));
const LearningRoadmapPage = lazy(() => import('./pages/LearningRoadmapPage'));
const AnalysisHistoryPage = lazy(() => import('./pages/AnalysisHistoryPage'));
const ProfilePage = lazy(() => import('./pages/ProfilePage'));

// Route Guard for authenticated user views
function ProtectedRoute({ children }) {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return <LoadingSpinner fullPage message="Authenticating session..." />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return children;
}

// Route Guard for guest-only views (login/register)
function GuestRoute({ children }) {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return <LoadingSpinner fullPage message="Loading..." />;
  }

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Suspense fallback={<LoadingSpinner fullPage message="Loading view..." />}>
          <Routes>
          {/* Public Landing */}
          <Route path="/" element={<LandingPage />} />

          {/* Guest Auth Routes */}
          <Route
            path="/login"
            element={
              <GuestRoute>
                <LoginPage />
              </GuestRoute>
            }
          />
          <Route
            path="/register"
            element={
              <GuestRoute>
                <RegisterPage />
              </GuestRoute>
            }
          />

          {/* Protected Application Routes with Sidebar & Header */}
          <Route
            element={
              <ProtectedRoute>
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/resumes/upload" element={<ResumeUploadPage />} />
            <Route path="/resumes" element={<ResumeDetailPage />} />
            <Route path="/resumes/:id" element={<ResumeDetailPage />} />
            <Route path="/matching" element={<JobMatchingPage />} />
            <Route path="/matching/results/:id" element={<MatchResultPage />} />
            <Route path="/skill-gap" element={<SkillGapPage />} />
            <Route path="/roadmaps" element={<LearningRoadmapPage />} />
            <Route path="/roadmaps/:id" element={<LearningRoadmapPage />} />
            <Route path="/history" element={<AnalysisHistoryPage />} />
            <Route path="/profile" element={<ProfilePage />} />
          </Route>

          {/* Catch-all redirect */}
          <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </BrowserRouter>
    </AuthProvider>
  );
}

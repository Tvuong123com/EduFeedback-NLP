import React, { useState, useEffect, Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Navbar from './components/Navbar';
import SpotlightModal from './components/SpotlightModal';
import PreferencesModal from './components/PreferencesModal';
import { storage } from './services/storage';
import './App.css';

const HomePage = lazy(() => import('./pages/HomePage'));
const VoicePage = lazy(() => import('./pages/VoicePage'));
const AnalyticsPage = lazy(() => import('./pages/AnalyticsPage'));
const LecturersPage = lazy(() => import('./pages/LecturersPage'));
const ToolsPage = lazy(() => import('./pages/ToolsPage'));
const SavedPage = lazy(() => import('./pages/SavedPage'));
const AdminPage = lazy(() => import('./pages/AdminPage'));

export default function App() {
  const [preferences, setPreferences] = useState(() => storage.getPreferences());
  const [isMockMode, setIsMockMode] = useState(() => storage.getMockMode());
  const [adminToken, setAdminToken] = useState(() => storage.getAdminToken());
  const [isSpotlightOpen, setIsSpotlightOpen] = useState(false);
  const [isPrefsOpen, setIsPrefsOpen] = useState(false);

  useEffect(() => {
    const root = document.documentElement;
    const applyTheme = () => {
      let resolved = preferences.themeMode || 'light';
      if (resolved === 'system') {
        resolved = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
      }
      root.setAttribute('data-theme', resolved);
      root.setAttribute('data-glass', preferences.reducedGlass ? 'solid' : 'liquid');
      root.setAttribute('data-font-size', preferences.fontSize || 'md');
    };

    applyTheme();
    storage.savePreferences(preferences);

    if (preferences.themeMode === 'system') {
      const mq = window.matchMedia('(prefers-color-scheme: dark)');
      mq.addEventListener('change', applyTheme);
      return () => mq.removeEventListener('change', applyTheme);
    }
    return undefined;
  }, [preferences]);

  useEffect(() => {
    const onKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setIsSpotlightOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  const handleToggleMockMode = (flag) => {
    setIsMockMode(flag);
    storage.setMockMode(flag);
  };

  const handleQuickToggleTheme = () => {
    setPreferences((prev) => ({
      ...prev,
      themeMode: prev.themeMode === 'dark' ? 'light' : 'dark',
    }));
  };

  const handleAdminAuth = (token) => {
    setAdminToken(token);
    storage.setAdminToken(token);
  };

  const handleLogoutAdmin = () => {
    setAdminToken(null);
    storage.setAdminToken(null);
  };

  const sharedProps = {
    isMockMode,
    onToggleMockMode: handleToggleMockMode,
    adminToken,
    onAdminAuth: handleAdminAuth,
  };

  return (
    <BrowserRouter>
      <div className="app-shell">
        <Navbar
          isMockMode={isMockMode}
          onToggleMockMode={handleToggleMockMode}
          adminToken={adminToken}
          onLogoutAdmin={handleLogoutAdmin}
          preferences={preferences}
          onQuickToggleTheme={handleQuickToggleTheme}
          onOpenSpotlight={() => setIsSpotlightOpen(true)}
          onOpenPreferences={() => setIsPrefsOpen(true)}
        />

        <main className="app-content-body">
          <Suspense
            fallback={
              <div className="page-scroll-area">
                <div className="page-container">
                  <div className="bento-card" style={{ alignItems: 'center', padding: 48 }}>
                    <span className="text-muted">Đang tải không gian làm việc EduFeedback AI...</span>
                  </div>
                </div>
              </div>
            }
          >
            <Routes>
              <Route path="/" element={<HomePage {...sharedProps} onOpenSpotlight={() => setIsSpotlightOpen(true)} />} />
              <Route path="/voice" element={<VoicePage {...sharedProps} />} />
              <Route path="/analytics" element={<AnalyticsPage {...sharedProps} />} />
              <Route path="/lecturers" element={<LecturersPage {...sharedProps} />} />
              <Route path="/tools" element={<ToolsPage {...sharedProps} />} />
              <Route path="/saved" element={<SavedPage {...sharedProps} />} />
              <Route path="/admin" element={<AdminPage {...sharedProps} />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </main>

        <SpotlightModal
          isOpen={isSpotlightOpen}
          onClose={() => setIsSpotlightOpen(false)}
          isMockMode={isMockMode}
          onToggleMockMode={handleToggleMockMode}
          onQuickToggleTheme={handleQuickToggleTheme}
        />

        <PreferencesModal
          isOpen={isPrefsOpen}
          onClose={() => setIsPrefsOpen(false)}
          preferences={preferences}
          onChangePreferences={setPreferences}
        />
      </div>
    </BrowserRouter>
  );
}

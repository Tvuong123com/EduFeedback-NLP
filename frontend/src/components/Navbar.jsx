import React, { useState, useEffect, useRef } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  GraduationCap,
  LayoutGrid,
  MessageSquareText,
  BarChart3,
  QrCode,
  Wrench,
  Bookmark,
  ShieldCheck,
  Search,
  SlidersHorizontal,
  Sun,
  Moon,
  LogOut,
  Database,
} from 'lucide-react';
import { api } from '../services/api';

const NAV_ITEMS = [
  { to: '/', label: 'Tổng quan', shortLabel: 'Trang chủ', icon: LayoutGrid, end: true },
  { to: '/voice', label: 'Tiếng nói SV', shortLabel: 'Phản hồi', icon: MessageSquareText },
  { to: '/analytics', label: 'Phân tích', shortLabel: 'Thống kê', icon: BarChart3 },
  { to: '/lecturers', label: 'Giảng viên & QR', shortLabel: 'GV & QR', icon: QrCode },
  { to: '/tools', label: 'Công cụ ĐBCL', shortLabel: 'Công cụ', icon: Wrench },
  { to: '/saved', label: 'Đã lưu', shortLabel: 'Đã lưu', icon: Bookmark },
  { to: '/admin', label: 'Quản trị', shortLabel: 'Quản trị', icon: ShieldCheck, isAdmin: true },
];

export default function Navbar({
  isMockMode,
  onToggleMockMode,
  adminToken,
  onLogoutAdmin,
  preferences,
  onQuickToggleTheme,
  onOpenSpotlight,
  onOpenPreferences,
}) {
  const location = useLocation();
  const tabsRef = useRef(null);
  const [sliderStyle, setSliderStyle] = useState({ width: 0, transform: 'translateX(0px)', opacity: 0 });
  const [backendStatus, setBackendStatus] = useState('checking');
  const [readyInfo, setReadyInfo] = useState(null);

  useEffect(() => {
    let mounted = true;
    const pollHealth = async () => {
      const [h, r] = await Promise.all([api.checkHealth(), api.checkReady()]);
      if (!mounted) return;
      if (h.status === 'ok' && r.ok) {
        setBackendStatus('online');
      } else if (h.status === 'ok') {
        setBackendStatus('partial');
      } else {
        setBackendStatus('offline');
      }
      setReadyInfo(r);
    };
    pollHealth();
    const timer = setInterval(pollHealth, 30000);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, []);

  useEffect(() => {
    const updateSlider = () => {
      if (!tabsRef.current) return;
      const activeEl = tabsRef.current.querySelector('.tab-btn.active');
      if (activeEl) {
        setSliderStyle({
          width: activeEl.offsetWidth,
          transform: `translateX(${activeEl.offsetLeft}px)`,
          opacity: 1,
        });
      }
    };
    const raf = requestAnimationFrame(updateSlider);
    window.addEventListener('resize', updateSlider);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener('resize', updateSlider);
    };
  }, [location.pathname, preferences?.fontSize]);

  const isDark =
    preferences?.themeMode === 'dark' ||
    (preferences?.themeMode === 'system' &&
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-color-scheme: dark)').matches);

  const statusDotClass =
    backendStatus === 'online'
      ? 'online'
      : backendStatus === 'partial'
      ? 'partial'
      : 'offline';

  const statusTooltip =
    backendStatus === 'online'
      ? `FastAPI NLP Engine sẵn sàng (${readyInfo?.index_version || 'v4.0'})`
      : backendStatus === 'partial'
      ? 'FastAPI đang khởi động mô hình NLP'
      : 'FastAPI ngoại tuyến — tự động dùng dữ liệu dự phòng an toàn';

  return (
    <>
      <header className="navbar">
        <div className="navbar-container">
          <div className="navbar-left">
            <NavLink to="/" className="navbar-brand" aria-label="EduFeedback AI Trang chủ">
              <div className="brand-logo">
                <GraduationCap size={20} strokeWidth={2.2} />
              </div>
              <div className="brand-info">
                <div className="brand-title">
                  <span>
                    EduFeedback <strong>AI</strong>
                  </span>
                  <span className="brand-portal-tag">v4.0</span>
                </div>
                <span className="brand-subtitle">Đảm bảo Chất lượng Đào tạo & Tiếng nói Sinh viên</span>
              </div>
            </NavLink>
          </div>

          <nav className="navbar-center-nav" aria-label="Điều hướng chính">
            <div className="navbar-tabs" ref={tabsRef}>
              <div className="nav-pill-slider" style={sliderStyle} aria-hidden="true" />
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    className={({ isActive }) => `tab-btn${isActive ? ' active' : ''}`}
                  >
                    <Icon size={15} strokeWidth={2} />
                    <span>{item.label}</span>
                    {item.isAdmin && adminToken ? <span className="tab-auth-dot" title="Đã đăng nhập Quản trị" /> : null}
                  </NavLink>
                );
              })}
            </div>
          </nav>

          <div className="navbar-actions">
            <button
              type="button"
              className="spotlight-trigger-btn"
              onClick={onOpenSpotlight}
              title="Tìm kiếm nhanh màn hình, chiến dịch QR và tác vụ (Ctrl+K / ⌘K)"
            >
              <Search size={14} />
              <span className="spotlight-label">Tìm nhanh</span>
              <kbd className="kbd-shortcut">⌘K</kbd>
            </button>

            <div className="segmented-switch" role="group" aria-label="Chế độ nguồn dữ liệu">
              <div className={`segmented-slider${!isMockMode ? ' right' : ''}`} aria-hidden="true" />
              <button
                type="button"
                className={`segmented-tab${isMockMode ? ' active' : ''}`}
                onClick={() => onToggleMockMode(true)}
                title="Chế độ dữ liệu mẫu mô phỏng tức thì"
              >
                <span>Mẫu</span>
              </button>
              <button
                type="button"
                className={`segmented-tab${!isMockMode ? ' active' : ''}`}
                onClick={() => onToggleMockMode(false)}
                title={statusTooltip}
              >
                <span className={`status-dot-mini ${statusDotClass}`} />
                <Database size={12} />
                <span>Backend</span>
              </button>
            </div>

            <button
              type="button"
              className="action-icon-btn"
              onClick={onQuickToggleTheme}
              title={isDark ? 'Chuyển sang giao diện Sáng (Apple Light)' : 'Chuyển sang giao diện Tối (Apple Dark)'}
              aria-label="Đổi chế độ Sáng/Tối"
            >
              {isDark ? <Sun size={16} /> : <Moon size={16} />}
            </button>

            <button
              type="button"
              className="action-icon-btn"
              onClick={onOpenPreferences}
              title="Tùy chỉnh Giao diện, Chất liệu Liquid Glass & Cỡ chữ"
              aria-label="Tùy chỉnh hiển thị"
            >
              <SlidersHorizontal size={16} />
            </button>

            {adminToken ? (
              <button
                type="button"
                className="action-icon-btn"
                onClick={onLogoutAdmin}
                title="Đăng xuất phiên Quản trị ĐBCL"
                aria-label="Đăng xuất quản trị"
              >
                <LogOut size={16} />
              </button>
            ) : null}
          </div>
        </div>
      </header>

      <nav className="mobile-bottom-dock" aria-label="Thanh điều hướng di động">
        {NAV_ITEMS.slice(0, 6).map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => `mobile-dock-item${isActive ? ' active' : ''}`}
            >
              <Icon size={17} strokeWidth={2} />
              <span>{item.shortLabel}</span>
            </NavLink>
          );
        })}
      </nav>
    </>
  );
}

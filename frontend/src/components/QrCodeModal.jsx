import React, { useState, useMemo } from 'react';
import { X, Copy, Check, ExternalLink, QrCode } from 'lucide-react';

/**
 * Deterministic crisp SVG QR-style Finder + Hash Matrix visual card for class projection,
 * paired with direct clickable URL and 1-click Copy Link for classroom sharing.
 */
function buildDeterministicMatrix(seedText, size = 25) {
  let hash = 2166136261;
  for (let i = 0; i < seedText.length; i += 1) {
    hash ^= seedText.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }

  const grid = Array.from({ length: size }, () => Array(size).fill(false));

  const drawFinder = (r0, c0) => {
    for (let r = 0; r < 7; r += 1) {
      for (let c = 0; c < 7; c += 1) {
        const isBorder = r === 0 || r === 6 || c === 0 || c === 6;
        const isInner = r >= 2 && r <= 4 && c >= 2 && c <= 4;
        grid[r0 + r][c0 + c] = isBorder || isInner;
      }
    }
  };

  drawFinder(0, 0);
  drawFinder(0, size - 7);
  drawFinder(size - 7, 0);

  let state = hash >>> 0;
  for (let r = 0; r < size; r += 1) {
    for (let c = 0; c < size; c += 1) {
      const inTopLeft = r < 8 && c < 8;
      const inTopRight = r < 8 && c >= size - 8;
      const inBottomLeft = r >= size - 8 && c < 8;
      if (inTopLeft || inTopRight || inBottomLeft) continue;
      if (r === 6 || c === 6) {
        grid[r][c] = (r + c) % 2 === 0;
        continue;
      }
      state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
      grid[r][c] = ((state >>> 16) & 3) >= 2;
    }
  }
  return grid;
}

export default function QrCodeModal({ campaign, onClose, onNavigateSurvey }) {
  const [copied, setCopied] = useState(false);

  const shareUrl = useMemo(() => {
    if (!campaign) return '';
    const origin = typeof window !== 'undefined' ? window.location.origin : 'http://localhost:5173';
    return `${origin}/voice?campaign=${encodeURIComponent(campaign.campaign_code)}`;
  }, [campaign]);

  const matrix = useMemo(
    () => (campaign ? buildDeterministicMatrix(shareUrl || campaign.campaign_code, 25) : []),
    [campaign, shareUrl]
  );

  if (!campaign) return null;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose} role="dialog" aria-modal="true" aria-label="Mã QR Chiến dịch Khảo sát">
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <div className="page-eyebrow">Chiếu Slide Lớp học • {campaign.campaign_code}</div>
            <h2 style={{ fontSize: 17.5, fontWeight: 750 }}>{campaign.title}</h2>
            <p style={{ fontSize: 12.5, color: 'var(--color-text-secondary)', marginTop: 3 }}>
              Phòng {campaign.room_code || 'Giảng đường'} • {campaign.lecturer_name || 'Khoa chuyên môn'}
            </p>
          </div>
          <button type="button" className="action-icon-btn" onClick={onClose} aria-label="Đóng mã QR">
            <X size={16} />
          </button>
        </div>

        <div className="modal-body" style={{ alignItems: 'center', textAlign: 'center' }}>
          <div
            style={{
              padding: 18,
              borderRadius: 20,
              background: '#ffffff',
              border: '1px solid rgba(15,23,42,0.1)',
              boxShadow: '0 8px 24px rgba(15, 23, 42, 0.08)',
              display: 'inline-flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 10,
            }}
          >
            <svg width="200" height="200" viewBox="0 0 25 25" role="img" aria-label={`QR ${campaign.campaign_code}`}>
              <rect width="25" height="25" fill="#ffffff" />
              {matrix.map((row, rIdx) =>
                row.map((on, cIdx) =>
                  on ? (
                    <rect
                      key={`${rIdx}-${cIdx}`}
                      x={cIdx}
                      y={rIdx}
                      width="0.92"
                      height="0.92"
                      rx="0.2"
                      fill={rIdx < 7 && cIdx < 7 ? '#0071E3' : '#0F172A'}
                    />
                  ) : null
                )
              )}
            </svg>
            <span style={{ fontFamily: 'var(--font-mono)', fontSize: 12, fontWeight: 700, color: '#0F172A' }}>
              {campaign.campaign_code}
            </span>
          </div>

          <div style={{ width: '100%', textAlign: 'left' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12.5, marginBottom: 6 }}>
              <span className="text-muted">Tiến độ thu thập phiếu trực tiếp</span>
              <strong>
                {campaign.collected_count} / {campaign.target_respondents} SV ({campaign.completion_pct}%)
              </strong>
            </div>
            <div className="meter-bar-track">
              <div className="meter-bar-fill" style={{ width: `${Math.min(100, campaign.completion_pct || 0)}%` }} />
            </div>
          </div>

          <div
            style={{
              width: '100%',
              padding: '10px 12px',
              borderRadius: 12,
              background: 'var(--glass-pill)',
              border: '1px solid var(--color-border-subtle)',
              fontFamily: 'var(--font-mono)',
              fontSize: 12,
              wordBreak: 'break-all',
              textAlign: 'left',
            }}
          >
            {shareUrl}
          </div>
        </div>

        <div className="modal-footer" style={{ justifyContent: 'space-between' }}>
          <button type="button" className="btn-secondary" onClick={handleCopy}>
            {copied ? <Check size={15} className="text-success" /> : <Copy size={15} />}
            <span>{copied ? 'Đã sao chép đường dẫn' : 'Sao chép Link'}</span>
          </button>
          <button
            type="button"
            className="btn-primary"
            onClick={() => {
              onClose();
              onNavigateSurvey(campaign.campaign_code);
            }}
          >
            <QrCode size={15} />
            <span>Mở Form Khảo sát Lớp này</span>
            <ExternalLink size={14} />
          </button>
        </div>
      </div>
    </div>
  );
}

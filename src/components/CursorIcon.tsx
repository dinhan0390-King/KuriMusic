import React from 'react';
import type { CursorMode } from '../types/song';

export const KuriMusicLogo: React.FC<{ size?: number }> = ({ size = 34 }) => (
  <svg width={size} height={size} viewBox="0 0 48 48" fill="none" aria-hidden="true">
    <rect width="48" height="48" rx="14" fill="#38bdf8" />
    {/* Chimney */}
    <rect x="19" y="29" width="10" height="12" rx="2" fill="#2c2822" />
    <rect x="17" y="26" width="14" height="5" rx="2" fill="#ff7b54" />
    {/* Steam puff cloud */}
    <path
      d="M15.5 23.5c-2.5 0-4.5-1.8-4.5-4.1 0-2 1.5-3.7 3.5-4 .5-3.1 3.3-5.4 6.6-5.4 2.4 0 4.6 1.2 5.8 3.1.5-.2 1.1-.3 1.7-.3 2.5 0 4.6 1.8 4.9 4.2 1.9.6 3.2 2.2 3.2 4.1 0 2.4-2 4.4-4.6 4.4H15.5Z"
      fill="#ffffff"
    />
    {/* Tiny music note inside cloud */}
    <circle cx="21.5" cy="19.5" r="2" fill="#0284c7" />
    <path d="M23.5 19.5v-5.5l4-1v5" stroke="#0284c7" strokeWidth="2" strokeLinecap="round" />
    <circle cx="25.5" cy="18.2" r="1.8" fill="#0284c7" />
  </svg>
);

export const CursorGlyph: React.FC<{ mode: CursorMode }> = ({ mode }) => {
  if (mode === 'steam') {
    return (
      <svg width="46" height="34" viewBox="0 0 64 46" fill="none" aria-hidden="true">
        <defs>
          <radialGradient id="steamGrad" cx="45%" cy="32%" r="65%">
            <stop offset="0%" stopColor="#ffffff" />
            <stop offset="72%" stopColor="#f0f7ff" />
            <stop offset="100%" stopColor="#cbd5e1" />
          </radialGradient>
          <filter id="steamShadow" x="-15%" y="-15%" width="130%" height="140%">
            <feDropShadow dx="0" dy="3" stdDeviation="2.5" floodColor="#0f172a" floodOpacity="0.38" />
          </filter>
        </defs>
        <g filter="url(#steamShadow)">
          <path
            d="M18 39c-6.6 0-12-4.8-12-10.7 0-4.9 3.6-9 8.6-10.3 1.4-6.9 7.8-12 15.6-12 6 0 11.3 3 14.1 7.6 1.2-.3 2.5-.5 3.9-.5 6.3 0 11.5 4.4 12.1 10.1 2.7 1.7 4.4 4.5 4.4 7.7 0 4.5-3.8 8.1-8.5 8.1H18Z"
            fill="url(#steamGrad)"
            stroke="#e2e8f0"
            strokeWidth="1.4"
          />
          {/* Glossy cartoon highlights */}
          <ellipse cx="26" cy="18" rx="6.5" ry="3.6" fill="#ffffff" opacity="0.92" transform="rotate(-14 26 18)" />
          <circle cx="43" cy="21" r="3" fill="#ffffff" opacity="0.85" />
          <circle cx="17" cy="27" r="2.2" fill="#ffffff" opacity="0.8" />
        </g>
      </svg>
    );
  }

  if (mode === 'stone') {
    return (
      <svg width="34" height="34" viewBox="0 0 44 44" fill="none" aria-hidden="true">
        <defs>
          <radialGradient id="stoneGrad" cx="35%" cy="30%" r="70%">
            <stop offset="0%" stopColor="#ffffff" />
            <stop offset="58%" stopColor="#f1f5f9" />
            <stop offset="100%" stopColor="#94a3b8" />
          </radialGradient>
          <filter id="stoneShadow" x="-15%" y="-15%" width="130%" height="140%">
            <feDropShadow dx="0" dy="3" stdDeviation="2.5" floodColor="#0f172a" floodOpacity="0.4" />
          </filter>
        </defs>
        <g filter="url(#stoneShadow)">
          <path
            d="M22 4C31.5 4 40 11.6 40 21.8C40 32.1 32.4 40 21.5 40C11.3 40 4 32.4 4 22.6C4 12.2 12.1 4 22 4Z"
            fill="url(#stoneGrad)"
            stroke="#cbd5e1"
            strokeWidth="1.5"
          />
          {/* Subtle rolling pebble speckles so rotation is clearly visible */}
          <circle cx="15" cy="15" r="2.4" fill="#cbd5e1" opacity="0.7" />
          <circle cx="29" cy="27" r="2.8" fill="#94a3b8" opacity="0.55" />
          <circle cx="25" cy="14" r="1.5" fill="#94a3b8" opacity="0.5" />
          <ellipse cx="18" cy="12" rx="5.5" ry="2.8" fill="#ffffff" opacity="0.92" transform="rotate(-22 18 12)" />
        </g>
      </svg>
    );
  }

  return (
    <svg width="36" height="36" viewBox="0 0 48 48" fill="none" aria-hidden="true">
      <defs>
        <linearGradient id="starGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#fff7a8" />
          <stop offset="50%" stopColor="#ffd43b" />
          <stop offset="100%" stopColor="#f59e0b" />
        </linearGradient>
        <filter id="starShadow" x="-15%" y="-15%" width="130%" height="140%">
          <feDropShadow dx="0" dy="3" stdDeviation="2.5" floodColor="#7c4a03" floodOpacity="0.48" />
        </filter>
      </defs>
      <g filter="url(#starShadow)">
        <path
          d="M24 4.5l5.4 11 12.1 1.7-8.7 8.5 2 12L24 32l-10.8 5.7 2-12-8.7-8.5 12.1-1.7L24 4.5Z"
          fill="url(#starGrad)"
          stroke="#fffbeb"
          strokeWidth="2"
          strokeLinejoin="round"
        />
        <circle cx="21" cy="17" r="2.2" fill="#ffffff" opacity="0.8" />
      </g>
    </svg>
  );
};

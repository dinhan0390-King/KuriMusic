import React, { useState } from 'react';
import { Capacitor } from '@capacitor/core';
import { Maximize2, Smartphone } from 'lucide-react';

interface PhoneFrameProps {
  warmFilter: boolean;
  children: React.ReactNode;
}

export const PhoneFrame: React.FC<PhoneFrameProps> = ({ warmFilter, children }) => {
  const isNative = Capacitor.isNativePlatform();
  const [isWide, setIsWide] = useState(false);

  if (isNative) {
    return (
      <div className="app-viewport is-native">
        {children}
        <div className={`warm-filter ${warmFilter ? 'active' : ''}`} aria-hidden="true" />
      </div>
    );
  }

  return (
    <div className={`frame-outer ${isWide ? 'is-wide' : ''}`}>
      <button
        type="button"
        className="frame-mode-switch"
        onClick={() => setIsWide((v) => !v)}
        title={isWide ? 'Chuyển sang khung điện thoại' : 'Mở rộng toàn màn hình'}
      >
        {isWide ? <Smartphone size={15} /> : <Maximize2 size={15} />}
        <span>{isWide ? 'Khung điện thoại' : 'Toàn màn hình'}</span>
      </button>

      <div className="phone-device">
        <div className="phone-notch" aria-hidden="true" />
        <div className="app-viewport">
          {children}
          <div className={`warm-filter ${warmFilter ? 'active' : ''}`} aria-hidden="true" />
        </div>
      </div>
    </div>
  );
};

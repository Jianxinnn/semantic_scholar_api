import React from 'react';
import { BookText } from 'lucide-react';

export const Logo: React.FC<{ size?: 'sm' | 'lg' }> = ({ size = 'lg' }) => {
  const isLarge = size === 'lg';
  
  return (
    <div className={`flex items-center gap-2.5 select-none text-notion-text ${isLarge ? 'mb-4' : ''}`}>
      {/* Icon: More rounded, Apple-app-icon style */}
      <div className={`flex items-center justify-center bg-black text-white rounded-[22%] shadow-sm ${isLarge ? 'w-9 h-9' : 'w-7 h-7'}`}>
        <span className={`font-sans font-bold ${isLarge ? 'text-lg' : 'text-sm'}`}>S</span>
      </div>
      {/* Text: Apple-style SF Pro vibe (Inter, tight tracking) */}
      <span className={`font-sans font-semibold tracking-tight text-[#1D1D1F] ${isLarge ? 'text-3xl' : 'text-xl'}`}>
        ScholarMind
      </span>
    </div>
  );
};

export const LogoText: React.FC<{ lang: string }> = ({ lang }) => (
  <div className="flex flex-col items-center mt-3 mb-8 animate-fade-in delay-100">
    <p className="text-[#86868B] font-sans text-[15px] font-medium tracking-normal">
      {lang === 'en' ? 'Research deeper. Powered by Intelligence.' : '深度研究，智能驱动。'}
    </p>
  </div>
);
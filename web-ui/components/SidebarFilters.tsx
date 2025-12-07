import React from 'react';
import { Language } from '../types';
import { Calendar, AlignLeft, BookOpen } from 'lucide-react';
import { SearchFilters } from '../services/apiService';

interface SidebarFiltersProps {
  lang: Language;
  filters: SearchFilters;
  onFiltersChange: (filters: SearchFilters) => void;
}

const SidebarFilters: React.FC<SidebarFiltersProps> = ({ lang, filters, onFiltersChange }) => {
  const FilterItem = ({ text, active = false, onClick }: { text: string, active?: boolean, onClick: () => void }) => (
    <div 
      onClick={onClick}
      className={`px-2 py-1.5 rounded-sm text-sm cursor-pointer transition-colors flex items-center gap-2 ${
        active 
          ? 'bg-notion-hover text-notion-text font-medium' 
          : 'text-notion-lightText hover:bg-notion-hover hover:text-notion-text'
      }`}
    >
      {text}
    </div>
  );

  const Section = ({ title, icon: Icon, children }: { title: string, icon: React.ElementType, children: React.ReactNode }) => (
    <div className="mb-6">
      <div className="flex items-center gap-2 px-2 mb-1 text-xs font-semibold text-notion-gray uppercase tracking-wider">
        {Icon && <Icon size={12} />}
        {title}
      </div>
      <div className="space-y-0.5">
        {children}
      </div>
    </div>
  );

  const currentYear = new Date().getFullYear();

  const yearOptions = [
    { label: lang === 'en' ? 'Any time' : '不限时间', value: undefined },
    { label: lang === 'en' ? `Since ${currentYear}` : `${currentYear}以来`, value: `${currentYear}-` },
    { label: lang === 'en' ? `Since ${currentYear - 1}` : `${currentYear - 1}以来`, value: `${currentYear - 1}-` },
    { label: lang === 'en' ? `Since ${currentYear - 2}` : `${currentYear - 2}以来`, value: `${currentYear - 2}-` },
    { label: lang === 'en' ? 'Last 5 years' : '近5年', value: `${currentYear - 5}-` },
    { label: lang === 'en' ? 'Last 10 years' : '近10年', value: `${currentYear - 10}-` },
  ];

  const sortOptions: { label: string, value: SearchFilters['sort'] }[] = [
    { label: lang === 'en' ? 'Relevance' : '相关性', value: 'relevance' },
    { label: lang === 'en' ? 'Citation Count' : '引用数', value: 'citationCount' },
    { label: lang === 'en' ? 'Date' : '日期', value: 'publicationDate' },
  ];

  const minCitationOptions = [
    { label: lang === 'en' ? 'Any' : '不限', value: undefined },
    { label: '≥10', value: 10 },
    { label: '≥50', value: 50 },
    { label: '≥100', value: 100 },
    { label: '≥500', value: 500 },
  ];

  return (
    <div className="w-[200px] shrink-0 hidden md:block pt-2 pr-4 border-r border-transparent">
      <Section title={lang === 'en' ? 'Year' : '年份'} icon={Calendar}>
        {yearOptions.map(opt => (
          <FilterItem 
            key={opt.label}
            text={opt.label} 
            active={filters.year === opt.value}
            onClick={() => onFiltersChange({ ...filters, year: opt.value })}
          />
        ))}
      </Section>

      <Section title={lang === 'en' ? 'Sort' : '排序'} icon={AlignLeft}>
        {sortOptions.map(opt => (
          <FilterItem 
            key={opt.value || 'relevance'}
            text={opt.label} 
            active={(filters.sort || 'relevance') === opt.value}
            onClick={() => onFiltersChange({ ...filters, sort: opt.value })}
          />
        ))}
      </Section>

      <Section title={lang === 'en' ? 'Min Citations' : '最低引用'} icon={BookOpen}>
        {minCitationOptions.map(opt => (
          <FilterItem 
            key={opt.label}
            text={opt.label} 
            active={filters.minCitations === opt.value}
            onClick={() => onFiltersChange({ ...filters, minCitations: opt.value })}
          />
        ))}
      </Section>
    </div>
  );
};

export default SidebarFilters;
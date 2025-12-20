import React, { useState, useEffect, useCallback } from 'react';
import { Search, X, Sparkles } from 'lucide-react';
import { Paper, Language, ResearchState, AgentLog } from './types';
import { TEXTS } from './constants';
import { searchPapersWithTotal, deepResearchStream, simulateDeepResearchStream, checkApiHealth, SearchFilters } from './services/apiService';
import PaperCard from './components/PaperCard';
import DeepResearchView from './components/DeepResearchView';
import SidebarFilters from './components/SidebarFilters';
import RelatedPapersView from './components/RelatedPapersView';
import { Logo, LogoText } from './components/Logo';

type AppMode = 'scholar' | 'agent';
type ViewMode = 'search' | 'related';

const ITEMS_PER_PAGE = 10;

function App() {
  const [mode, setMode] = useState<AppMode>('scholar');
  const [viewMode, setViewMode] = useState<ViewMode>('search');
  const [query, setQuery] = useState('');
  const [searchedQuery, setSearchedQuery] = useState('');
  const [papers, setPapers] = useState<Paper[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [lang, setLang] = useState<Language>('zh');
  const [apiAvailable, setApiAvailable] = useState<boolean | null>(null);
  const [totalResults, setTotalResults] = useState(0);
  
  // Pagination state
  const [currentPage, setCurrentPage] = useState(1);
  
    // Filter state
  const [filters, setFilters] = useState<SearchFilters>({});
  
  // Related papers view state
  const [relatedPaperId, setRelatedPaperId] = useState<string>('');
  const [relatedType, setRelatedType] = useState<'recommendations' | 'references' | 'citations'>('recommendations');

  // Abort controller for cancelling requests
  const abortControllerRef = React.useRef<AbortController | null>(null);

  // Check API availability on mount
  useEffect(() => {
    checkApiHealth().then(setApiAvailable);
  }, []);
  
  // Agent State
  const [researchState, setResearchState] = useState<ResearchState>({
    isActive: false,
    logs: [],
    report: null,
    currentPhase: ''
  });

  const resetSearch = () => {
    setHasSearched(false);
    setQuery('');
    setPapers([]);
    setResearchState({ isActive: false, logs: [], report: null, currentPhase: '' });
    setMode('scholar');
    setViewMode('search');
    setCurrentPage(1);
    setFilters({});
    setTotalResults(0);
    
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
  };

  const executeScholarSearch = useCallback(async (q: string, page: number = 1, searchFilters: SearchFilters = {}) => {
    setIsSearching(true);
    setHasSearched(true);
    setSearchedQuery(q);
    setViewMode('search');
    
    const offset = (page - 1) * ITEMS_PER_PAGE;
    
    try {
      const result = await searchPapersWithTotal(q, offset, ITEMS_PER_PAGE, searchFilters);
      setPapers(result.papers);
      setTotalResults(result.total);
      setCurrentPage(page);
    } catch (error) {
      console.error("Search failed", error);
      setPapers([]);
      setTotalResults(0);
    } finally {
      setIsSearching(false);
    }
  }, []);

  const executeAgentSearch = async (q: string) => {
    setHasSearched(true);
    setSearchedQuery(q);
    setResearchState({
      isActive: true,
      logs: [],
      report: null,
      currentPhase: 'Initializing'
    });

    // Abort previous request if any
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    
    const controller = new AbortController();
    abortControllerRef.current = controller;

    try {
      // Use real API if available, otherwise use simulated stream
      const stream = apiAvailable 
        ? deepResearchStream(q, lang, controller.signal)
        : simulateDeepResearchStream(q, lang, controller.signal);
      
      for await (const chunk of stream) {
        if (!chunk) continue;
        if (chunk.type === 'log') {
          const logData = chunk.data as AgentLog;
          setResearchState(prev => {
            const existingIdx = prev.logs.findIndex(l => l.id === logData.id);
            let newLogs = [...prev.logs];
            if (existingIdx >= 0) newLogs[existingIdx] = logData;
            else newLogs.push(logData);
            return { ...prev, logs: newLogs };
          });
        } else if (chunk.type === 'report') {
          setResearchState(prev => ({
            ...prev,
            report: chunk.data as string,
            isActive: false
          }));
        }
      }
    } catch (error: any) {
      if (error.name === 'AbortError') {
        console.log('Research aborted');
      } else {
        console.error("Deep Research Failed", error);
      }
      setResearchState(prev => ({ ...prev, isActive: false }));
    } finally {
      abortControllerRef.current = null;
    }
  };

  const handleStopResearch = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setResearchState(prev => ({ ...prev, isActive: false }));
  };

  const handleSearch = (e?: React.FormEvent, overrideMode?: AppMode) => {
    e?.preventDefault();
    if (!query.trim()) return;

    const targetMode = overrideMode || mode;
    setMode(targetMode);
    setCurrentPage(1);

    if (targetMode === 'scholar') {
      executeScholarSearch(query, 1, filters);
    } else {
      executeAgentSearch(query);
    }
  };

  // Handle filter changes
  const handleFiltersChange = (newFilters: SearchFilters) => {
    setFilters(newFilters);
    if (searchedQuery) {
      executeScholarSearch(searchedQuery, 1, newFilters);
    }
  };

  // Handle pagination
  const handlePageChange = (page: number) => {
    if (page < 1) return;
    const maxPage = Math.ceil(totalResults / ITEMS_PER_PAGE);
    if (page > maxPage) return;
    executeScholarSearch(searchedQuery, page, filters);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  // Handle viewing related papers
  const handleViewRelated = (paperId: string, type: 'recommendations' | 'references' | 'citations') => {
    setRelatedPaperId(paperId);
    setRelatedType(type);
    setViewMode('related');
  };

  // Handle back from related view
  const handleBackFromRelated = () => {
    setViewMode('search');
  };

  const toggleLang = () => setLang(prev => prev === 'en' ? 'zh' : 'en');

  // Calculate pagination (Semantic Scholar API limits offset to 9999)
  const MAX_ACCESSIBLE_RESULTS = 10000;
  const accessibleResults = Math.min(totalResults, MAX_ACCESSIBLE_RESULTS);
  const totalPages = Math.ceil(accessibleResults / ITEMS_PER_PAGE);
  const getPageNumbers = () => {
    const pages: (number | string)[] = [];
    if (totalPages <= 7) {
      for (let i = 1; i <= totalPages; i++) pages.push(i);
    } else {
      if (currentPage <= 4) {
        for (let i = 1; i <= 5; i++) pages.push(i);
        pages.push('...');
        pages.push(totalPages);
      } else if (currentPage >= totalPages - 3) {
        pages.push(1);
        pages.push('...');
        for (let i = totalPages - 4; i <= totalPages; i++) pages.push(i);
      } else {
        pages.push(1);
        pages.push('...');
        for (let i = currentPage - 1; i <= currentPage + 1; i++) pages.push(i);
        pages.push('...');
        pages.push(totalPages);
      }
    }
    return pages;
  };

  return (
    <div className="min-h-screen bg-[#FFFFFF] text-[#1D1D1F] font-sans selection:bg-[#B3D7FF]">
      
      {/* 1. HEADER - Minimalist */}
      {/* Only show header when searched */}
      <header className={`fixed top-0 w-full z-40 bg-white/80 backdrop-blur-md border-b border-[#E5E5E5] transition-all duration-300 ${hasSearched ? 'h-[60px] opacity-100' : 'h-0 opacity-0 pointer-events-none'}`}>
        <div className="w-full h-full max-w-[1200px] mx-auto px-4 md:px-6 flex items-center justify-between">
           <div className="flex items-center gap-6 flex-1">
              <div onClick={resetSearch} className="cursor-pointer shrink-0 hover:opacity-80 transition-opacity">
                 <Logo size="sm" />
              </div>
              
              {/* Header Search Input - Only for Scholar Mode */}
              {mode === 'scholar' && (
                <form onSubmit={(e) => handleSearch(e)} className="relative w-full max-w-[600px]">
                   <input 
                     type="text" 
                     value={query}
                     onChange={(e) => setQuery(e.target.value)}
                     className="w-full bg-[#F5F5F7] border-none rounded-lg py-1.5 pl-9 pr-8 text-[14px] text-[#1D1D1F] outline-none focus:ring-2 focus:ring-[#0071E3]/20 transition-all placeholder:text-[#86868B]"
                     placeholder={TEXTS[lang].searchPlaceholder}
                   />
                   <div className="absolute left-3 top-1/2 -translate-y-1/2 text-[#86868B]">
                      <Search size={14} />
                   </div>
                   {query && (
                     <button type="button" onClick={() => setQuery('')} className="absolute inset-y-0 right-2 flex items-center text-[#86868B] hover:text-[#1D1D1F]">
                       <X size={14} />
                     </button>
                   )}
                </form>
              )}
              
              {/* Deep Research Title in Header */}
              {mode === 'agent' && (
                 <div className="flex items-center gap-2 text-[#1D1D1F] font-medium">
                    <Sparkles size={16} className="text-[#8B5CF6]" fill="currentColor" />
                    <span>{searchedQuery}</span>
                 </div>
              )}
           </div>

           <div className="flex items-center gap-4 text-sm font-medium text-[#1D1D1F]">
              <button onClick={toggleLang} className="hover:text-[#0071E3] transition-colors px-2 font-medium text-xs tracking-wide">
                 {lang === 'en' ? 'EN' : 'CN'}
              </button>
              <div className="w-7 h-7 rounded-full bg-[#1D1D1F] text-white flex items-center justify-center font-medium text-[10px]">
                U
              </div>
           </div>
        </div>
      </header>

      {/* 2. MAIN CONTENT */}
      <main className={`w-full max-w-[1200px] mx-auto px-4 md:px-6 ${hasSearched ? 'pt-24 pb-12' : 'h-screen flex flex-col items-center justify-center -mt-10'}`}>
        
        {/* LANDING VIEW - Apple Style */}
        {!hasSearched && (
           <div className="flex flex-col items-center w-full max-w-[680px] animate-fade-in text-center">
              <Logo size="lg" />
              
              {/* Main Search Container */}
              <div className="w-full mt-10 relative">
                 {/* Mode Switcher */}
                 <div className="flex justify-center gap-8 mb-8">
                    <button 
                       onClick={() => setMode('scholar')}
                       className={`text-[17px] font-medium pb-2 border-b-2 transition-all ${
                          mode === 'scholar' 
                             ? 'text-[#1D1D1F] border-[#1D1D1F]' 
                             : 'text-[#86868B] border-transparent hover:text-[#1D1D1F]'
                       }`}
                    >
                       {lang === 'en' ? 'Search' : '普通搜索'}
                    </button>
                    <button 
                       onClick={() => setMode('agent')}
                       className={`text-[17px] font-medium pb-2 border-b-2 transition-all ${
                          mode === 'agent' 
                             ? 'text-[#1D1D1F] border-[#1D1D1F]' 
                             : 'text-[#86868B] border-transparent hover:text-[#1D1D1F]'
                       }`}
                    >
                       <div className="flex items-center gap-2">
                          <Sparkles size={18} className={mode === 'agent' ? "text-[#8B5CF6]" : "text-[#86868B]"} />
                          {lang === 'en' ? 'Deep Research' : '深度研究'}
                       </div>
                    </button>
                 </div>

                 <div className="relative group">
                    <input 
                       type="text" 
                       value={query}
                       onChange={(e) => setQuery(e.target.value)}
                       onKeyDown={(e) => {
                          if (e.key === 'Enter') handleSearch(e);
                       }}
                       autoFocus
                       className={`w-full bg-white border hover:border-[#86868B] focus:border-[#0071E3] rounded-full py-4 pl-6 pr-16 text-[17px] text-[#1D1D1F] outline-none shadow-sm hover:shadow-md focus:shadow-lg focus:ring-4 focus:ring-[#0071E3]/10 transition-all duration-200 placeholder:text-[#86868B] ${
                          mode === 'agent' ? 'border-[#8B5CF6] focus:border-[#8B5CF6] focus:ring-[#8B5CF6]/10' : 'border-[#D2D2D7]'
                       }`}
                       placeholder={mode === 'agent' ? (lang === 'en' ? "Enter a topic for deep research..." : "输入要研究的内容...") : TEXTS[lang].searchPlaceholder}
                    />
                    
                    {/* Right side actions */}
                    <div className="absolute right-2 top-1/2 -translate-y-1/2 flex items-center gap-2">
                       {query && (
                          <button 
                             onClick={() => setQuery('')}
                             className="text-[#86868B] hover:text-[#1D1D1F] p-2 rounded-full hover:bg-[#F5F5F7] transition-colors"
                          >
                             <X size={18} strokeWidth={2.5} />
                          </button>
                       )}
                       
                       <button 
                          onClick={(e) => handleSearch(e)}
                          className={`p-3 rounded-full transition-all transform active:scale-95 ${
                             mode === 'agent' 
                                ? 'bg-[#1D1D1F] text-[#8B5CF6] hover:bg-[#333336]' 
                                : 'bg-[#F5F5F7] text-[#1D1D1F] hover:bg-[#E8E8ED]'
                          }`}
                       >
                          {mode === 'agent' ? <Sparkles size={20} fill="currentColor" /> : <Search size={20} strokeWidth={2.5} />}
                       </button>
                    </div>
                 </div>

                 {/* Action Buttons - Removed as requested, integrated into search bar */}
              </div>

              <div className="mt-12">
                <LogoText lang={lang} />
              </div>
           </div>
        )}

        {/* RESULTS VIEW */}
        {hasSearched && (
          <div className="flex gap-10 items-start">
             {/* Left Sidebar (Desktop Only) - Only for Scholar Mode and Search View */}
             {mode === 'scholar' && viewMode === 'search' && (
                <SidebarFilters 
                  lang={lang} 
                  filters={filters}
                  onFiltersChange={handleFiltersChange}
                />
             )}

             {/* Main Content */}
             <div className="flex-1 min-w-0">
                {/* Related Papers View */}
                {mode === 'scholar' && viewMode === 'related' && (
                  <RelatedPapersView
                    paperId={relatedPaperId}
                    type={relatedType}
                    lang={lang}
                    onBack={handleBackFromRelated}
                  />
                )}

                {/* Search Results View */}
                {mode === 'scholar' && viewMode === 'search' && (
                  <div>
                    <div className="text-[13px] text-[#86868B] mb-6 font-medium">
                       {isSearching 
                         ? (lang === 'en' ? 'Searching...' : '搜索中...') 
                         : totalResults > 0 
                           ? (lang === 'en' 
                               ? `${totalResults.toLocaleString()} results${totalResults > MAX_ACCESSIBLE_RESULTS ? ` (showing first ${MAX_ACCESSIBLE_RESULTS.toLocaleString()})` : ''} · Page ${currentPage} of ${totalPages}`
                               : `${totalResults.toLocaleString()} 条结果${totalResults > MAX_ACCESSIBLE_RESULTS ? `（可访问前 ${MAX_ACCESSIBLE_RESULTS.toLocaleString()} 条）` : ''} · 第 ${currentPage}/${totalPages} 页`)
                           : (lang === 'en' ? 'No results' : '无结果')}
                       {apiAvailable === false && <span className="ml-2 text-amber-500">(Demo Mode)</span>}
                    </div>

                    {isSearching ? (
                      <div className="space-y-8 max-w-[700px]">
                         {[1,2,3,4,5].map(i => (
                            <div key={i} className="animate-pulse">
                               <div className="h-5 bg-[#F5F5F7] rounded w-3/4 mb-3" />
                               <div className="h-3 bg-[#F5F5F7] rounded w-1/3 mb-4" />
                               <div className="space-y-2">
                                  <div className="h-3 bg-[#F5F5F7] rounded w-full" />
                                  <div className="h-3 bg-[#F5F5F7] rounded w-5/6" />
                               </div>
                            </div>
                         ))}
                      </div>
                    ) : papers.length > 0 ? (
                      <div>
                         {papers.map((paper) => (
                            <PaperCard 
                               key={paper.paperId} 
                               paper={paper} 
                               lang={lang}
                               onViewRelated={handleViewRelated}
                            />
                         ))}
                         
                         {/* Pagination */}
                         {totalPages > 1 && (
                           <div className="flex items-center justify-center gap-2 mt-12">
                              <button 
                                onClick={() => handlePageChange(currentPage - 1)}
                                disabled={currentPage === 1}
                                className="px-3 py-2 text-sm font-medium text-[#1D1D1F] hover:bg-[#F5F5F7] rounded-lg disabled:opacity-30 disabled:cursor-not-allowed"
                              >
                                {lang === 'en' ? 'Prev' : '上一页'}
                              </button>
                              
                              {getPageNumbers().map((pageNum, idx) => (
                                pageNum === '...' ? (
                                  <span key={`ellipsis-${idx}`} className="px-2 text-[#86868B]">...</span>
                                ) : (
                                  <button 
                                    key={pageNum}
                                    onClick={() => handlePageChange(pageNum as number)}
                                    className={`w-9 h-9 flex items-center justify-center rounded-lg text-sm font-medium transition-colors ${
                                      currentPage === pageNum 
                                        ? 'bg-[#1D1D1F] text-white' 
                                        : 'text-[#1D1D1F] hover:bg-[#F5F5F7]'
                                    }`}
                                  >
                                    {pageNum}
                                  </button>
                                )
                              ))}
                              
                              <button 
                                onClick={() => handlePageChange(currentPage + 1)}
                                disabled={currentPage === totalPages}
                                className="px-3 py-2 text-sm font-medium text-[#1D1D1F] hover:bg-[#F5F5F7] rounded-lg disabled:opacity-30 disabled:cursor-not-allowed"
                              >
                                {lang === 'en' ? 'Next' : '下一页'}
                              </button>
                           </div>
                         )}
                      </div>
                    ) : (
                      <div className="py-20 text-[#86868B] text-center italic">
                        {lang === 'en' ? 'No results found.' : '未找到结果。'}
                      </div>
                    )}
                  </div>
                )}

                {mode === 'agent' && (
                   <DeepResearchView 
                      query={searchedQuery}
                      state={researchState}
                      onStop={handleStopResearch}
                      lang={lang}
                   />
                )}
             </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;

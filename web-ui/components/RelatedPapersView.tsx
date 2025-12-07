import React, { useState, useEffect } from 'react';
import { Paper, Language } from '../types';
import { ArrowLeft, Sparkles, BookOpen, Loader2, Quote } from 'lucide-react';
import { getRecommendations, getReferences, getCitations, getPaper } from '../services/apiService';

interface RelatedPapersViewProps {
  paperId: string;
  type: 'recommendations' | 'references' | 'citations';
  lang: Language;
  onBack: () => void;
}

const ITEMS_PER_PAGE = 20;

const RelatedPapersView: React.FC<RelatedPapersViewProps> = ({ paperId, type, lang, onBack }) => {
  const [papers, setPapers] = useState<Paper[]>([]);
  const [sourcePaper, setSourcePaper] = useState<Paper | null>(null);
  const [loading, setLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalResults, setTotalResults] = useState(0);

  useEffect(() => {
    loadSourcePaper();
    loadPage(1);
  }, [paperId, type]);

  const loadSourcePaper = async () => {
    try {
      const source = await getPaper(paperId);
      setSourcePaper(source);
    } catch (error) {
      console.error('Failed to load source paper:', error);
    }
  };

  const loadPage = async (page: number) => {
    setLoading(true);
    const offset = (page - 1) * ITEMS_PER_PAGE;
    
    try {
      if (type === 'recommendations') {
        const recs = await getRecommendations(paperId, ITEMS_PER_PAGE);
        setPapers(recs);
        setTotalResults(recs.length);
      } else if (type === 'references') {
        const result = await getReferences(paperId, offset, ITEMS_PER_PAGE);
        setPapers(result.papers);
        setTotalResults(result.total);
      } else if (type === 'citations') {
        const result = await getCitations(paperId, offset, ITEMS_PER_PAGE);
        setPapers(result.papers);
        setTotalResults(result.total);
      }
      setCurrentPage(page);
    } catch (error) {
      console.error('Failed to load page:', error);
    } finally {
      setLoading(false);
    }
  };

  const handlePageChange = (page: number) => {
    if (page < 1) return;
    const maxPage = Math.ceil(totalResults / ITEMS_PER_PAGE);
    if (page > maxPage) return;
    loadPage(page);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const totalPages = Math.ceil(totalResults / ITEMS_PER_PAGE);
  const hasPagination = type !== 'recommendations' && totalPages > 1;

  const getTitle = () => {
    if (type === 'recommendations') return lang === 'en' ? 'Similar Papers' : '相似文献';
    if (type === 'references') return lang === 'en' ? 'References' : '参考文献';
    return lang === 'en' ? 'Citing Papers' : '引用文献';
  };
  const title = getTitle();

  const Icon = type === 'recommendations' ? Sparkles : type === 'references' ? BookOpen : Quote;
  const iconColor = type === 'recommendations' ? 'text-amber-500' : type === 'references' ? 'text-blue-500' : 'text-green-600';

  return (
    <div className="w-full max-w-[800px] mx-auto animate-fade-in">
      {/* Back button */}
      <button 
        onClick={onBack}
        className="flex items-center gap-2 text-notion-lightText hover:text-notion-text transition-colors mb-6"
      >
        <ArrowLeft size={16} />
        <span className="text-sm">{lang === 'en' ? 'Back to results' : '返回搜索结果'}</span>
      </button>

      {/* Header */}
      <div className="mb-8 pb-6 border-b border-notion-border">
        <div className={`flex items-center gap-2 text-sm font-medium ${iconColor} mb-2`}>
          <Icon size={16} />
          <span className="uppercase tracking-wide">{title}</span>
        </div>
        
        {sourcePaper && (
          <div>
            <h1 className="text-2xl font-serif font-bold text-notion-text mb-2">
              {sourcePaper.title}
            </h1>
            <div className="text-sm text-notion-lightText">
              {sourcePaper.authors?.[0]?.name}{sourcePaper.authors?.length > 1 ? ' et al.' : ''} · {sourcePaper.year}
            </div>
          </div>
        )}
      </div>

      {/* Papers list */}
      {loading ? (
        <div className="flex items-center justify-center py-20">
          <Loader2 size={24} className="animate-spin text-notion-lightText" />
          <span className="ml-2 text-notion-lightText">
            {lang === 'en' ? 'Loading...' : '加载中...'}
          </span>
        </div>
      ) : papers.length > 0 ? (
        <div>
          <div className="text-sm text-notion-lightText mb-4">
            {totalResults > 0 
              ? (lang === 'en' 
                  ? `${totalResults.toLocaleString()} papers · Showing ${(currentPage - 1) * ITEMS_PER_PAGE + 1}-${Math.min(currentPage * ITEMS_PER_PAGE, totalResults)}`
                  : `共 ${totalResults.toLocaleString()} 篇 · 显示 ${(currentPage - 1) * ITEMS_PER_PAGE + 1}-${Math.min(currentPage * ITEMS_PER_PAGE, totalResults)}`)
              : (lang === 'en' ? 'No papers' : '无文献')}
          </div>
          
          <div className="space-y-5">
            {papers.map((paper) => {
              const getPaperLink = () => paper.externalUrl || paper.url || `https://www.semanticscholar.org/paper/${paper.paperId}`;
              const authorList = paper.authors?.slice(0, 3).map(a => a.name).join(', ') || '';
              const hasMoreAuthors = (paper.authors?.length || 0) > 3;

              return (
                <div key={paper.paperId} className="pb-4 border-b border-gray-100 last:border-0">
                  <a
                    href={getPaperLink()}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-[16px] text-[#1a0dab] hover:underline block mb-1"
                  >
                    {paper.title}
                  </a>
                  <div className="text-[13px] text-[#006621] mb-1">
                    {authorList}{hasMoreAuthors ? '…' : ''} - {paper.venue || 'Publication'}, {paper.year}
                  </div>
                  {paper.abstract && (
                    <div className="text-[13px] text-[#545454] line-clamp-2 mb-1.5">
                      {paper.abstract}
                    </div>
                  )}
                  <div className="text-xs text-[#1a73e8]">
                    {lang === 'en' ? `Cited by ${paper.citationCount?.toLocaleString() || 0}` : `被引用 ${paper.citationCount?.toLocaleString() || 0}`}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Pagination */}
          {hasPagination && (
            <div className="flex items-center justify-center gap-2 mt-8">
              <button 
                onClick={() => handlePageChange(currentPage - 1)}
                disabled={currentPage === 1}
                className="px-3 py-2 text-sm font-medium text-[#1D1D1F] hover:bg-[#F5F5F7] rounded-lg disabled:opacity-30 disabled:cursor-not-allowed"
              >
                {lang === 'en' ? 'Prev' : '上一页'}
              </button>
              
              <span className="px-3 py-2 text-sm text-[#86868B]">
                {lang === 'en' ? `Page ${currentPage} of ${totalPages}` : `第 ${currentPage}/${totalPages} 页`}
              </span>
              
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
        <div className="py-20 text-center text-notion-lightText italic">
          {lang === 'en' ? 'No papers found.' : '未找到文献。'}
        </div>
      )}
    </div>
  );
};

export default RelatedPapersView;

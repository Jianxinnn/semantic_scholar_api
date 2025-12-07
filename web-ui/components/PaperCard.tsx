import React from 'react';
import { Paper, Language } from '../types';
import { FileText, Quote, Sparkles, BookOpen } from 'lucide-react';

interface PaperCardProps {
  paper: Paper;
  lang: Language;
  onViewRelated?: (paperId: string, type: 'recommendations' | 'references' | 'citations') => void;
}

const PaperCard: React.FC<PaperCardProps> = ({ paper, lang, onViewRelated }) => {
  // Get the best URL for this paper (prefer external URL like DOI/ArXiv)
  const getPaperLink = () => {
    return paper.externalUrl || paper.url || `https://www.semanticscholar.org/paper/${paper.paperId}`;
  };


  const handleViewSimilar = () => {
    if (onViewRelated) {
      onViewRelated(paper.paperId, 'recommendations');
    }
  };

  const handleViewRefs = () => {
    if (onViewRelated) {
      onViewRelated(paper.paperId, 'references');
    }
  };

  const handleViewCitations = () => {
    if (onViewRelated) {
      onViewRelated(paper.paperId, 'citations');
    }
  };

  const authorList = paper.authors.slice(0, 3).map(a => a.name).join(', ');
  const hasMoreAuthors = paper.authors.length > 3;

  return (
    <div className="mb-5 pb-5 border-b border-gray-100 last:border-0 animate-fade-in">
      {/* Title - Blue link style like Google Scholar */}
      <h3 className="text-[17px] leading-snug mb-1">
        <a 
          href={getPaperLink()}
          target="_blank"
          rel="noopener noreferrer"
          className="text-[#1a0dab] hover:underline font-normal"
        >
          {paper.title}
        </a>
      </h3>

      {/* Author & Publication Info - Gray text like Google Scholar */}
      <div className="text-[13px] text-[#006621] mb-1.5">
        {authorList}{hasMoreAuthors ? '…' : ''} - {paper.venue || (lang === 'en' ? 'Publication' : '期刊')}, {paper.year}
      </div>

      {/* Abstract Snippet - Dark gray */}
      {paper.abstract && (
        <div className="text-[13px] text-[#545454] leading-relaxed mb-2 line-clamp-2">
          {paper.abstract}
        </div>
      )}

      {/* Action Links - Like Google Scholar's bottom row */}
      <div className="flex items-center flex-wrap gap-4 text-xs">
        {/* Citation count - opens citations page */}
        <button 
          onClick={handleViewCitations}
          className="text-[#1a73e8] hover:underline flex items-center gap-1"
        >
          <Quote size={11} />
          {lang === 'en' ? `Cited by ${paper.citationCount?.toLocaleString() || 0}` : `被引用 ${paper.citationCount?.toLocaleString() || 0}`}
        </button>

        {/* Similar/Related papers */}
        <button 
          onClick={handleViewSimilar}
          className="text-[#1a73e8] hover:underline flex items-center gap-1"
        >
          <Sparkles size={11} />
          {lang === 'en' ? 'Related articles' : '相关文章'}
        </button>

        {/* References */}
        <button 
          onClick={handleViewRefs}
          className="text-[#1a73e8] hover:underline flex items-center gap-1"
        >
          <BookOpen size={11} />
          {lang === 'en' ? 'References' : '参考文献'}
        </button>

        {/* PDF link if available */}
        {paper.openAccessPdf && (
          <a 
            href={paper.openAccessPdf}
            target="_blank"
            rel="noopener noreferrer"
            className="text-[#d93025] hover:underline flex items-center gap-1 font-medium"
          >
            <FileText size={11} />
            [PDF]
          </a>
        )}
      </div>
    </div>
  );
};

export default PaperCard;
import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { moviesService } from '../api/services';
import MovieCard from '../components/MovieCard';
import { Search as SearchIcon } from 'lucide-react';
import { motion } from 'framer-motion';

const Search = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const query = searchParams.get('q') || '';
  
  const [inputValue, setInputValue] = useState(query);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);

  useEffect(() => {
    const fetchResults = async () => {
      if (!query) {
        setResults([]);
        setHasMore(false);
        return;
      }
      setLoading(true);
      setPage(1);
      try {
        const data = await moviesService.search(query, 1);
        setResults(data.results);
        setHasMore(data.results.length > 0);
      } catch (error) {
        console.error('Search error:', error);
      } finally {
        setLoading(false);
      }
    };
    
    // Debounce search slightly
    const timer = setTimeout(() => {
      fetchResults();
    }, 500);
    
    return () => clearTimeout(timer);
  }, [query]);

  const handleSearch = (e) => {
    e.preventDefault();
    if (inputValue.trim()) {
      setSearchParams({ q: inputValue });
    } else {
      setSearchParams({});
    }
  };

  const loadMore = async () => {
    if (loadingMore || !hasMore) return;
    setLoadingMore(true);
    const nextPage = page + 1;
    try {
      const data = await moviesService.search(query, nextPage);
      setResults(prev => [...prev, ...data.results]);
      setPage(nextPage);
      setHasMore(data.results.length > 0);
    } catch (error) {
      console.error('Search error:', error);
    } finally {
      setLoadingMore(false);
    }
  };

  return (
    <div className="page-container" style={{ minHeight: '100vh' }}>
      <div style={{ maxWidth: '800px', margin: '0 auto 4rem auto' }}>
        <form onSubmit={handleSearch} style={{ position: 'relative' }}>
          <input
            type="text"
            value={inputValue}
            onChange={(e) => {
              setInputValue(e.target.value);
              if (e.target.value.trim()) {
                setSearchParams({ q: e.target.value });
              } else {
                setSearchParams({});
              }
            }}
            placeholder="Search for movies..."
            style={{
              width: '100%',
              padding: '1.5rem 1.5rem 1.5rem 4rem',
              fontSize: '1.5rem',
              borderRadius: '100px',
              backgroundColor: 'var(--bg-card)',
              backdropFilter: 'blur(10px)',
              border: '1px solid var(--border-glass)',
              color: 'var(--text-primary)'
            }}
          />
          <SearchIcon 
            size={32} 
            color="var(--text-secondary)" 
            style={{ position: 'absolute', left: '1.5rem', top: '50%', transform: 'translateY(-50%)' }} 
          />
        </form>
      </div>

      {loading ? (
        <div className="movie-grid">
          {[1,2,3,4,5].map(i => <div key={i} className="skeleton" style={{ height: '300px' }}></div>)}
        </div>
      ) : query && results.length === 0 ? (
        <div style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>
          <h3>No results found for "{query}"</h3>
        </div>
      ) : (
        <>
          <div className="movie-grid">
            {results.map((movie, index) => (
              <motion.div
                key={`${movie.id}-${index}`}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, delay: Math.min((index % 20) * 0.05, 0.5) }}
              >
                <MovieCard movie={movie} />
              </motion.div>
            ))}
          </div>
          {hasMore && (
            <div style={{ textAlign: 'center', marginTop: '3rem' }}>
              <button className="btn-glass" onClick={loadMore} disabled={loadingMore} style={{ margin: '0 auto' }}>
                {loadingMore ? 'Loading...' : 'Load More'}
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
};

export default Search;

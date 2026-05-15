import { useState, useEffect } from 'react';
import { interactionsService } from '../api/services';
import MovieCard from '../components/MovieCard';
import { Bookmark } from 'lucide-react';
import { motion } from 'framer-motion';

const Watchlist = () => {
  const [watchlist, setWatchlist] = useState([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);

  useEffect(() => {
    const fetchWatchlist = async () => {
      try {
        const data = await interactionsService.getWatchlist(1, 20);
        setWatchlist(data.results);
        setHasMore(data.results.length === 20); // if it returns limit, there might be more
      } catch (error) {
        console.error('Error fetching watchlist:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchWatchlist();
  }, []);

  const loadMore = async () => {
    if (loadingMore || !hasMore) return;
    setLoadingMore(true);
    const nextPage = page + 1;
    try {
      const data = await interactionsService.getWatchlist(nextPage, 20);
      setWatchlist(prev => [...prev, ...data.results]);
      setPage(nextPage);
      setHasMore(data.results.length === 20);
    } catch (error) {
      console.error('Error fetching more watchlist:', error);
    } finally {
      setLoadingMore(false);
    }
  };

  return (
    <div className="page-container">
      <div style={{ marginBottom: '4rem' }}>
        <h1 className="cinematic-title" style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <Bookmark color="var(--accent-red)" size={40} />
          My Watchlist
        </h1>
      </div>

      {loading ? (
        <div className="movie-grid">
          {[1,2,3,4].map(i => <div key={i} className="skeleton" style={{ height: '300px' }}></div>)}
        </div>
      ) : watchlist.length === 0 ? (
        <div style={{ textAlign: 'center', color: 'var(--text-secondary)', padding: '4rem' }}>
          <h3>Your watchlist is empty.</h3>
          <p>Go discover some movies and add them here!</p>
        </div>
      ) : (
        <>
          <div className="movie-grid">
            {watchlist.map((movie, index) => (
              <motion.div
                key={`${movie.id}-${index}`}
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.4, delay: (index % 20) * 0.05 }}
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

export default Watchlist;

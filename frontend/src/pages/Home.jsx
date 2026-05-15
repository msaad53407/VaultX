import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import { Play, Plus } from 'lucide-react';
import { moviesService } from '../api/services';
import MovieCard from '../components/MovieCard';

const Home = () => {
  const [trending, setTrending] = useState([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);

  useEffect(() => {
    const fetchTrending = async () => {
      try {
        const data = await moviesService.getTrending(1);
        setTrending(data.results);
        setHasMore(data.page < data.total); // Assuming total is total pages, or we can just use data.results.length === 20
      } catch (error) {
        console.error('Error fetching trending:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchTrending();
  }, []);

  const loadMore = async () => {
    if (loadingMore || !hasMore) return;
    setLoadingMore(true);
    const nextPage = page + 1;
    try {
      const data = await moviesService.getTrending(nextPage);
      setTrending(prev => [...prev, ...data.results]);
      setPage(nextPage);
      setHasMore(data.results.length > 0);
    } catch (error) {
      console.error('Error fetching more trending:', error);
    } finally {
      setLoadingMore(false);
    }
  };

  const heroMovie = trending.length > 0 ? trending[0] : null;

  if (loading) {
    return (
      <div style={{ padding: '2rem' }}>
        <div className="skeleton" style={{ height: '70vh', width: '100%', marginBottom: '2rem' }}></div>
        <div style={{ display: 'flex', gap: '1rem' }}>
          {[1,2,3,4,5].map(i => <div key={i} className="skeleton" style={{ height: '300px', width: '200px' }}></div>)}
        </div>
      </div>
    );
  }

  return (
    <div>
      {/* Hero Section */}
      {heroMovie && (
        <div className="hero-container" style={{ 
          position: 'relative', 
          height: '80vh', 
          display: 'flex', 
          alignItems: 'center',
          marginTop: '-80px' // offset navbar
        }}>
          <div style={{
            position: 'absolute',
            inset: 0,
            backgroundImage: `url(${heroMovie.poster_url?.replace('w500', 'original') || heroMovie.poster_url})`,
            backgroundSize: 'cover',
            backgroundPosition: 'top',
            zIndex: -2,
            filter: 'brightness(0.5)'
          }}></div>
          <div className="vignette" style={{ zIndex: -1 }}></div>

          <motion.div 
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            style={{ maxWidth: '600px', zIndex: 10 }}
          >
            <h1 className="cinematic-title" style={{ marginBottom: '1rem' }}>{heroMovie.title}</h1>
            <p style={{ color: 'var(--text-secondary)', fontSize: '1.1rem', lineHeight: 1.6, marginBottom: '2rem' }}>
              {heroMovie.overview?.substring(0, 150)}...
            </p>
            <div style={{ display: 'flex', gap: '1rem' }}>
              <Link to={`/movie/${heroMovie.tmdb_id || heroMovie.id}`} style={{ textDecoration: 'none' }}>
                <button className="btn-primary">
                  <Play size={20} fill="currentColor" /> More Info
                </button>
              </Link>
            </div>
          </motion.div>
        </div>
      )}

      {/* Trending Section */}
      <div className="page-container">
        <h2 style={{ fontSize: '2rem', marginBottom: '2rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span style={{ width: '4px', height: '1.5rem', background: 'var(--accent-red)', borderRadius: '2px' }}></span>
          Trending This Week
        </h2>
        
        <div className="movie-grid">
          {trending.slice(1).map((movie, index) => (
            <motion.div
              key={`${movie.id}-${index}`}
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.5, delay: (index % 20) * 0.05 }}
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
      </div>
    </div>
  );
};

export default Home;

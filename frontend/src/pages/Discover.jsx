import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { recommendationsService } from '../api/services';
import MovieCard from '../components/MovieCard';
import { useAuth } from '../context/AuthContext';
import { Sparkles } from 'lucide-react';

const Discover = () => {
  const { user } = useAuth();
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchRecommendations = async () => {
      try {
        const data = await recommendationsService.getMe(20);
        setRecommendations(data.results);
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to fetch recommendations');
      } finally {
        setLoading(false);
      }
    };

    if (user) {
      fetchRecommendations();
    } else {
      setLoading(false);
    }
  }, [user]);

  if (!user) {
    return (
      <div style={{ padding: '6rem 4rem', textAlign: 'center' }}>
        <h2 className="cinematic-title" style={{ fontSize: '3rem', marginBottom: '1rem' }}>Discover Your Next Favorite</h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '1.2rem' }}>Please sign in to get personalized recommendations based on your taste.</p>
      </div>
    );
  }

  return (
    <div className="page-container">
      <div style={{ marginBottom: '4rem', textAlign: 'center' }}>
        <h1 className="cinematic-title" style={{ display: 'inline-flex', alignItems: 'center', gap: '1rem' }}>
          <Sparkles color="var(--accent-primary)" />
          Top Picks For You
        </h1>
        <p style={{ color: 'var(--text-secondary)', marginTop: '1rem', fontSize: '1.1rem' }}>
          Personalized recommendations based on your ratings and interactions.
        </p>
      </div>

      {loading ? (
        <div className="movie-grid">
          {[1,2,3,4,5,6,7,8].map(i => <div key={i} className="skeleton" style={{ height: '300px' }}></div>)}
        </div>
      ) : error ? (
        <div style={{ color: 'var(--accent-red)', textAlign: 'center', padding: '2rem' }}>{error}</div>
      ) : recommendations.length === 0 ? (
        <div style={{ textAlign: 'center', color: 'var(--text-secondary)', padding: '4rem' }}>
          <h3>Not enough data yet.</h3>
          <p>Rate more movies to unlock personalized recommendations!</p>
        </div>
      ) : (
        <div className="movie-grid">
          {recommendations.map((movie, index) => (
            <motion.div
              key={movie.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: index * 0.05 }}
            >
              <MovieCard movie={movie} />
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
};

export default Discover;

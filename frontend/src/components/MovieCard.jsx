import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Star } from 'lucide-react';
import { motion } from 'framer-motion';

const MovieCard = ({ movie }) => {
  const ref = useRef(null);
  const [rotateX, setRotateX] = useState(0);
  const [rotateY, setRotateY] = useState(0);
  const [isHovered, setIsHovered] = useState(false);

  const imageUrl = movie.poster_url 
    ? movie.poster_url 
    : 'https://placehold.co/500x750/1a1a1a/ffffff?text=No+Poster';

  const handleMouseMove = (e) => {
    if (!ref.current) return;
    const rect = ref.current.getBoundingClientRect();
    const width = rect.width;
    const height = rect.height;
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;
    
    const xPct = mouseX / width - 0.5;
    const yPct = mouseY / height - 0.5;
    
    setRotateX(yPct * -15); // max 15 deg
    setRotateY(xPct * 15);
  };

  const handleMouseLeave = () => {
    setRotateX(0);
    setRotateY(0);
    setIsHovered(false);
  };

  return (
    <motion.div
      ref={ref}
      onMouseMove={handleMouseMove}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={handleMouseLeave}
      animate={{ 
        rotateX, 
        rotateY, 
        scale: isHovered ? 1.05 : 1,
        z: isHovered ? 50 : 0
      }}
      transition={{ type: 'spring', stiffness: 400, damping: 30, mass: 0.5 }}
      style={{ 
        perspective: 1000, 
        transformStyle: 'preserve-3d',
        zIndex: isHovered ? 20 : 1
      }}
    >
      <Link to={`/movie/${movie.tmdb_id || movie.id}`} style={{ textDecoration: 'none' }}>
        <div className="movie-poster" style={{ transformStyle: 'preserve-3d' }}>
          <img 
            src={imageUrl} 
            alt={movie.title} 
            loading="lazy" 
            onError={(e) => {
              e.target.onerror = null;
              e.target.src = 'https://placehold.co/500x750/1a1a1a/ffffff?text=No+Poster';
            }}
            style={{ 
              transform: isHovered ? 'translateZ(20px)' : 'translateZ(0px)',
              transition: 'transform 0.3s ease-out'
            }}
          />
          <div 
            className="poster-overlay"
            style={{ 
              transform: isHovered ? 'translateZ(40px)' : 'translateZ(0px)',
              transition: 'transform 0.3s ease-out',
              opacity: isHovered ? 1 : 0
            }}
          >
            <h3 style={{ color: '#fff', fontSize: '1.2rem', marginBottom: '0.25rem', lineHeight: 1.2 }}>
              {movie.title}
            </h3>
            {movie.vote_average && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', color: '#f59e0b', fontSize: '0.9rem', fontWeight: 600 }}>
                <Star size={14} fill="#f59e0b" />
                <span>{movie.vote_average.toFixed(1)}</span>
              </div>
            )}
          </div>
        </div>
      </Link>
    </motion.div>
  );
};

export default MovieCard;

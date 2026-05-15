import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Play, Bookmark, Star, ChevronLeft } from "lucide-react";
import { moviesService, interactionsService } from "../api/services";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const MovieDetail = () => {
  const { tmdbId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { addToast } = useToast();

  const [movie, setMovie] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [rating, setRating] = useState(0);

  useEffect(() => {
    const fetchMovie = async () => {
      try {
        const data = await moviesService.getDetail(tmdbId);
        setMovie(data);
        if (data.user_rating) {
          setRating(data.user_rating);
        }
      } catch (error) {
        console.error("Error fetching movie details:", error);
      } finally {
        setLoading(false);
      }
    };
    fetchMovie();
  }, [tmdbId]);

  const handleWatchlist = async () => {
    if (!user) return navigate("/login");
    if (!movie) return;

    setActionLoading(true);
    try {
      if (movie.is_watchlist) {
        await interactionsService.removeFromWatchlist(movie.id);
        setMovie((prev) => ({ ...prev, is_watchlist: false }));
        addToast("Removed from watchlist", "info");
      } else {
        await interactionsService.addToWatchlist(movie.id);
        setMovie((prev) => ({ ...prev, is_watchlist: true }));
        addToast("Added to watchlist!", "success");
      }
    } catch (error) {
      console.error(error);
      addToast(`Failed to ${movie.is_watchlist ? 'remove from' : 'add to'} watchlist`, "error");
    } finally {
      setActionLoading(false);
    }
  };

  const handleRate = async (value) => {
    if (!user) return navigate("/login");
    if (!movie) return;

    setRating(value);
    try {
      await interactionsService.rate(movie.id, value);
      setMovie((prev) => ({ ...prev, user_rating: value }));
      addToast(`Rated ${value} stars!`, "success");
    } catch (error) {
      console.error(error);
      addToast("Failed to rate", "error");
    }
  };

  if (loading) {
    return (
      <div
        className="skeleton"
        style={{ height: "100vh", width: "100%" }}
      ></div>
    );
  }

  if (!movie) {
    return (
      <div style={{ padding: "4rem", textAlign: "center" }}>
        Movie not found
      </div>
    );
  }

  const bgUrl =
    movie.poster_url?.replace("w500", "original") ||
    movie.poster_url ||
    "https://placehold.co/1920x1080/1a1a1a/ffffff?text=No+Backdrop";

  let parsedGenres = [];
  try {
    if (Array.isArray(movie.genres)) {
      parsedGenres = movie.genres;
    } else if (typeof movie.genres === "string") {
      if (movie.genres.startsWith("[")) {
        parsedGenres = JSON.parse(movie.genres);
      } else {
        parsedGenres = movie.genres.split("|");
      }
    }
  } catch (e) {
    console.error("Failed to parse genres:", e);
  }

  return (
    <div style={{ minHeight: "100vh", paddingBottom: "4rem" }}>
      {/* Backdrop */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: "80vh",
          backgroundImage: `url(${bgUrl})`,
          backgroundSize: "cover",
          backgroundPosition: "top center",
          zIndex: -2,
          filter: "brightness(0.3) blur(5px)",
        }}
      ></div>
      <div className="vignette" style={{ zIndex: -1, height: "80vh" }}></div>

      <div className="movie-detail-container">
        {/* Left Col - Poster */}
        <motion.div
          initial={{ opacity: 0, x: -30 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.6 }}
          className="movie-poster-container"
          style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}
        >
          <button
            onClick={() => navigate(-1)}
            className="btn-glass"
            style={{
              alignSelf: "flex-start",
              padding: "0.5rem",
              borderRadius: "50%",
            }}
          >
            <ChevronLeft size={24} />
          </button>
          <div
            className="glass"
            style={{ padding: "0.5rem", borderRadius: "16px" }}
          >
            <img
              src={
                movie.poster_url ||
                "https://placehold.co/500x750/1a1a1a/ffffff?text=No+Poster"
              }
              alt={movie.title}
              onError={(e) => {
                e.target.onerror = null;
                e.target.src =
                  "https://placehold.co/500x750/1a1a1a/ffffff?text=No+Poster";
              }}
              style={{ width: "100%", borderRadius: "12px", display: "block" }}
            />
          </div>
        </motion.div>

        {/* Right Col - Details */}
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
          className="movie-info-container"
        >
          <h1 className="cinematic-title" style={{ marginTop: "1rem" }}>
            {movie.title}
          </h1>

          <div
            style={{
              display: "flex",
              gap: "1.5rem",
              alignItems: "center",
              color: "var(--text-secondary)",
            }}
          >
            <span
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.5rem",
                color: "#f59e0b",
                fontWeight: "bold",
              }}
            >
              <Star size={20} fill="currentColor" />
              {movie.vote_average?.toFixed(1) || "NR"}
            </span>
            {movie.release_date && (
              <span>{movie.release_date.split("-")[0]}</span>
            )}
            {parsedGenres.length > 0 && (
              <div style={{ display: "flex", gap: "0.5rem" }}>
                {parsedGenres.map((g) => (
                  <span
                    key={g}
                    style={{
                      padding: "0.25rem 0.75rem",
                      background: "rgba(255,255,255,0.1)",
                      borderRadius: "100px",
                      fontSize: "0.8rem",
                    }}
                  >
                    {g}
                  </span>
                ))}
              </div>
            )}
          </div>

          <p
            style={{
              fontSize: "1.1rem",
              lineHeight: 1.8,
              maxWidth: "800px",
              marginTop: "1rem",
            }}
          >
            {movie.overview}
          </p>

          <div className="action-buttons">
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              className="btn-primary"
              style={{
                padding: "1rem 2rem",
                fontSize: "1.1rem",
                justifyContent: "center",
              }}
            >
              <Play size={24} fill="currentColor" /> Play Trailer
            </motion.button>
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              className={movie.is_liked ? "btn-danger" : "btn-glass"}
              onClick={async () => {
                if (!user) return navigate("/login");
                if (!movie) return;
                setActionLoading(true);
                try {
                  if (movie.is_liked) {
                    await interactionsService.unlike(movie.id);
                    setMovie((prev) => ({ ...prev, is_liked: false }));
                    addToast("Unliked", "info");
                  } else {
                    await interactionsService.like(movie.id);
                    setMovie((prev) => ({ ...prev, is_liked: true }));
                    addToast("Liked!", "success");
                  }
                } catch (error) {
                  console.error(error);
                  addToast(`Failed to ${movie.is_liked ? 'unlike' : 'like'}`, "error");
                } finally {
                  setActionLoading(false);
                }
              }}
              disabled={actionLoading}
              style={{
                padding: "1rem 2rem",
                fontSize: "1.1rem",
                justifyContent: "center",
              }}
            >
              {movie.is_liked ? "Dislike" : "Like"}
            </motion.button>
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              className={movie.is_watchlist ? "btn-danger" : "btn-glass"}
              onClick={handleWatchlist}
              disabled={actionLoading}
              style={{
                padding: "1rem 2rem",
                fontSize: "1.1rem",
                justifyContent: "center",
              }}
            >
              <Bookmark size={24} fill={movie.is_watchlist ? "currentColor" : "none"} />{" "}
              {movie.is_watchlist ? "Remove from Watchlist" : (actionLoading ? "Adding..." : "Add to Watchlist")}
            </motion.button>
          </div>

          {/* Rating Section */}
          <div style={{ marginTop: "3rem" }}>
            <h3
              style={{ marginBottom: "1rem", color: "var(--text-secondary)" }}
            >
              Rate this movie
            </h3>
            <div style={{ display: "flex", gap: "0.5rem" }}>
              {[1, 2, 3, 4, 5].map((star) => (
                <motion.button
                  key={star}
                  whileHover={{ scale: 1.2, rotate: 10 }}
                  whileTap={{ scale: 0.8 }}
                  onClick={() => handleRate(star)}
                  style={{
                    background: "none",
                    border: "none",
                    cursor: "pointer",
                    color: star <= rating ? "#f59e0b" : "var(--text-secondary)",
                    transition: "color 0.2s",
                  }}
                >
                  <Star
                    size={32}
                    fill={star <= rating ? "currentColor" : "none"}
                  />
                </motion.button>
              ))}
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
};

export default MovieDetail;

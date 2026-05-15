import { useState, useEffect } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { Film, Home, Compass, Search, Bookmark, LogOut, Menu, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { motion, AnimatePresence } from 'framer-motion';

const Navbar = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  // Close mobile menu on route change
  useEffect(() => {
    setIsMobileMenuOpen(false);
  }, [location]);

  const handleLogout = () => {
    logout();
    navigate('/');
    setIsMobileMenuOpen(false);
  };

  return (
    <>
      <nav className="glass-panel navbar-container">
        <div className="mobile-menu-btn">
          <button onClick={() => setIsMobileMenuOpen(true)} className="btn-glass" style={{ padding: '0.5rem', border: 'none' }}>
            <Menu size={24} />
          </button>
        </div>

        <Link to="/" className="nav-logo" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', textDecoration: 'none', color: 'var(--text-primary)' }}>
        <Film size={28} color="var(--accent-red)" />
        <span style={{ fontFamily: 'var(--font-heading)', fontSize: '1.5rem', fontWeight: 800, letterSpacing: '-0.02em' }}>VAULTX</span>
      </Link>

      <div className="nav-links desktop-only">
        <Link to="/" style={navLinkStyle}><Home size={20} /> Home</Link>
        <Link to="/discover" style={navLinkStyle}><Compass size={20} /> Discover</Link>
        <Link to="/search" style={navLinkStyle}><Search size={20} /> Search</Link>
        {user && <Link to="/watchlist" style={navLinkStyle}><Bookmark size={20} /> Watchlist</Link>}
      </div>

      <div className="nav-actions desktop-only">
        {user ? (
          <>
            <button onClick={handleLogout} className="btn-glass" style={{ padding: '0.5rem 1rem' }}>
              <LogOut size={16} /> Logout
            </button>
          </>
        ) : (
          <Link to="/login" className="btn-primary" style={{ textDecoration: 'none' }}>Sign In</Link>
        )}
      </div>
    </nav>

      <AnimatePresence>
        {isMobileMenuOpen && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="mobile-overlay"
              onClick={() => setIsMobileMenuOpen(false)}
            />
            <motion.div
              initial={{ x: '100%' }}
              animate={{ x: 0 }}
              exit={{ x: '100%' }}
              transition={{ type: 'spring', damping: 25, stiffness: 200 }}
              className="mobile-side-sheet glass"
            >
              <div className="mobile-sheet-header">
                <Link to="/" className="nav-logo" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', textDecoration: 'none', color: 'var(--text-primary)' }}>
                  <Film size={28} color="var(--accent-red)" />
                  <span style={{ fontFamily: 'var(--font-heading)', fontSize: '1.5rem', fontWeight: 800, letterSpacing: '-0.02em' }}>VAULTX</span>
                </Link>
                <button onClick={() => setIsMobileMenuOpen(false)} className="btn-glass" style={{ padding: '0.5rem', border: 'none', borderRadius: '50%' }}>
                  <X size={24} />
                </button>
              </div>

              <div className="mobile-nav-links">
                <Link to="/" style={mobileNavLinkStyle}><Home size={24} /> Home</Link>
                <Link to="/discover" style={mobileNavLinkStyle}><Compass size={24} /> Discover</Link>
                <Link to="/search" style={mobileNavLinkStyle}><Search size={24} /> Search</Link>
                {user && <Link to="/watchlist" style={mobileNavLinkStyle}><Bookmark size={24} /> Watchlist</Link>}
              </div>

              <div className="mobile-nav-actions" style={{ marginTop: 'auto' }}>
                {user ? (
                  <button onClick={handleLogout} className="btn-glass" style={{ width: '100%', justifyContent: 'center', padding: '1rem' }}>
                    <LogOut size={20} /> Logout
                  </button>
                ) : (
                  <Link to="/login" className="btn-primary" style={{ width: '100%', justifyContent: 'center', textDecoration: 'none', padding: '1rem' }}>Sign In</Link>
                )}
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </>
  );
};

const navLinkStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: '0.5rem',
  color: 'var(--text-secondary)',
  textDecoration: 'none',
  fontWeight: 500,
  transition: 'color 0.2s',
};

const mobileNavLinkStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: '1rem',
  color: 'var(--text-primary)',
  textDecoration: 'none',
  fontWeight: 600,
  fontSize: '1.2rem',
  padding: '1rem',
  borderRadius: '12px',
  transition: 'background 0.2s',
};

export default Navbar;

import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import { Home } from 'lucide-react';

const NotFound = () => {
  return (
    <div className="page-container" style={{ minHeight: '80vh', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center' }}>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
      >
        <h1 style={{ fontSize: '6rem', margin: 0, color: 'var(--accent-red)', fontFamily: 'var(--font-heading)' }}>404</h1>
        <h2 style={{ fontSize: '2rem', marginBottom: '1rem' }}>Page Not Found</h2>
        <p style={{ color: 'var(--text-secondary)', marginBottom: '2rem', fontSize: '1.2rem' }}>
          Looks like you've wandered into an unknown part of VaultX.
        </p>
        <Link to="/" style={{ textDecoration: 'none' }}>
          <button className="btn-primary" style={{ margin: '0 auto', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Home size={20} /> Back to Home
          </button>
        </Link>
      </motion.div>
    </div>
  );
};

export default NotFound;

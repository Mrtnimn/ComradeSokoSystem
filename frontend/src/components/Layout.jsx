import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { subscribeSlowServer } from '../api/client';
import { useAuth } from '../context/useAuth';
import './Layout.css';

const ROUTE_TITLES = {
  '/': 'ComradeSoko — Student Campus Marketplace',
  '/browse': 'Browse Listings — ComradeSoko',
  '/leavers-clearance': "Leavers' Clearance — ComradeSoko",
  '/fresher-starter': 'Fresher Starter — ComradeSoko',
  '/listings/new': 'Post a Listing — ComradeSoko',
  '/my-listings': 'My Listings — ComradeSoko',
  '/inbox': 'Interests Inbox — ComradeSoko',
  '/login': 'Log In — ComradeSoko',
  '/register': 'Create Account — ComradeSoko',
};

function getPageTitle(pathname) {
  if (ROUTE_TITLES[pathname]) {
    return ROUTE_TITLES[pathname];
  }
  if (pathname.startsWith('/listings/') && pathname.endsWith('/edit')) {
    return 'Edit Listing — ComradeSoko';
  }
  if (pathname.startsWith('/listings/')) {
    return 'Listing Details — ComradeSoko';
  }
  if (pathname.startsWith('/s/')) {
    return 'Seller Page — ComradeSoko';
  }
  return 'Page Not Found — ComradeSoko';
}

export default function Layout() {
  const { user, isAuthenticated, logout } = useAuth();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [isSlowServer, setIsSlowServer] = useState(false);
  const location = useLocation();
  const mainRef = useRef(null);
  const toggleBtnRef = useRef(null);
  const hasMountedRef = useRef(false);

  useEffect(() => {
    return subscribeSlowServer(setIsSlowServer);
  }, []);

  useEffect(() => {
    document.title = getPageTitle(location.pathname);
    if (hasMountedRef.current) {
      mainRef.current?.focus();
    } else {
      hasMountedRef.current = true;
    }
  }, [location.pathname]);

  useEffect(() => {
    if (!drawerOpen) {
      return undefined;
    }
    function handleKeyDown(event) {
      if (event.key === 'Escape') {
        setDrawerOpen(false);
        toggleBtnRef.current?.focus();
      }
    }
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [drawerOpen]);

  function closeDrawer() {
    setDrawerOpen(false);
  }

  return (
    <div className="site-shell">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <div aria-live="polite">
        {isSlowServer && (
          <div className="slow-server-banner" role="status">
            The server is waking up, please wait a moment…
          </div>
        )}
      </div>

      <header className="site-header">
        <div className="container header-inner">
          <Link to="/" className="brand-link" onClick={closeDrawer}>
            ComradeSoko
          </Link>

          <button
            ref={toggleBtnRef}
            type="button"
            className="nav-toggle"
            aria-expanded={drawerOpen}
            aria-controls="primary-navigation"
            onClick={() => setDrawerOpen((prev) => !prev)}
          >
            {drawerOpen ? 'Close menu' : 'Menu'}
          </button>

          <nav
            id="primary-navigation"
            aria-label="Primary"
            className={`nav-drawer${drawerOpen ? ' is-open' : ''}`}
          >
            <ul className="nav-links">
              <li>
                <NavLink to="/browse" className="nav-link" onClick={closeDrawer}>
                  Browse
                </NavLink>
              </li>
              <li>
                <NavLink to="/leavers-clearance" className="nav-link" onClick={closeDrawer}>
                  Leavers&apos; Clearance
                </NavLink>
              </li>
              <li>
                <NavLink to="/fresher-starter" className="nav-link" onClick={closeDrawer}>
                  Fresher Starter
                </NavLink>
              </li>
              {isAuthenticated && (
                <>
                  <li>
                    <NavLink to="/listings/new" className="nav-link" onClick={closeDrawer}>
                      Post Listing
                    </NavLink>
                  </li>
                  <li>
                    <NavLink to="/my-listings" className="nav-link" onClick={closeDrawer}>
                      My Listings
                    </NavLink>
                  </li>
                  <li>
                    <NavLink to="/inbox" className="nav-link" onClick={closeDrawer}>
                      Inbox
                    </NavLink>
                  </li>
                </>
              )}
            </ul>

            <div className="nav-auth">
              {isAuthenticated ? (
                <>
                  <span className="nav-user-meta">
                    <span>{user?.first_name || user?.email}</span>
                    {user?.is_email_verified && (
                      <span className="badge-student-email">Student email</span>
                    )}
                  </span>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => {
                      closeDrawer();
                      logout();
                    }}
                  >
                    Log out
                  </button>
                </>
              ) : (
                <>
                  <NavLink to="/login" className="btn btn-secondary" onClick={closeDrawer}>
                    Log in
                  </NavLink>
                  <NavLink to="/register" className="btn btn-primary" onClick={closeDrawer}>
                    Create account
                  </NavLink>
                </>
              )}
            </div>
          </nav>
        </div>
      </header>

      <main id="main-content" ref={mainRef} tabIndex={-1} className="site-main">
        <Outlet />
      </main>

      <footer className="site-footer">
        <div className="container footer-inner">
          <p style={{ margin: 0 }}>
            <strong>ComradeSoko</strong> - A convenient marketplace for students.
          </p>
          <p style={{ margin: 0 }}>Swap, Sell or Buy what you need with fellow comrades.</p>
        </div>
      </footer>
    </div>
  );
}

import { Link } from 'react-router-dom';

export default function NotFoundPage() {
  return (
    <div className="container" style={{ paddingBlock: 'var(--space-10)' }}>
      <h1>Page not found</h1>
      <p style={{ color: 'var(--color-text-muted)' }}>
        The page you requested does not exist or may have moved.
      </p>
      <Link to="/" className="btn btn-primary" style={{ marginTop: 'var(--space-4)' }}>
        Go to home
      </Link>
    </div>
  );
}

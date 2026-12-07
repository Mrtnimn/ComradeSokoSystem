import { Link, useSearchParams } from 'react-router-dom';
import { fetchInterestsInbox } from '../api/interests';
import Pagination from '../components/Pagination';
import StateBanner from '../components/StateBanner';
import { useListings } from '../hooks/useListings';
import { formatDate, formatKes } from '../utils/format';
import './InboxPage.css';

export default function InboxPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const page = Math.max(1, Number(searchParams.get('page') || 1));

  const { items, count, hasNext, hasPrev, loading, error, reload } = useListings(
    `inbox:${page}`,
    { page },
    fetchInterestsInbox,
  );

  function handlePageChange(nextPage) {
    const next = new URLSearchParams(searchParams);
    if (nextPage <= 1) {
      next.delete('page');
    } else {
      next.set('page', String(nextPage));
    }
    setSearchParams(next);
  }

  return (
    <div className="container inbox-page">
      <header className="catalog-header">
        <div>
          <h1 className="catalog-title">Interests Inbox</h1>
          <p className="catalog-subtitle">
            Buyers who clicked &ldquo;I&apos;m interested&rdquo; on your listings.
          </p>
        </div>
        <Link to="/my-listings" className="btn btn-secondary">
          My listings
        </Link>
      </header>

      {loading ? (
        <StateBanner variant="loading" title="Loading inbox..." />
      ) : error ? (
        <StateBanner
          variant="error"
          title="Could not load inbox"
          message={error}
          actionLabel="Try again"
          onAction={reload}
        />
      ) : items.length === 0 ? (
        <StateBanner
          variant="empty"
          title="No buyer interests yet"
          message="When a student expresses interest in one of your listings, their message and email will appear here."
        />
      ) : (
        <>
          <div className="inbox-list">
            {items.map((item) => (
              <article key={item.id} className="inbox-card">
                <div className="inbox-card-header">
                  <div>
                    <h2 className="inbox-listing-title">
                      <Link to={`/listings/${item.listing_slug}`}>{item.listing_title}</Link>
                    </h2>
                    <p className="inbox-meta">
                      {formatKes(item.listing_price_kes)} · Received {formatDate(item.created_at)}
                    </p>
                  </div>
                  <span className={`badge-status badge-status--${item.listing_status}`}>
                    {item.listing_status}
                  </span>
                </div>

                <div className="inbox-buyer-row">
                  <strong>{item.buyer_name}</strong>
                  {item.buyer_is_verified ? (
                    <span className="badge-student-email">Student email</span>
                  ) : null}
                  {item.buyer_institution ? (
                    <span className="inbox-meta">{item.buyer_institution}</span>
                  ) : null}
                </div>

                {item.message ? <p className="inbox-message">&ldquo;{item.message}&rdquo;</p> : null}

                <div className="inbox-actions">
                  <a
                    href={`mailto:${item.buyer_email}?subject=${encodeURIComponent(`Re: ${item.listing_title} on ComradeSoko`)}`}
                    className="btn btn-primary"
                  >
                    Email {item.buyer_name}
                  </a>
                </div>
              </article>
            ))}
          </div>
          <Pagination
            page={page}
            count={count}
            hasNext={hasNext}
            hasPrev={hasPrev}
            onPageChange={handlePageChange}
          />
        </>
      )}
    </div>
  );
}

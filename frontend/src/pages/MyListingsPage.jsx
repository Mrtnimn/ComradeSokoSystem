import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { getFirstErrorMessage } from '../api/errors';
import { fetchMyListings, markListingSold } from '../api/listings';
import FeatureListingModal from '../components/FeatureListingModal';
import Pagination from '../components/Pagination';
import StateBanner from '../components/StateBanner';
import { useAuth } from '../context/useAuth';
import { useListings } from '../hooks/useListings';
import { formatKes, LIFECYCLE_LABELS, STATUS_LABELS } from '../utils/format';
import './MyListingsPage.css';

export default function MyListingsPage() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const page = Math.max(1, Number(searchParams.get('page') || 1));
  const [actionError, setActionError] = useState('');
  const [busySlug, setBusySlug] = useState('');
  const [featuringListing, setFeaturingListing] = useState(null);

  const { items, count, hasNext, hasPrev, loading, error, reload } = useListings(
    `mine:${page}`,
    { page },
    fetchMyListings,
  );

  async function handleMarkSold(slug) {
    setActionError('');
    setBusySlug(slug);
    try {
      await markListingSold(slug);
      reload();
    } catch (err) {
      setActionError(getFirstErrorMessage(err, 'Could not mark listing as sold.'));
    } finally {
      setBusySlug('');
    }
  }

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
    <div className="container my-listings-page">
      <header className="catalog-header">
        <div>
          <h1 className="catalog-title">My Listings</h1>
          <p className="catalog-subtitle">Manage your active, featured, and sold student listings.</p>
        </div>
        <Link to="/listings/new" className="btn btn-primary">
          Post a listing
        </Link>
      </header>

      {actionError ? (
        <p className="form-error" role="alert">
          {actionError}
        </p>
      ) : null}

      {loading ? (
        <StateBanner variant="loading" title="Loading your listings..." />
      ) : error ? (
        <StateBanner
          variant="error"
          title="Could not load your listings"
          message={error}
          actionLabel="Try again"
          onAction={reload}
        />
      ) : items.length === 0 ? (
        <StateBanner
          variant="empty"
          title="You have not posted any listings yet"
          message="List textbooks, hostel gear, or student services for comrades at your institution."
        />
      ) : (
        <>
          <div className="my-listings-list">
            {items.map((listing) => (
              <article key={listing.id} className="my-listing-row">
                <div className="my-listing-info">
                  <div className="my-listing-badges">
                    <span className={`badge-status badge-status--${listing.status}`}>
                      {STATUS_LABELS[listing.status] || listing.status}
                    </span>
                    {listing.is_featured ? <span className="badge-featured">Featured</span> : null}
                    <span className="badge-stage">
                      {LIFECYCLE_LABELS[listing.lifecycle_stage] || listing.lifecycle_stage}
                    </span>
                  </div>
                  <h2 className="my-listing-title">
                    <Link to={`/listings/${listing.slug}`}>{listing.title}</Link>
                  </h2>
                  <p className="my-listing-meta">
                    {formatKes(listing.price_kes)} · {listing.institution_detail?.name} ·{' '}
                    {listing.pickup_area}
                  </p>
                </div>

                <div className="my-listing-actions">
                  <Link to={`/listings/${listing.slug}/edit`} className="btn btn-secondary">
                    Edit
                  </Link>
                  {listing.status === 'active' ? (
                    <>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={() => setFeaturingListing(listing)}
                      >
                        {listing.is_featured ? 'Extend featured' : 'Feature with M-Pesa'}
                      </button>
                      <button
                        type="button"
                        className="btn btn-primary"
                        disabled={busySlug === listing.slug}
                        onClick={() => handleMarkSold(listing.slug)}
                      >
                        {busySlug === listing.slug ? 'Updating...' : 'Mark as sold'}
                      </button>
                    </>
                  ) : null}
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

      {featuringListing ? (
        <FeatureListingModal
          listing={featuringListing}
          defaultPhone={user?.phone || ''}
          onClose={() => setFeaturingListing(null)}
          onSuccess={reload}
        />
      ) : null}
    </div>
  );
}

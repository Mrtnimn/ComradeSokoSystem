import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getFirstErrorMessage } from '../api/errors';
import { fetchListingBySlug } from '../api/listings';
import InterestSection from '../components/InterestSection';
import StateBanner from '../components/StateBanner';
import { useAuth } from '../context/useAuth';
import {
  CONDITION_LABELS,
  formatDate,
  formatKes,
  getCloudinaryUrl,
  KIND_LABELS,
  LIFECYCLE_LABELS,
  LISTING_TYPE_LABELS,
  STATUS_LABELS,
} from '../utils/format';
import './ListingDetailPage.css';

export default function ListingDetailPage() {
  const { slug } = useParams();
  const { user, isAuthenticated } = useAuth();
  const [listing, setListing] = useState(null);
  const [activeImageIdx, setActiveImageIdx] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadListing = useCallback(() => {
    setLoading(true);
    setError('');
    fetchListingBySlug(slug)
      .then((data) => {
        setListing(data);
        setActiveImageIdx(0);
      })
      .catch((err) => {
        setError(getFirstErrorMessage(err, 'Could not load this listing.'));
      })
      .finally(() => {
        setLoading(false);
      });
  }, [slug]);

  useEffect(() => {
    Promise.resolve().then(() => {
      loadListing();
    });
  }, [loadListing]);

  if (loading) {
    return (
      <div className="container detail-page">
        <StateBanner variant="loading" title="Loading listing..." />
      </div>
    );
  }

  if (error || !listing) {
    return (
      <div className="container detail-page">
        <StateBanner
          variant="error"
          title="Listing unavailable"
          message={error || 'This listing could not be found.'}
          actionLabel="Try again"
          onAction={loadListing}
        />
      </div>
    );
  }

  const images = listing.images || [];
  const mainImage = images[activeImageIdx] || images[0];
  const sellerName =
    `${listing.seller?.first_name || ''} ${listing.seller?.last_name || ''}`.trim() || 'Student Seller';

  return (
    <div className="container detail-page">
      <nav className="detail-breadcrumb" aria-label="Breadcrumb">
        <Link to="/browse">Browse</Link>
        <span aria-hidden="true">/</span>
        <span>{listing.category_detail?.name || 'Listing'}</span>
      </nav>

      <div className="detail-layout">
        <section className="detail-gallery" aria-label="Listing photos">
          <div className="detail-main-media">
            {mainImage ? (
              <img
                src={getCloudinaryUrl(mainImage.image_url, { width: 900, height: 675 })}
                alt={listing.title}
                className="detail-main-img"
              />
            ) : (
              <div className="detail-media-placeholder">No photo uploaded</div>
            )}
          </div>
          {images.length > 1 ? (
            <div className="detail-thumbs">
              {images.map((img, idx) => (
                <button
                  key={img.id || img.image_url}
                  type="button"
                  className={`detail-thumb-btn${idx === activeImageIdx ? ' is-active' : ''}`}
                  onClick={() => setActiveImageIdx(idx)}
                  aria-label={`View photo ${idx + 1}`}
                >
                  <img
                    src={getCloudinaryUrl(img.image_url, { width: 160, height: 120 })}
                    alt=""
                  />
                </button>
              ))}
            </div>
          ) : null}
        </section>

        <section className="detail-info">
          <div className="detail-badges">
            {listing.is_featured ? <span className="badge-featured">Featured</span> : null}
            <span className="badge-stage">
              {LIFECYCLE_LABELS[listing.lifecycle_stage] || listing.lifecycle_stage}
            </span>
            <span className={`badge-status badge-status--${listing.status}`}>
              {STATUS_LABELS[listing.status] || listing.status}
            </span>
          </div>

          <h1 className="detail-title">{listing.title}</h1>
          <p className="detail-price">
            {formatKes(listing.price_kes)}
            {listing.negotiable ? <span className="detail-negotiable"> · Negotiable</span> : null}
          </p>

          <dl className="detail-facts">
            <div>
              <dt>Institution</dt>
              <dd>{listing.institution_detail?.name}</dd>
            </div>
            <div>
              <dt>Pickup area</dt>
              <dd>{listing.pickup_area}</dd>
            </div>
            <div>
              <dt>Category</dt>
              <dd>{listing.category_detail?.name}</dd>
            </div>
            <div>
              <dt>Type</dt>
              <dd>
                {LISTING_TYPE_LABELS[listing.listing_type] || listing.listing_type} ({KIND_LABELS[listing.kind] || listing.kind})
              </dd>
            </div>
            {listing.condition ? (
              <div>
                <dt>Condition</dt>
                <dd>{CONDITION_LABELS[listing.condition] || listing.condition}</dd>
              </div>
            ) : null}
            {listing.available_until ? (
              <div>
                <dt>Available until</dt>
                <dd>{formatDate(listing.available_until)}</dd>
              </div>
            ) : null}
          </dl>

          <div className="detail-description">
            <h2>Description</h2>
            <p>{listing.description}</p>
          </div>

          <div className="detail-seller-card">
            <div>
              <span className="detail-muted">Listed by</span>
              <div className="detail-seller-row">
                <Link to={`/s/${listing.seller?.slug}`} className="detail-seller-name">
                  {sellerName}
                </Link>
                {listing.seller?.is_email_verified ? (
                  <span className="badge-student-email">Student email</span>
                ) : null}
              </div>
            </div>
            <Link to={`/s/${listing.seller?.slug}`} className="btn btn-secondary">
              View seller listings
            </Link>
          </div>

          <InterestSection
            listing={listing}
            user={user}
            isAuthenticated={isAuthenticated}
            onListingUpdated={setListing}
          />
        </section>
      </div>
    </div>
  );
}

import { Link } from 'react-router-dom';
import {
  formatDate,
  formatKes,
  getCloudinaryUrl,
  LIFECYCLE_LABELS,
  LISTING_TYPE_LABELS,
} from '../utils/format';
import './ListingCard.css';

export default function ListingCard({ listing }) {
  const primaryImage = listing.images?.find((img) => img.is_primary) || listing.images?.[0];
  const imageUrl = primaryImage
    ? getCloudinaryUrl(primaryImage.image_url, { width: 600, height: 450 })
    : '';
  const sellerName =
    `${listing.seller?.first_name || ''} ${listing.seller?.last_name || ''}`.trim() || 'Student Seller';

  return (
    <article className="listing-card">
      <Link to={`/listings/${listing.slug}`} className="listing-card-media">
        {imageUrl ? (
          <img
            src={imageUrl}
            alt={listing.title}
            loading="lazy"
            className="listing-card-img"
          />
        ) : (
          <div className="listing-card-placeholder" aria-hidden="true">
            <span>{listing.category_detail?.name || 'Student Listing'}</span>
          </div>
        )}
        <div className="listing-card-badges">
          {listing.is_featured ? <span className="badge-featured">Featured</span> : null}
          <span className="badge-stage">
            {LIFECYCLE_LABELS[listing.lifecycle_stage] || listing.lifecycle_stage}
          </span>
        </div>
      </Link>

      <div className="listing-card-body">
        <div className="listing-card-meta-row">
          <span className="listing-type-tag">
            {LISTING_TYPE_LABELS[listing.listing_type] || listing.listing_type}
          </span>
          {listing.available_until ? (
            <span className="listing-deadline">
              Until {formatDate(listing.available_until)}
            </span>
          ) : null}
        </div>

        <h3 className="listing-card-title">
          <Link to={`/listings/${listing.slug}`}>{listing.title}</Link>
        </h3>

        <p className="listing-card-price">
          {formatKes(listing.price_kes)}
          {listing.negotiable ? <span className="listing-negotiable"> · Negotiable</span> : null}
        </p>

        <p className="listing-card-location">
          {listing.institution_detail?.name || 'Institution'} · {listing.pickup_area}
        </p>

        <div className="listing-card-footer">
          <Link to={`/s/${listing.seller?.slug}`} className="listing-seller-link">
            {sellerName}
          </Link>
          {listing.seller?.is_email_verified ? (
            <span className="badge-student-email">Student email</span>
          ) : null}
        </div>
      </div>
    </article>
  );
}

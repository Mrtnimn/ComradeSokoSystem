import { useCallback, useEffect, useState } from 'react';
import { useParams, useSearchParams } from 'react-router-dom';
import { getFirstErrorMessage } from '../api/errors';
import { fetchSeller } from '../api/listings';
import ListingCard from '../components/ListingCard';
import Pagination from '../components/Pagination';
import StateBanner from '../components/StateBanner';
import { useListings } from '../hooks/useListings';
import { formatDate } from '../utils/format';
import './SellerPage.css';

export default function SellerPage() {
  const { slug } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const page = Math.max(1, Number(searchParams.get('page') || 1));

  const [seller, setSeller] = useState(null);
  const [sellerLoading, setSellerLoading] = useState(true);
  const [sellerError, setSellerError] = useState('');

  const loadSeller = useCallback(() => {
    setSellerLoading(true);
    setSellerError('');
    fetchSeller(slug)
      .then((data) => setSeller(data))
      .catch((err) => setSellerError(getFirstErrorMessage(err, 'Could not load seller profile.')))
      .finally(() => setSellerLoading(false));
  }, [slug]);

  useEffect(() => {
    Promise.resolve().then(() => {
      loadSeller();
    });
  }, [loadSeller]);

  const listingParams = { seller: slug, page };
  const { items, count, hasNext, hasPrev, loading, error, reload } = useListings(
    `seller:${slug}:${page}`,
    listingParams,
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

  if (sellerLoading) {
    return (
      <div className="container seller-page">
        <StateBanner variant="loading" title="Loading seller profile..." />
      </div>
    );
  }

  if (sellerError || !seller) {
    return (
      <div className="container seller-page">
        <StateBanner
          variant="error"
          title="Seller not found"
          message={sellerError || 'This seller profile does not exist.'}
          actionLabel="Try again"
          onAction={loadSeller}
        />
      </div>
    );
  }

  const fullName = `${seller.first_name || ''} ${seller.last_name || ''}`.trim() || 'Student Seller';

  return (
    <div className="container seller-page">
      <header className="seller-header-card">
        <div className="seller-header-top">
          <h1 className="seller-name">{fullName}</h1>
          {seller.is_email_verified ? (
            <span className="badge-student-email">Student email</span>
          ) : null}
        </div>
        <p className="seller-meta">
          {seller.institution?.name || 'Kenyan Institution'} · Member since {formatDate(seller.date_joined)}
        </p>
      </header>

      <section aria-labelledby="seller-listings-heading">
        <h2 id="seller-listings-heading" className="seller-section-heading">
          Active listings ({count})
        </h2>

        {loading ? (
          <StateBanner variant="loading" title="Loading listings..." />
        ) : error ? (
          <StateBanner
            variant="error"
            title="Could not load listings"
            message={error}
            actionLabel="Try again"
            onAction={reload}
          />
        ) : items.length === 0 ? (
          <StateBanner
            variant="empty"
            title="No active listings"
            message="This seller currently has no active listings."
          />
        ) : (
          <>
            <div className="listings-grid">
              {items.map((listing) => (
                <ListingCard key={listing.id} listing={listing} />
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
      </section>
    </div>
  );
}

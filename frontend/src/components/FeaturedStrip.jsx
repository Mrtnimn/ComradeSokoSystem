import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { fetchListings } from '../api/listings';
import ListingCard from './ListingCard';
import './FeaturedStrip.css';

export default function FeaturedStrip() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const trackRef = useRef(null);

  useEffect(() => {
    let active = true;
    fetchListings({ page: 1 })
      .then((data) => {
        if (active) {
          setItems((data?.results || []).slice(0, 6));
        }
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  function scrollByCard(direction) {
    if (!trackRef.current) return;
    trackRef.current.scrollBy({ left: direction * 300, behavior: 'smooth' });
  }

  if (!loading && items.length === 0) {
    return null;
  }

  return (
    <section className="featured-strip" aria-labelledby="featured-strip-heading">
      <div className="featured-strip-header">
        <div>
          <h2 id="featured-strip-heading" className="section-heading">
            Trending among students
          </h2>
          <p className="featured-strip-sub">Featured and latest student listings</p>
        </div>
        <div className="featured-strip-nav">
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            aria-label="Scroll listings left"
            onClick={() => scrollByCard(-1)}
          >
            Prev
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            aria-label="Scroll listings right"
            onClick={() => scrollByCard(1)}
          >
            Next
          </button>
          <Link to="/browse" className="btn btn-primary btn-sm">
            View all
          </Link>
        </div>
      </div>

      {loading ? (
        <p className="featured-strip-loading">Loading student picks...</p>
      ) : (
        <div ref={trackRef} className="featured-strip-track">
          {items.map((listing) => (
            <div key={listing.id} className="featured-strip-item">
              <ListingCard listing={listing} />
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

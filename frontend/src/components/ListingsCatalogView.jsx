import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useListings } from '../hooks/useListings';
import { useCategories, useInstitutions } from '../hooks/useTaxonomy';
import ListingCard from './ListingCard';
import Pagination from './Pagination';
import StateBanner from './StateBanner';
import './ListingsCatalogView.css';

export default function ListingsCatalogView({
  title,
  subtitle,
  fixedLifecycleStage = '',
  showLifecycleFilter = true,
  showAvailableBefore = false,
  defaultOrdering = '',
}) {
  const [searchParams, setSearchParams] = useSearchParams();
  const urlSearch = searchParams.get('search') || '';
  const [searchInput, setSearchInput] = useState(urlSearch);
  const [prevUrlSearch, setPrevUrlSearch] = useState(urlSearch);
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);
  const { institutions } = useInstitutions();
  const { categories } = useCategories();

  if (urlSearch !== prevUrlSearch) {
    setPrevUrlSearch(urlSearch);
    setSearchInput(urlSearch);
  }

  const updateFilter = useCallback(
    (key, value) => {
      const next = new URLSearchParams(searchParams);
      if (value) {
        next.set(key, value);
      } else {
        next.delete(key);
      }
      next.delete('page');
      setSearchParams(next);
    },
    [searchParams, setSearchParams],
  );

  useEffect(() => {
    if (searchInput === urlSearch) {
      return undefined;
    }
    const timerId = setTimeout(() => {
      updateFilter('search', searchInput.trim());
    }, 350);
    return () => clearTimeout(timerId);
  }, [searchInput, urlSearch, updateFilter]);

  const page = Math.max(1, Number(searchParams.get('page') || 1));

  const apiParams = useMemo(() => {
    const next = { page };
    const keys = [
      'search',
      'institution',
      'category',
      'kind',
      'listing_type',
      'min_price',
      'max_price',
      'available_before',
    ];
    keys.forEach((key) => {
      const value = searchParams.get(key);
      if (value) {
        next[key] = value;
      }
    });
    if (fixedLifecycleStage) {
      next.lifecycle_stage = fixedLifecycleStage;
    } else if (searchParams.get('lifecycle_stage')) {
      next.lifecycle_stage = searchParams.get('lifecycle_stage');
    }
    const ordering = searchParams.get('ordering') || defaultOrdering;
    if (ordering) {
      next.ordering = ordering;
    }
    return next;
  }, [searchParams, page, fixedLifecycleStage, defaultOrdering]);

  const paramsKey = JSON.stringify(apiParams);
  const { items, count, hasNext, hasPrev, loading, error, reload } = useListings(
    paramsKey,
    apiParams,
  );

  const secondaryKeys = [
    'institution',
    'category',
    'listing_type',
    'kind',
    ...(showLifecycleFilter ? ['lifecycle_stage'] : []),
    ...(showAvailableBefore ? ['available_before'] : []),
    'min_price',
    'max_price',
    'ordering',
  ];
  const activeSecondaryCount = secondaryKeys.filter((k) => Boolean(searchParams.get(k))).length;

  function clearFilters() {
    setSearchInput('');
    setSearchParams(new URLSearchParams());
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
    <div className="container catalog-page">
      <header className="catalog-header">
        <div>
          <h1 className="catalog-title">{title}</h1>
          <p className="catalog-subtitle">{subtitle}</p>
        </div>
        <Link to="/listings/new" className="btn btn-primary">
          Post a listing
        </Link>
      </header>

      <section className="catalog-filters" aria-label="Filter listings">
        <div className="filter-top-row">
          <div className="filter-field filter-field--search">
            <label htmlFor="filter-search">Search</label>
            <input
              id="filter-search"
              type="search"
              placeholder="Mattress, kettle, textbook, Juja..."
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
            />
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm filter-mobile-toggle"
            aria-expanded={mobileFiltersOpen}
            aria-controls="catalog-secondary-filters"
            onClick={() => setMobileFiltersOpen((prev) => !prev)}
          >
            {mobileFiltersOpen
              ? 'Hide filters'
              : activeSecondaryCount > 0
                ? `Filters (${activeSecondaryCount})`
                : 'Filters'}
          </button>
        </div>

        <div
          id="catalog-secondary-filters"
          className={`filter-grid filter-secondary-grid ${mobileFiltersOpen ? 'is-open' : ''}`}
        >

          <div className="filter-field">
            <label htmlFor="filter-institution">Institution</label>
            <select
              id="filter-institution"
              value={searchParams.get('institution') || ''}
              onChange={(e) => updateFilter('institution', e.target.value)}
            >
              <option value="">All institutions</option>
              {institutions.map((inst) => (
                <option key={inst.id} value={String(inst.id)}>
                  {inst.name}
                </option>
              ))}
            </select>
          </div>

          <div className="filter-field">
            <label htmlFor="filter-category">Category</label>
            <select
              id="filter-category"
              value={searchParams.get('category') || ''}
              onChange={(e) => updateFilter('category', e.target.value)}
            >
              <option value="">All categories</option>
              {categories.map((cat) => (
                <option key={cat.id} value={String(cat.id)}>
                  {cat.name}
                </option>
              ))}
            </select>
          </div>

          <div className="filter-field">
            <label htmlFor="filter-type">Type</label>
            <select
              id="filter-type"
              value={searchParams.get('listing_type') || ''}
              onChange={(e) => updateFilter('listing_type', e.target.value)}
            >
              <option value="">All types</option>
              <option value="for_sale">For Sale</option>
              <option value="swap">Swap</option>
              <option value="wanted">Wanted</option>
            </select>
          </div>

          <div className="filter-field">
            <label htmlFor="filter-kind">Kind</label>
            <select
              id="filter-kind"
              value={searchParams.get('kind') || ''}
              onChange={(e) => updateFilter('kind', e.target.value)}
            >
              <option value="">Goods &amp; Services</option>
              <option value="goods">Goods</option>
              <option value="service">Service</option>
            </select>
          </div>

          {showLifecycleFilter ? (
            <div className="filter-field">
              <label htmlFor="filter-stage">Student stage</label>
              <select
                id="filter-stage"
                value={searchParams.get('lifecycle_stage') || ''}
                onChange={(e) => updateFilter('lifecycle_stage', e.target.value)}
              >
                <option value="">All stages</option>
                <option value="fresher_essentials">Fresher Essentials</option>
                <option value="mid_stay">Mid-Stay</option>
                <option value="leaving_clearance">Leaving Clearance</option>
              </select>
            </div>
          ) : null}

          {showAvailableBefore ? (
            <div className="filter-field">
              <label htmlFor="filter-before">Available before</label>
              <input
                id="filter-before"
                type="date"
                value={searchParams.get('available_before') || ''}
                onChange={(e) => updateFilter('available_before', e.target.value)}
              />
            </div>
          ) : null}

          <div className="filter-field">
            <label htmlFor="filter-min-price">Min price (KES)</label>
            <input
              id="filter-min-price"
              type="number"
              min="0"
              placeholder="0"
              value={searchParams.get('min_price') || ''}
              onChange={(e) => updateFilter('min_price', e.target.value)}
            />
          </div>

          <div className="filter-field">
            <label htmlFor="filter-max-price">Max price (KES)</label>
            <input
              id="filter-max-price"
              type="number"
              min="0"
              placeholder="50000"
              value={searchParams.get('max_price') || ''}
              onChange={(e) => updateFilter('max_price', e.target.value)}
            />
          </div>

          <div className="filter-field">
            <label htmlFor="filter-ordering">Sort by</label>
            <select
              id="filter-ordering"
              value={searchParams.get('ordering') || defaultOrdering}
              onChange={(e) => updateFilter('ordering', e.target.value)}
            >
              <option value="">Featured &amp; newest</option>
              <option value="price_kes">Price: Low to high</option>
              <option value="-price_kes">Price: High to low</option>
              <option value="available_until">Soonest move-out</option>
            </select>
          </div>
        </div>

        <div className="filter-actions">
          <span className="filter-count">
            {loading ? 'Loading listings...' : `${count} listing${count === 1 ? '' : 's'} found`}
          </span>
          <button type="button" className="btn btn-secondary" onClick={clearFilters}>
            Reset filters
          </button>
        </div>
      </section>

      {loading ? (
        <StateBanner variant="loading" title="Loading listings..." message="Fetching student listings." />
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
          title="No matching listings"
          message="Try clearing a filter or broadening your search across institutions."
          actionLabel="Reset filters"
          onAction={clearFilters}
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
    </div>
  );
}

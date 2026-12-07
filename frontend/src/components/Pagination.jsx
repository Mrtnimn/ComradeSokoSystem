import './Pagination.css';

const PAGE_SIZE = 12;

export default function Pagination({ page, count, hasNext, hasPrev, onPageChange }) {
  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE));

  if (count <= PAGE_SIZE && !hasNext && !hasPrev) {
    return null;
  }

  return (
    <nav className="pagination" aria-label="Pagination">
      <button
        type="button"
        className="btn btn-secondary"
        disabled={!hasPrev || page <= 1}
        onClick={() => onPageChange(page - 1)}
      >
        Previous
      </button>
      <span className="pagination-info">
        Page {page} of {totalPages} ({count} total)
      </span>
      <button
        type="button"
        className="btn btn-secondary"
        disabled={!hasNext}
        onClick={() => onPageChange(page + 1)}
      >
        Next
      </button>
    </nav>
  );
}

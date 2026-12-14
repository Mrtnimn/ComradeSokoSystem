import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { getFirstErrorMessage } from '../api/errors';
import { createInterest } from '../api/interests';
import { markListingSold, reportListing } from '../api/listings';
import { REPORT_REASONS } from '../utils/format';

export default function InterestSection({ listing, user, isAuthenticated, onListingUpdated }) {
  const location = useLocation();
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [interestError, setInterestError] = useState('');
  const [interestResult, setInterestResult] = useState(null);

  const [markingSold, setMarkingSold] = useState(false);
  const [ownerError, setOwnerError] = useState('');

  const [reportOpen, setReportOpen] = useState(false);
  const [reportReason, setReportReason] = useState('spam');
  const [reportDetails, setReportDetails] = useState('');
  const [reportSubmitting, setReportSubmitting] = useState(false);
  const [reportError, setReportError] = useState('');
  const [reportDone, setReportDone] = useState(false);

  const isOwner = Boolean(isAuthenticated && user?.slug && user.slug === listing.seller?.slug);

  async function handleInterestSubmit(event) {
    event.preventDefault();
    setInterestError('');
    setSubmitting(true);
    try {
      const data = await createInterest({ listing: listing.id, message });
      setInterestResult(data);
    } catch (err) {
      setInterestError(getFirstErrorMessage(err, 'Could not send your interest.'));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleMarkSold() {
    setOwnerError('');
    setMarkingSold(true);
    try {
      const updated = await markListingSold(listing.slug);
      onListingUpdated(updated);
    } catch (err) {
      setOwnerError(getFirstErrorMessage(err, 'Could not mark listing as sold.'));
    } finally {
      setMarkingSold(false);
    }
  }

  async function handleReportSubmit(event) {
    event.preventDefault();
    setReportError('');
    setReportSubmitting(true);
    try {
      await reportListing(listing.slug, { reason: reportReason, details: reportDetails });
      setReportDone(true);
      setReportOpen(false);
    } catch (err) {
      setReportError(getFirstErrorMessage(err, 'Could not submit report.'));
    } finally {
      setReportSubmitting(false);
    }
  }

  if (!isAuthenticated) {
    return (
      <div className="detail-action-card">
        <h2>Interested in this listing?</h2>
        <p className="detail-muted">
          Log in with your student account to notify the seller and get their WhatsApp contact link.
        </p>
        <Link to="/login" state={{ from: location }} className="btn btn-primary">
          Log in to contact seller
        </Link>
      </div>
    );
  }

  if (isOwner) {
    return (
      <div className="detail-action-card">
        <h2>Manage your listing</h2>
        {ownerError ? <p className="form-error" role="alert">{ownerError}</p> : null}
        <div className="detail-owner-actions">
          <Link to={`/listings/${listing.slug}/edit`} className="btn btn-secondary">
            Edit listing
          </Link>
          {listing.status === 'active' ? (
            <button
              type="button"
              className="btn btn-primary"
              disabled={markingSold}
              onClick={handleMarkSold}
            >
              {markingSold ? 'Updating...' : 'Mark as sold'}
            </button>
          ) : null}
        </div>
      </div>
    );
  }

  return (
    <div className="detail-action-card">
      <h2>Contact seller</h2>
      {listing.status !== 'active' ? (
        <p className="detail-muted">This listing is marked as {listing.status} and is no longer active.</p>
      ) : interestResult ? (
        <div className="interest-success" role="status">
          <p>
            <strong>Interest sent.</strong> The seller has been notified by email.
          </p>
          {interestResult.whatsapp_url?.startsWith('https://wa.me/') ? (
            <a
              href={interestResult.whatsapp_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-primary"
            >
              Message seller on WhatsApp
            </a>
          ) : (
            <p className="detail-muted">
              The seller has not added a WhatsApp number yet, so they will reply to your email.
            </p>
          )}
        </div>
      ) : (
        <form onSubmit={handleInterestSubmit} className="interest-form">
          {interestError ? <p className="form-error" role="alert">{interestError}</p> : null}
          <div className="filter-field">
            <label htmlFor="interest-message">Message to seller (optional)</label>
            <textarea
              id="interest-message"
              rows={3}
              placeholder="Hi, is this still available? Can we meet near the main gate?"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
            />
            <p className="detail-muted">
              Your name and email are shared with the seller.
            </p>
          </div>
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? 'Sending...' : "I'm interested"}
          </button>
        </form>
      )}

      <div className="report-block">
        {reportDone ? (
          <p className="detail-muted" role="status">
            Thanks — your report has been submitted for moderation.
          </p>
        ) : (
          <button
            type="button"
            className="report-toggle-btn"
            onClick={() => setReportOpen((prev) => !prev)}
          >
            {reportOpen ? 'Cancel report' : 'Report this listing'}
          </button>
        )}

        {reportOpen ? (
          <form onSubmit={handleReportSubmit} className="report-form">
            {reportError ? <p className="form-error" role="alert">{reportError}</p> : null}
            <div className="filter-field">
              <label htmlFor="report-reason">Reason</label>
              <select
                id="report-reason"
                value={reportReason}
                onChange={(e) => setReportReason(e.target.value)}
              >
                {REPORT_REASONS.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="filter-field">
              <label htmlFor="report-details">Details (optional)</label>
              <textarea
                id="report-details"
                rows={2}
                value={reportDetails}
                onChange={(e) => setReportDetails(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-secondary" disabled={reportSubmitting}>
              {reportSubmitting ? 'Submitting...' : 'Submit report'}
            </button>
          </form>
        ) : null}
      </div>
    </div>
  );
}

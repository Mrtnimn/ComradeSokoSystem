import { useEffect, useState } from 'react';
import { getErrorMessages } from '../api/errors';
import {
  fetchFeaturedConfig,
  fetchPaymentStatus,
  initiateFeaturedPayment,
} from '../api/payments';
import PaymentStatusBox from './PaymentStatusBox';
import './FeatureListingModal.css';

export default function FeatureListingModal({ listing, defaultPhone = '', onClose, onSuccess }) {
  const [config, setConfig] = useState({ featured_price_kes: 20, featured_days: 7 });
  const [phone, setPhone] = useState(defaultPhone);
  const [submitting, setSubmitting] = useState(false);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState('');
  const [payment, setPayment] = useState(null);
  const [cooldown, setCooldown] = useState(0);

  useEffect(() => {
    let active = true;
    fetchFeaturedConfig()
      .then((data) => {
        if (active && data?.featured_price_kes) {
          setConfig(data);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (cooldown <= 0) return undefined;
    const id = setTimeout(() => setCooldown((c) => c - 1), 1000);
    return () => clearTimeout(id);
  }, [cooldown]);

  const paymentId = payment?.id;
  const paymentStatus = payment?.status;

  useEffect(() => {
    if (!paymentId || paymentStatus !== 'pending') return undefined;
    const id = setInterval(async () => {
      try {
        const updated = await fetchPaymentStatus(paymentId);
        setPayment(updated);
        if (updated.status === 'paid') {
          onSuccess();
        }
      } catch {
        // Keep polling gently on transient network errors.
      }
    }, 5000);
    return () => clearInterval(id);
  }, [paymentId, paymentStatus, onSuccess]);

  async function handleSubmit(event) {
    event.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const created = await initiateFeaturedPayment({ listing_slug: listing.slug, phone });
      setPayment(created);
      setCooldown(60);
    } catch (err) {
      setError(getErrorMessages(err, 'Could not start M-Pesa payment.')[0]);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCheckStatus() {
    if (!payment) return;
    setError('');
    setChecking(true);
    try {
      const updated = await fetchPaymentStatus(payment.id, { reconcile: true });
      setPayment(updated);
      if (updated.status === 'paid') {
        onSuccess();
      }
    } catch (err) {
      setError(getErrorMessages(err, 'Could not check payment status.')[0]);
    } finally {
      setChecking(false);
    }
  }

  const showForm = !payment || (payment.status !== 'paid' && payment.status !== 'pending');

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="feature-modal-title">
      <div className="feature-modal">
        <div className="feature-modal-header">
          <h2 id="feature-modal-title" className="feature-modal-title">
            Feature listing with M-Pesa
          </h2>
          <button type="button" className="btn btn-secondary btn-sm" onClick={onClose}>
            Close
          </button>
        </div>

        <p className="feature-modal-summary">
          Promote <strong>{listing.title}</strong> at the top of browse results for{' '}
          <strong>{config.featured_days} days</strong> for{' '}
          <strong>KES {config.featured_price_kes}</strong> (sandbox).
        </p>

        {error ? (
          <p className="form-error" role="alert">
            {error}
          </p>
        ) : null}

        <PaymentStatusBox
          payment={payment}
          checking={checking}
          onCheckStatus={handleCheckStatus}
          onClose={onClose}
        />

        {showForm ? (
          <form onSubmit={handleSubmit} className="feature-modal-form">
            <label htmlFor="mpesa-phone" className="form-label">
              M-Pesa phone number
            </label>
            <input
              id="mpesa-phone"
              type="tel"
              className="form-input"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="0712345678"
              required
            />
            <div className="feature-modal-actions">
              <button
                type="submit"
                className="btn btn-primary"
                disabled={submitting || cooldown > 0}
              >
                {submitting
                  ? 'Sending prompt...'
                  : cooldown > 0
                    ? `Wait ${cooldown}s before retrying`
                    : `Send M-Pesa prompt (KES ${config.featured_price_kes})`}
              </button>
            </div>
          </form>
        ) : null}
      </div>
    </div>
  );
}

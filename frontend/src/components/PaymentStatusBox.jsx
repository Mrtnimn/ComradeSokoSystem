function formatPaymentFailureMessage(status, rawDesc) {
  if (status === 'expired') {
    return 'The M-Pesa prompt expired before it was completed. Send a new prompt to try again.';
  }
  const normalized = (rawDesc || '').toLowerCase();
  if (normalized.includes('timeout') || normalized.includes('cannot be reached')) {
    return "We couldn't reach your phone for the M-Pesa prompt. Make sure your line is on, unlocked, and has network, then try again.";
  }
  if (normalized.includes('cancel')) {
    return 'You cancelled the M-Pesa prompt on your phone. Try again whenever you are ready.';
  }
  if (normalized.includes('insufficient') || normalized.includes('balance')) {
    return "Your M-Pesa balance wasn't enough to complete this payment.";
  }
  if (normalized.includes('pin')) {
    return 'The M-Pesa PIN entered was incorrect. Please try again.';
  }
  return 'The M-Pesa payment did not go through. Please try again.';
}

export default function PaymentStatusBox({ payment, checking, onCheckStatus, onClose }) {
  if (!payment) return null;

  return (
    <div className={`payment-status-box payment-status-box--${payment.status}`}>
      {payment.status === 'pending' ? (
        <>
          <p>
            <strong>Prompt sent to {payment.phone}.</strong> Check your phone and enter your
            M-Pesa PIN to pay KES {payment.amount_kes}.
          </p>
          <p className="field-hint">
            Didn&apos;t see the pop-up? Tap Check payment status or wait a few seconds.
          </p>
          <div className="feature-modal-actions">
            <button
              type="button"
              className="btn btn-secondary"
              disabled={checking}
              onClick={onCheckStatus}
            >
              {checking ? 'Checking...' : 'Check payment status'}
            </button>
          </div>
        </>
      ) : payment.status === 'paid' ? (
        <>
          <p>
            <strong>Payment confirmed!</strong> Receipt: {payment.mpesa_receipt_number || 'Recorded'}.
            Your listing is now featured.
          </p>
          <div className="feature-modal-actions">
            <button type="button" className="btn btn-primary" onClick={onClose}>
              Done
            </button>
          </div>
        </>
      ) : (
        <p>
          <strong>Payment not completed.</strong>{' '}
          {formatPaymentFailureMessage(payment.status, payment.result_desc)}
        </p>
      )}
    </div>
  );
}

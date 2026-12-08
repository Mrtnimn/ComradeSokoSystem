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
          <strong>Payment {payment.status}.</strong> {payment.result_desc || 'Please try again.'}
        </p>
      )}
    </div>
  );
}

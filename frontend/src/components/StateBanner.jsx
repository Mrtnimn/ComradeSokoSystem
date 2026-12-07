import './StateBanner.css';

export default function StateBanner({
  variant = 'empty',
  title,
  message,
  actionLabel,
  onAction,
}) {
  return (
    <div
      className={`state-banner state-banner--${variant}`}
      role={variant === 'error' ? 'alert' : 'status'}
    >
      {title ? <h2 className="state-banner-title">{title}</h2> : null}
      {message ? <p className="state-banner-message">{message}</p> : null}
      {actionLabel && onAction ? (
        <button type="button" className="btn btn-secondary" onClick={onAction}>
          {actionLabel}
        </button>
      ) : null}
    </div>
  );
}

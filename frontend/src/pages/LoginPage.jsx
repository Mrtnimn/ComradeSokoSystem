import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { getErrorMessages } from '../api/errors';
import { useAuth } from '../context/useAuth';
import './AuthForms.css';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState({ general: [], fields: {} });

  const fromState = location.state?.from;
  const redirectTarget = fromState
    ? `${fromState.pathname || '/'}${fromState.search || ''}${fromState.hash || ''}`
    : '/';

  async function handleSubmit(event) {
    event.preventDefault();
    setSubmitting(true);
    setErrors({ general: [], fields: {} });

    try {
      await login({ email: email.trim(), password });
      navigate(redirectTarget, { replace: true });
    } catch (error) {
      if (error?.response?.status === 401) {
        setErrors({
          general: ['Incorrect email or password.'],
          fields: {},
        });
      } else {
        setErrors(getErrorMessages(error));
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="container auth-page">
      <div className="auth-card">
        <h1 className="auth-title">Log in to ComradeSoko</h1>
        <p className="auth-subtitle">Use your student or personal email to manage listings.</p>

        <form className="form-stack" onSubmit={handleSubmit} noValidate>
          {errors.general.length > 0 && (
            <div className="alert-error" role="alert">
              <strong>Error:</strong>
              <ul>
                {errors.general.map((msg) => (
                  <li key={msg}>{msg}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="field-group">
            <label htmlFor="login-email" className="field-label">
              Email address
            </label>
            <input
              id="login-email"
              name="email"
              type="email"
              autoComplete="email"
              required
              className="field-input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              aria-invalid={Boolean(errors.fields.email)}
            />
            {errors.fields.email && (
              <ul className="field-error-list" role="alert">
                {errors.fields.email.map((msg) => (
                  <li key={msg}>Error: {msg}</li>
                ))}
              </ul>
            )}
          </div>

          <div className="field-group">
            <label htmlFor="login-password" className="field-label">
              Password
            </label>
            <div className="password-wrapper">
              <input
                id="login-password"
                name="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                required
                className="field-input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                aria-invalid={Boolean(errors.fields.password)}
              />
              <button
                type="button"
                className="password-toggle"
                aria-pressed={showPassword}
                onClick={() => setShowPassword((prev) => !prev)}
              >
                {showPassword ? 'Hide' : 'Show'}
              </button>
            </div>
            {errors.fields.password && (
              <ul className="field-error-list" role="alert">
                {errors.fields.password.map((msg) => (
                  <li key={msg}>Error: {msg}</li>
                ))}
              </ul>
            )}
          </div>

          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? 'Logging in…' : 'Log in'}
          </button>
        </form>

        <p className="auth-footer-link">
          New to ComradeSoko?{' '}
          <Link to="/register" state={location.state}>
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}

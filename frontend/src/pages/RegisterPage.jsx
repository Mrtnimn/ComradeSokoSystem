import { useEffect, useMemo, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { fetchInstitutions } from '../api/auth';
import { getErrorMessages } from '../api/errors';
import { useAuth } from '../context/useAuth';
import './AuthForms.css';

const INSTITUTION_GROUPS = [
  { type: 'university', label: 'University' },
  { type: 'college', label: 'College' },
  { type: 'tvet', label: 'TVET' },
  { type: 'polytechnic', label: 'Polytechnic' },
];

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [phone, setPhone] = useState('');
  const [institution, setInstitution] = useState('');

  const [institutions, setInstitutions] = useState([]);
  const [loadingInstitutions, setLoadingInstitutions] = useState(true);
  const [institutionsError, setInstitutionsError] = useState('');

  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState({ general: [], fields: {} });

  const fromState = location.state?.from;
  const redirectTarget = fromState
    ? `${fromState.pathname || '/'}${fromState.search || ''}${fromState.hash || ''}`
    : '/';

  useEffect(() => {
    let isActive = true;
    fetchInstitutions()
      .then((list) => {
        if (isActive) {
          setInstitutions(list);
          setInstitutionsError('');
          setLoadingInstitutions(false);
        }
      })
      .catch((error) => {
        if (isActive) {
          const parsed = getErrorMessages(error);
          setInstitutionsError(parsed.general[0] || 'Could not load institutions.');
          setLoadingInstitutions(false);
        }
      });

    return () => {
      isActive = false;
    };
  }, []);

  const groupedInstitutions = useMemo(() => {
    const knownTypes = new Set(INSTITUTION_GROUPS.map((g) => g.type));
    const groups = INSTITUTION_GROUPS.map((group) => ({
      ...group,
      items: institutions.filter((inst) => inst.institution_type === group.type),
    }));
    const otherItems = institutions.filter((inst) => !knownTypes.has(inst.institution_type));
    if (otherItems.length > 0) {
      groups.push({ type: 'other', label: 'Other', items: otherItems });
    }
    return groups.filter((g) => g.items.length > 0);
  }, [institutions]);

  async function handleSubmit(event) {
    event.preventDefault();
    setSubmitting(true);
    setErrors({ general: [], fields: {} });

    const payload = {
      email: email.trim(),
      password,
      first_name: firstName.trim(),
      last_name: lastName.trim(),
      phone: phone.trim(),
      institution: institution ? Number(institution) : null,
    };

    try {
      await register(payload);
      navigate(redirectTarget, { replace: true });
    } catch (error) {
      setErrors(getErrorMessages(error));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="container auth-page">
      <div className="auth-card">
        <h1 className="auth-title">Create your account</h1>
        <p className="auth-subtitle">
          Join Kenya&apos;s student marketplace. Accounts using a <code>.ac.ke</code> address get a{' '}
          <span className="badge-student-email">Student email</span> badge.
        </p>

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
            <label htmlFor="reg-email" className="field-label">
              Email address *
            </label>
            <input
              id="reg-email"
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
            <label htmlFor="reg-password" className="field-label">
              Password *
            </label>
            <div className="password-wrapper">
              <input
                id="reg-password"
                name="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="new-password"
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
            <p className="field-hint">
              Use at least 8 characters, mixing letters and numbers (avoid common passwords).
            </p>
            {errors.fields.password && (
              <ul className="field-error-list" role="alert">
                {errors.fields.password.map((msg) => (
                  <li key={msg}>Error: {msg}</li>
                ))}
              </ul>
            )}
          </div>

          <div className="form-row-two">
            <div className="field-group">
              <label htmlFor="reg-first-name" className="field-label">
                First name (optional)
              </label>
              <input
                id="reg-first-name"
                name="first_name"
                type="text"
                autoComplete="given-name"
                className="field-input"
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                aria-invalid={Boolean(errors.fields.first_name)}
              />
              {errors.fields.first_name && (
                <ul className="field-error-list" role="alert">
                  {errors.fields.first_name.map((msg) => (
                    <li key={msg}>Error: {msg}</li>
                  ))}
                </ul>
              )}
            </div>

            <div className="field-group">
              <label htmlFor="reg-last-name" className="field-label">
                Last name (optional)
              </label>
              <input
                id="reg-last-name"
                name="last_name"
                type="text"
                autoComplete="family-name"
                className="field-input"
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                aria-invalid={Boolean(errors.fields.last_name)}
              />
              {errors.fields.last_name && (
                <ul className="field-error-list" role="alert">
                  {errors.fields.last_name.map((msg) => (
                    <li key={msg}>Error: {msg}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <div className="field-group">
            <label htmlFor="reg-phone" className="field-label">
              Phone number (optional)
            </label>
            <input
              id="reg-phone"
              name="phone"
              type="tel"
              autoComplete="tel"
              placeholder="e.g. 0712 345 678"
              className="field-input"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              aria-invalid={Boolean(errors.fields.phone)}
            />
            <p className="field-hint">
              Optional now — your phone number is shared with students who express interest when
              you post a listing.
            </p>
            {errors.fields.phone && (
              <ul className="field-error-list" role="alert">
                {errors.fields.phone.map((msg) => (
                  <li key={msg}>Error: {msg}</li>
                ))}
              </ul>
            )}
          </div>

          <div className="field-group">
            <label htmlFor="reg-institution" className="field-label">
              Institution (optional — University, College, TVET, or Polytechnic)
            </label>
            <select
              id="reg-institution"
              name="institution"
              className="field-select"
              value={institution}
              disabled={loadingInstitutions}
              onChange={(e) => setInstitution(e.target.value)}
              aria-invalid={Boolean(errors.fields.institution)}
            >
              <option value="">
                {loadingInstitutions ? 'Loading institutions…' : "My institution isn't listed"}
              </option>
              {groupedInstitutions.map((group) => (
                <optgroup key={group.type} label={group.label}>
                  {group.items.map((inst) => (
                    <option key={inst.id} value={inst.id}>
                      {inst.name} ({inst.town})
                    </option>
                  ))}
                </optgroup>
              ))}
            </select>
            {institutionsError && (
              <p className="field-error-list" role="alert">
                Error: {institutionsError}
              </p>
            )}
            {errors.fields.institution && (
              <ul className="field-error-list" role="alert">
                {errors.fields.institution.map((msg) => (
                  <li key={msg}>Error: {msg}</li>
                ))}
              </ul>
            )}
          </div>

          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? 'Creating account…' : 'Create account'}
          </button>
        </form>

        <p className="auth-footer-link">
          Already have an account?{' '}
          <Link to="/login" state={location.state}>
            Log in
          </Link>
        </p>
      </div>
    </div>
  );
}

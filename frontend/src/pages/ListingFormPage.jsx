import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { flattenErrorMessages, getFirstErrorMessage } from '../api/errors';
import { createListing, fetchListingBySlug, updateListing } from '../api/listings';
import ListingImageUploader from '../components/ListingImageUploader';
import StateBanner from '../components/StateBanner';
import { useAuth } from '../context/useAuth';
import { useCategories, useInstitutions } from '../hooks/useTaxonomy';
import './ListingFormPage.css';

const INITIAL_FORM = {
  title: '',
  category: '',
  institution: '',
  kind: 'goods',
  listing_type: 'for_sale',
  lifecycle_stage: 'mid_stay',
  available_until: '',
  price_kes: '',
  negotiable: true,
  condition: 'good',
  pickup_area: '',
  description: '',
};

export default function ListingFormPage() {
  const { slug } = useParams();
  const isEdit = Boolean(slug);
  const navigate = useNavigate();
  const { user, updateProfile } = useAuth();
  const { institutions } = useInstitutions();
  const { categories } = useCategories();

  const [form, setForm] = useState(() => ({
    ...INITIAL_FORM,
    institution: user?.institution ? String(user.institution) : '',
  }));
  const [imageUrls, setImageUrls] = useState([]);
  const [phone, setPhone] = useState(user?.phone || '');
  const [loadingInitial, setLoadingInitial] = useState(isEdit);
  const [loadError, setLoadError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [formErrors, setFormErrors] = useState([]);

  const needsPhone = !user?.phone;

  useEffect(() => {
    if (!isEdit) {
      return;
    }
    let active = true;
    fetchListingBySlug(slug)
      .then((data) => {
        if (!active) {
          return;
        }
        if (user?.slug && data.seller?.slug !== user.slug) {
          setLoadError('You can only edit your own listings.');
          return;
        }
        setForm({
          title: data.title || '',
          category: data.category ? String(data.category) : '',
          institution: data.institution ? String(data.institution) : '',
          kind: data.kind || 'goods',
          listing_type: data.listing_type || 'for_sale',
          lifecycle_stage: data.lifecycle_stage || 'mid_stay',
          available_until: data.available_until || '',
          price_kes: data.price_kes !== undefined ? String(data.price_kes) : '',
          negotiable: Boolean(data.negotiable),
          condition: data.condition || '',
          pickup_area: data.pickup_area || '',
          description: data.description || '',
        });
        setImageUrls((data.images || []).map((img) => img.image_url));
      })
      .catch((err) => {
        if (active) {
          setLoadError(getFirstErrorMessage(err, 'Could not load listing for editing.'));
        }
      })
      .finally(() => {
        if (active) {
          setLoadingInitial(false);
        }
      });

    return () => {
      active = false;
    };
  }, [isEdit, slug, user?.slug]);

  function handleChange(field, value) {
    setForm((prev) => ({
      ...prev,
      [field]: value,
      ...(field === 'kind' && value === 'service' ? { condition: '' } : {}),
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormErrors([]);

    if (needsPhone && !phone.trim()) {
      setFormErrors(['Add your Kenyan WhatsApp / M-Pesa phone number before posting.']);
      return;
    }

    setSubmitting(true);
    try {
      if (needsPhone) {
        await updateProfile({ phone: phone.trim() });
      }

      const payload = {
        ...form,
        category: Number(form.category),
        institution: form.institution ? Number(form.institution) : undefined,
        price_kes: Number(form.price_kes),
        available_until: form.available_until || null,
        image_urls: imageUrls,
      };

      const saved = isEdit
        ? await updateListing(slug, payload)
        : await createListing(payload);

      navigate(`/listings/${saved.slug}`, { replace: true });
    } catch (err) {
      setFormErrors(flattenErrorMessages(err, 'Could not save listing. Check the fields below.'));
    } finally {
      setSubmitting(false);
    }
  }

  if (loadingInitial) {
    return (
      <div className="container listing-form-page">
        <StateBanner variant="loading" title="Loading listing..." />
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="container listing-form-page">
        <StateBanner variant="error" title="Cannot edit listing" message={loadError} />
      </div>
    );
  }

  return (
    <div className="container listing-form-page">
      <div className="listing-form-card">
        <h1>{isEdit ? 'Edit Listing' : 'Post a Listing'}</h1>
        <p className="listing-form-lead">
          {isEdit
            ? 'Update your item details, price, or photos.'
            : 'Share goods or student services with comrades at your institution.'}
        </p>

        {formErrors.length > 0 ? (
          <div className="form-error-list" role="alert">
            {formErrors.map((msg) => (
              <p key={msg}>{msg}</p>
            ))}
          </div>
        ) : null}

        <form onSubmit={handleSubmit} className="listing-form">
          {needsPhone ? (
            <div className="phone-callout">
              <label htmlFor="seller-phone">WhatsApp / M-Pesa phone number *</label>
              <input
                id="seller-phone"
                type="tel"
                required
                placeholder="0712345678 or 254712345678"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
              />
              <p className="field-hint">
                Your phone number is shared with students who express interest. It is never shown publicly.
              </p>
            </div>
          ) : null}

          <div className="form-field">
            <label htmlFor="listing-title">Title *</label>
            <input
              id="listing-title"
              type="text"
              required
              maxLength={200}
              placeholder="e.g. 4x6 High-Density Hostel Mattress"
              value={form.title}
              onChange={(e) => handleChange('title', e.target.value)}
            />
          </div>

          <div className="form-row-2">
            <div className="form-field">
              <label htmlFor="listing-category">Category *</label>
              <select
                id="listing-category"
                required
                value={form.category}
                onChange={(e) => handleChange('category', e.target.value)}
              >
                <option value="">Select category</option>
                {categories.map((cat) => (
                  <option key={cat.id} value={String(cat.id)}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="listing-institution">Institution *</label>
              <select
                id="listing-institution"
                required
                value={form.institution}
                onChange={(e) => handleChange('institution', e.target.value)}
              >
                <option value="">Select institution</option>
                {institutions.map((inst) => (
                  <option key={inst.id} value={String(inst.id)}>
                    {inst.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="form-row-3">
            <div className="form-field">
              <label htmlFor="listing-kind">Kind</label>
              <select
                id="listing-kind"
                value={form.kind}
                onChange={(e) => handleChange('kind', e.target.value)}
              >
                <option value="goods">Goods</option>
                <option value="service">Service</option>
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="listing-type">Listing type</label>
              <select
                id="listing-type"
                value={form.listing_type}
                onChange={(e) => handleChange('listing_type', e.target.value)}
              >
                <option value="for_sale">For Sale</option>
                <option value="swap">Swap</option>
                <option value="wanted">Wanted</option>
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="listing-stage">Student stage</label>
              <select
                id="listing-stage"
                value={form.lifecycle_stage}
                onChange={(e) => handleChange('lifecycle_stage', e.target.value)}
              >
                <option value="fresher_essentials">Fresher Essentials</option>
                <option value="mid_stay">Mid-Stay</option>
                <option value="leaving_clearance">Leaving Clearance</option>
              </select>
            </div>
          </div>

          <div className="form-row-3">
            <div className="form-field">
              <label htmlFor="listing-price">Price (KES) *</label>
              <input
                id="listing-price"
                type="number"
                min="0"
                required
                value={form.price_kes}
                onChange={(e) => handleChange('price_kes', e.target.value)}
              />
            </div>

            {form.kind !== 'service' ? (
              <div className="form-field">
                <label htmlFor="listing-condition">Condition</label>
                <select
                  id="listing-condition"
                  value={form.condition}
                  onChange={(e) => handleChange('condition', e.target.value)}
                >
                  <option value="">Not specified</option>
                  <option value="new">New</option>
                  <option value="like_new">Like New</option>
                  <option value="good">Good</option>
                  <option value="fair">Fair</option>
                </select>
              </div>
            ) : null}

            <div className="form-field">
              <label htmlFor="listing-until">Available until (move-out date)</label>
              <input
                id="listing-until"
                type="date"
                value={form.available_until}
                onChange={(e) => handleChange('available_until', e.target.value)}
              />
            </div>
          </div>

          <div className="form-field">
            <label htmlFor="listing-pickup">Pickup area *</label>
            <input
              id="listing-pickup"
              type="text"
              required
              maxLength={160}
              placeholder="e.g. Gate C, Mamlaka Hostel, or Juja Stage"
              value={form.pickup_area}
              onChange={(e) => handleChange('pickup_area', e.target.value)}
            />
          </div>

          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={form.negotiable}
              onChange={(e) => handleChange('negotiable', e.target.checked)}
            />
            <span>Price is negotiable</span>
          </label>

          <div className="form-field">
            <label htmlFor="listing-description">Description *</label>
            <textarea
              id="listing-description"
              rows={4}
              required
              placeholder="Describe condition, dimensions, reason for selling, or pickup times."
              value={form.description}
              onChange={(e) => handleChange('description', e.target.value)}
            />
          </div>

          <ListingImageUploader imageUrls={imageUrls} onChange={setImageUrls} />

          <div className="listing-form-actions">
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Saving...' : isEdit ? 'Save changes' : 'Publish listing'}
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => navigate(-1)}
            >
              Cancel
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

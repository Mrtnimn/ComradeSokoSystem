export const LIFECYCLE_LABELS = {
  fresher_essentials: 'Fresher Essentials',
  mid_stay: 'Mid-Stay',
  leaving_clearance: 'Leaving Clearance',
};

export const LISTING_TYPE_LABELS = {
  for_sale: 'For Sale',
  swap: 'Swap',
  wanted: 'Wanted',
};

export const KIND_LABELS = {
  goods: 'Goods',
  service: 'Service',
};

export const CONDITION_LABELS = {
  new: 'New',
  like_new: 'Like New',
  good: 'Good',
  fair: 'Fair',
};

export const STATUS_LABELS = {
  active: 'Active',
  sold: 'Sold',
  removed: 'Removed',
};

export const REPORT_REASONS = [
  { value: 'spam', label: 'Spam or duplicate' },
  { value: 'scam', label: 'Suspected scam' },
  { value: 'prohibited', label: 'Prohibited item or service' },
  { value: 'other', label: 'Other' },
];

export function formatKes(amount) {
  const value = Number(amount);
  if (Number.isNaN(value)) {
    return 'KES 0';
  }
  return `KES ${value.toLocaleString('en-KE')}`;
}

export function formatDate(dateStr) {
  if (!dateStr) {
    return '';
  }
  const parsed = new Date(dateStr);
  if (Number.isNaN(parsed.getTime())) {
    return dateStr;
  }
  return parsed.toLocaleDateString('en-KE', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });
}

export function getCloudinaryUrl(url, { width = 600, height = 450 } = {}) {
  if (!url || !url.includes('res.cloudinary.com') || !url.includes('/upload/')) {
    return url;
  }
  const transform = `w_${width},h_${height},c_fill,q_auto,f_auto`;
  return url.replace('/upload/', `/upload/${transform}/`);
}

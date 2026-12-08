import client from './client';

export async function fetchFeaturedConfig() {
  const { data } = await client.get('/payments/config/');
  return data;
}

export async function initiateFeaturedPayment({ listing_slug, phone }) {
  const { data } = await client.post('/payments/feature/', {
    listing_slug,
    phone,
  });
  return data;
}

export async function fetchPaymentStatus(paymentId, { reconcile = false } = {}) {
  const { data } = await client.get(`/payments/${paymentId}/`, {
    params: reconcile ? { reconcile: 1 } : undefined,
  });
  return data;
}

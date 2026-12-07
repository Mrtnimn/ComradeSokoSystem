import axios from 'axios';
import apiClient from './client';

const MAX_CATEGORY_PAGES = 10;
let categoriesCache = null;

export async function fetchCategories() {
  if (categoriesCache) {
    return categoriesCache;
  }

  const all = [];
  for (let page = 1; page <= MAX_CATEGORY_PAGES; page += 1) {
    const response = await apiClient.get('/categories/', { params: { page } });
    const data = response.data;
    if (Array.isArray(data)) {
      categoriesCache = data;
      return categoriesCache;
    }
    const results = Array.isArray(data?.results) ? data.results : [];
    all.push(...results);
    if (!data?.next) {
      break;
    }
  }

  categoriesCache = all;
  return categoriesCache;
}

export async function fetchListings(params = {}, config = {}) {
  const response = await apiClient.get('/listings/', { params, ...config });
  return response.data;
}

export async function fetchMyListings(params = {}, config = {}) {
  const response = await apiClient.get('/listings/mine/', { params, ...config });
  return response.data;
}

export async function fetchListingBySlug(slug) {
  const response = await apiClient.get(`/listings/${encodeURIComponent(slug)}/`);
  return response.data;
}

export async function createListing(payload) {
  const response = await apiClient.post('/listings/', payload);
  return response.data;
}

export async function updateListing(slug, payload) {
  const response = await apiClient.patch(`/listings/${encodeURIComponent(slug)}/`, payload);
  return response.data;
}

export async function markListingSold(slug) {
  const response = await apiClient.post(`/listings/${encodeURIComponent(slug)}/mark-sold/`);
  return response.data;
}

export async function reportListing(slug, payload) {
  const response = await apiClient.post(`/listings/${encodeURIComponent(slug)}/report/`, payload);
  return response.data;
}

export async function fetchSeller(slug) {
  const response = await apiClient.get(`/sellers/${encodeURIComponent(slug)}/`);
  return response.data;
}

export async function uploadListingImage(file) {
  const sigResponse = await apiClient.post('/uploads/cloudinary-signature/');
  const { api_key, timestamp, folder, allowed_formats, signature, upload_url } = sigResponse.data;

  const formData = new FormData();
  formData.append('file', file);
  formData.append('api_key', api_key);
  formData.append('timestamp', String(timestamp));
  formData.append('folder', folder);
  if (allowed_formats) {
    formData.append('allowed_formats', allowed_formats);
  }
  formData.append('signature', signature);

  // Direct upload to Cloudinary without our API Authorization header.
  const uploadResponse = await axios.post(upload_url, formData, { timeout: 60000 });
  return uploadResponse.data.secure_url;
}

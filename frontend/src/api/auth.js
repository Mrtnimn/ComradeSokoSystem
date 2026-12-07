import apiClient from './client';

const MAX_INSTITUTION_PAGES = 20;
let institutionsCache = null;

export async function loginUser({ email, password }) {
  const response = await apiClient.post('/auth/login/', { email, password });
  return response.data;
}

export async function registerUser(payload) {
  const response = await apiClient.post('/auth/register/', payload);
  return response.data;
}

export async function fetchMe() {
  const response = await apiClient.get('/auth/me/');
  return response.data;
}

export async function updateMe(payload) {
  const response = await apiClient.patch('/auth/me/', payload);
  return response.data;
}

/**
 * Fetch all institutions by paginating ?page=N on our own base URL (capped at 20 pages)
 * and cache the result in memory for the session.
 */
export async function fetchInstitutions() {
  if (institutionsCache) {
    return institutionsCache;
  }

  const all = [];
  for (let page = 1; page <= MAX_INSTITUTION_PAGES; page += 1) {
    const response = await apiClient.get('/institutions/', { params: { page } });
    const data = response.data;
    if (Array.isArray(data)) {
      institutionsCache = data;
      return institutionsCache;
    }
    const results = Array.isArray(data?.results) ? data.results : [];
    all.push(...results);
    if (!data?.next) {
      break;
    }
  }

  institutionsCache = all;
  return institutionsCache;
}

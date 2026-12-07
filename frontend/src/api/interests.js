import apiClient from './client';

export async function createInterest(payload) {
  const response = await apiClient.post('/interests/', payload);
  return response.data;
}

export async function fetchInterestsInbox(params = {}, config = {}) {
  const response = await apiClient.get('/interests/inbox/', { params, ...config });
  return response.data;
}

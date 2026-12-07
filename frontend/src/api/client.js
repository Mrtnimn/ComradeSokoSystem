import axios from 'axios';

const REFRESH_STORAGE_KEY = 'csoko_refresh_token';
const REQUEST_TIMEOUT_MS = 60000;
const SLOW_SERVER_DELAY_MS = 3500;

const envApiUrl = import.meta.env.VITE_API_URL?.trim();
let baseURL = envApiUrl;

if (!baseURL) {
  if (import.meta.env.DEV) {
    baseURL = 'http://127.0.0.1:8000/api';
  } else {
    console.error('VITE_API_URL is not set. API requests cannot resolve in production.');
  }
}

// Access token lives in memory only; refresh token persists in localStorage (with memory fallback).
let accessToken = null;
let refreshTokenFallback = null;
let refreshPromise = null;
let authGeneration = 0;
let authFailureHandler = null;

// Slow-server notice tracking across active requests.
let activeRequests = 0;
let slowTimerId = null;
let isSlowServer = false;
const slowListeners = new Set();

function notifySlowListeners() {
  for (const listener of slowListeners) {
    listener(isSlowServer);
  }
}

function beginRequestTimer() {
  activeRequests += 1;
  if (activeRequests === 1 && !slowTimerId) {
    slowTimerId = setTimeout(() => {
      slowTimerId = null;
      if (activeRequests > 0 && !isSlowServer) {
        isSlowServer = true;
        notifySlowListeners();
      }
    }, SLOW_SERVER_DELAY_MS);
  }
}

function endRequestTimer() {
  activeRequests = Math.max(0, activeRequests - 1);
  if (activeRequests === 0) {
    if (slowTimerId) {
      clearTimeout(slowTimerId);
      slowTimerId = null;
    }
    if (isSlowServer) {
      isSlowServer = false;
      notifySlowListeners();
    }
  }
}

export function subscribeSlowServer(listener) {
  slowListeners.add(listener);
  listener(isSlowServer);
  return () => {
    slowListeners.delete(listener);
  };
}

export function getStoredRefreshToken() {
  try {
    return window.localStorage.getItem(REFRESH_STORAGE_KEY) || refreshTokenFallback;
  } catch {
    return refreshTokenFallback;
  }
}

function setStoredRefreshToken(token) {
  refreshTokenFallback = token;
  try {
    if (token) {
      window.localStorage.setItem(REFRESH_STORAGE_KEY, token);
    } else {
      window.localStorage.removeItem(REFRESH_STORAGE_KEY);
    }
  } catch {
    // Storage unavailable (e.g. private browsing restrictions); memory fallback remains active.
  }
}

export function getAccessToken() {
  return accessToken;
}

export function setTokens({ access, refresh }) {
  if (access !== undefined) {
    accessToken = access;
  }
  if (refresh !== undefined) {
    setStoredRefreshToken(refresh);
  }
}

export function clearTokens() {
  authGeneration += 1;
  accessToken = null;
  setStoredRefreshToken(null);
}

export function setAuthFailureHandler(handler) {
  authFailureHandler = handler;
  return () => {
    if (authFailureHandler === handler) {
      authFailureHandler = null;
    }
  };
}

const SKIPPED_AUTH_PATHS = new Set([
  '/auth/login',
  '/auth/register',
  '/auth/refresh',
]);

function normalizeRequestPath(url) {
  if (!url) {
    return '';
  }
  let rawPath = url.split('?')[0].split('#')[0];
  if (/^https?:\/\//i.test(rawPath)) {
    try {
      rawPath = new URL(rawPath).pathname;
    } catch {
      return '';
    }
  }
  if (baseURL) {
    try {
      const basePath = new URL(baseURL, 'http://localhost').pathname.replace(/\/+$/, '');
      if (basePath && rawPath.startsWith(basePath)) {
        rawPath = rawPath.slice(basePath.length);
      }
    } catch {
      // Fall back to rawPath if baseURL is malformed.
    }
  }
  const normalized = rawPath.replace(/\/+$/, '');
  return normalized.startsWith('/') ? normalized : `/${normalized}`;
}

function isSkippedAuthUrl(url) {
  return SKIPPED_AUTH_PATHS.has(normalizeRequestPath(url));
}

const rawClient = axios.create({
  baseURL,
  timeout: REQUEST_TIMEOUT_MS,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Single shared refresh function used by both the 401 interceptor and AuthContext hydration.
 * Only clears tokens when /auth/refresh/ rejects authentication (400/401).
 */
export async function refreshAccessToken() {
  const refresh = getStoredRefreshToken();
  if (!refresh) {
    return null;
  }

  if (refreshPromise) {
    return refreshPromise;
  }

  const startGeneration = authGeneration;
  beginRequestTimer();

  refreshPromise = rawClient
    .post('/auth/refresh/', { refresh })
    .then((response) => {
      if (startGeneration !== authGeneration) {
        return null;
      }
      const { access, refresh: rotatedRefresh } = response.data || {};
      if (!access) {
        return null;
      }
      setTokens({
        access,
        ...(rotatedRefresh ? { refresh: rotatedRefresh } : {}),
      });
      return access;
    })
    .catch((error) => {
      const status = error?.response?.status;
      if (status === 401 || status === 400) {
        clearTokens();
        if (authFailureHandler) {
          authFailureHandler();
        }
        return null;
      }
      // Network error, timeout, or 5xx must NOT clear tokens or log the user out.
      throw error;
    })
    .finally(() => {
      endRequestTimer();
      refreshPromise = null;
    });

  return refreshPromise;
}

const apiClient = axios.create({
  baseURL,
  timeout: REQUEST_TIMEOUT_MS,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use(
  (config) => {
    beginRequestTimer();
    if (accessToken && !isSkippedAuthUrl(config.url) && !config.headers.Authorization) {
      config.headers.Authorization = `Bearer ${accessToken}`;
    }
    return config;
  },
  (error) => {
    endRequestTimer();
    return Promise.reject(error);
  }
);

apiClient.interceptors.response.use(
  (response) => {
    endRequestTimer();
    return response;
  },
  async (error) => {
    endRequestTimer();
    const originalRequest = error?.config;
    const status = error?.response?.status;

    if (
      status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !isSkippedAuthUrl(originalRequest.url) &&
      getStoredRefreshToken()
    ) {
      originalRequest._retry = true;
      try {
        const newAccess = await refreshAccessToken();
        if (newAccess) {
          originalRequest.headers.Authorization = `Bearer ${newAccess}`;
          return apiClient(originalRequest);
        }
      } catch (refreshError) {
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export default apiClient;

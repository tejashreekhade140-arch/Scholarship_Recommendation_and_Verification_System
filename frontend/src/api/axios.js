
import axios from "axios";
const API_URL = import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, "");

const api = axios.create({
  baseURL: `${API_URL}/api/`,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

// Separate client prevents refresh requests from triggering this interceptor.
const refreshApi = axios.create({
  baseURL: `${API_URL}/api/`,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

const getRefreshToken = () =>
  localStorage.getItem("refresh") ||
  sessionStorage.getItem("refresh");

const getAccessToken = () =>
  localStorage.getItem("access") ||
  sessionStorage.getItem("access");

const saveAccessToken = (token) => {
  if (localStorage.getItem("refresh")) {
    localStorage.setItem("access", token);
  } else {
    sessionStorage.setItem("access", token);
  }
};

const clearSession = () => {
  localStorage.removeItem("access");
  localStorage.removeItem("refresh");
  sessionStorage.removeItem("access");
  sessionStorage.removeItem("refresh");
};

// Attach access token to requests.
api.interceptors.request.use(
  (config) => {
    const token = getAccessToken();

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
  },
  (error) => Promise.reject(error)
);

// Refresh expired access tokens.
let refreshPromise = null;

api.interceptors.response.use(
  (response) => response,

  async (error) => {
    const originalRequest = error.config;

    if (
      error.response?.status !== 401 ||
      !originalRequest ||
      originalRequest._retry ||
      originalRequest.url?.includes("auth/login/") ||
      originalRequest.url?.includes("auth/register/") ||
      originalRequest.url?.includes("auth/token/refresh/")
    ) {
      return Promise.reject(error);
    }

    const refreshToken = getRefreshToken();

    if (!refreshToken) {
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    try {
      if (!refreshPromise) {
        refreshPromise = refreshApi
          .post("auth/token/refresh/", {
            refresh: refreshToken,
          })
          .then((response) => {
            const newAccess = response.data.access;
            const newRefresh = response.data.refresh;

            if (!newAccess) {
              throw new Error("Access token missing in refresh response.");
            }

            saveAccessToken(newAccess);

            if (newRefresh) {
              if (localStorage.getItem("refresh")) {
                localStorage.setItem("refresh", newRefresh);
              } else {
                sessionStorage.setItem("refresh", newRefresh);
              }
            }

            return newAccess;
          })
          .finally(() => {
            refreshPromise = null;
          });
      }

      const newAccessToken = await refreshPromise;

      originalRequest.headers.Authorization =
        `Bearer ${newAccessToken}`;

      return api(originalRequest);
    } catch (refreshError) {
      clearSession();
      window.location.href = "/login";

      return Promise.reject(refreshError);
    }
  }
);

export { clearSession };
export default api;

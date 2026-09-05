import axios, { AxiosError } from "axios";

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 10000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    // Standard error logging in development
    if (import.meta.env.DEV) {
      console.error("[API Client Error]:", error.response?.data || error.message);
    }
    return Promise.reject(error);
  }
);

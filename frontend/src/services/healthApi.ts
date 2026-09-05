import { useQuery } from "@tanstack/react-query";
import { apiClient } from "./api";
import { HealthResponse } from "../types/health";

export const fetchSystemHealth = async (): Promise<HealthResponse> => {
  const response = await apiClient.get<HealthResponse>("/health");
  return response.data;
};

export const useSystemHealth = () => {
  return useQuery({
    queryKey: ["system-health"],
    queryFn: fetchSystemHealth,
    refetchInterval: 15000, // Poll health every 15 seconds
    retry: 2,
  });
};

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "./api";
import { SimulationBatchRequest, SimulationBatchResult } from "../types/simulation";

/**
 * Shared react-query cache key for the most recently executed simulation batch.
 * The Simulation page writes to this key on a successful run; the Dashboard,
 * Analytics, and Recovery pages subscribe to it read-only so they always
 * reflect the latest real backend response instead of any hardcoded values.
 */
export const SIMULATION_QUERY_KEY = ["simulation", "latest"] as const;

export const runBatchSimulation = async (
  payload: SimulationBatchRequest = {}
): Promise<SimulationBatchResult> => {
  const response = await apiClient.post<SimulationBatchResult>(
    "/simulate/batch",
    payload
  );
  return response.data;
};

export const useRunBatchSimulation = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: runBatchSimulation,
    onSuccess: (data) => {
      queryClient.setQueryData(SIMULATION_QUERY_KEY, data);
    },
  });
};

/**
 * Read-only subscriber for the latest simulation result. Does not trigger a
 * network call itself (enabled: false) - it simply re-renders whenever
 * useRunBatchSimulation() populates the cache elsewhere in the app.
 */
export const useLatestSimulation = () => {
  return useQuery<SimulationBatchResult | undefined>({
    queryKey: SIMULATION_QUERY_KEY,
    queryFn: async () => undefined,
    enabled: false,
    staleTime: Infinity,
  });
};

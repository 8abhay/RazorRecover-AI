import { useQuery } from "@tanstack/react-query";
import { apiClient } from "./api";
import { AuditLog, PaginatedResponse } from "../types";

export interface AuditLogQueryParams {
  merchant_id?: string;
  actor_type?: string;
  action?: string;
  entity_type?: string;
  page?: number;
  page_size?: number;
}

export const fetchAuditLogs = async (
  params: AuditLogQueryParams = {}
): Promise<PaginatedResponse<AuditLog>> => {
  const response = await apiClient.get<PaginatedResponse<AuditLog>>(
    "/audit/logs",
    { params }
  );
  return response.data;
};

export const useAuditLogs = (params: AuditLogQueryParams = {}) => {
  return useQuery({
    queryKey: ["audit-logs", params],
    queryFn: () => fetchAuditLogs(params),
  });
};

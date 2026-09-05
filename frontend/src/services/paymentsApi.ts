import { useQuery } from "@tanstack/react-query";
import { apiClient } from "./api";
import { PaginatedResponse, Payment, PaymentStatus } from "../types";

export interface PaymentListParams {
  merchant_id?: string;
  status?: PaymentStatus;
  payment_method?: string;
  failure_code?: string;
  page?: number;
  page_size?: number;
}

export const fetchPayments = async (
  params: PaymentListParams = {}
): Promise<PaginatedResponse<Payment>> => {
  const response = await apiClient.get<PaginatedResponse<Payment>>(
    "/payments",
    { params }
  );
  return response.data;
};

export const usePayments = (params: PaymentListParams = {}) => {
  return useQuery({
    queryKey: ["payments", params],
    queryFn: () => fetchPayments(params),
  });
};

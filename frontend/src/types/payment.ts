export type PaymentStatus =
  | "pending"
  | "authorized"
  | "captured"
  | "failed"
  | "recovery_in_progress"
  | "recovered"
  | "abandoned";

export interface Payment {
  id: string;
  merchant_id: string;
  customer_id?: string | null;
  razorpay_payment_id?: string | null;
  razorpay_order_id?: string | null;
  amount: number;
  currency: string;
  payment_method?: string | null;
  status: PaymentStatus;
  failure_code?: string | null;
  failure_reason?: string | null;
  retry_count: number;
  metadata_fields: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

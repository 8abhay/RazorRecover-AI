export * from "./health";
export * from "./payment";
export * from "./event";
export * from "./audit";
export * from "./simulation";
export * from "./simulation";

export interface APIResponse<T> {
  success: boolean;
  message?: string;
  data?: T;
  error_code?: string;
  details?: Record<string, unknown>;
}

export interface PaginationMeta {
  page: number;
  page_size: number;
  total_count: number;
  total_pages: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  pagination: PaginationMeta;
}

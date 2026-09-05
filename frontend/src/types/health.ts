export type ServiceHealthStatus = "healthy" | "degraded" | "unhealthy";

export interface ComponentStatus {
  status: ServiceHealthStatus;
  latency_ms: number;
  details: string;
}

export interface HealthResponse {
  status: ServiceHealthStatus;
  version: string;
  environment: string;
  timestamp: string;
  services: {
    database: ComponentStatus;
    redis: ComponentStatus;
    [key: string]: ComponentStatus;
  };
}

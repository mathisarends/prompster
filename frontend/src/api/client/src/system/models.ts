export type HealthResponse = {
  status?: "ok";
};

export type ReadinessResponse = {
  status?: "ready";
};

export type ServiceNotReadyProblem = {
  code: "service_not_ready";
  detail?: string;
  instance?: string;
  status: 503;
  title: string;
  type: "https://api.prompster.dev/problems/service_not_ready";
  [key: string]: unknown;
};

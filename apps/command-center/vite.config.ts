import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

const healthProxy = (target: string, path: string) => ({
  target,
  changeOrigin: true,
  rewrite: () => path,
});

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const mlApi = env.VITE_ML_API_URL?.trim() || "http://localhost:8000";

  return {
    plugins: [react()],
    server: {
      host: "0.0.0.0",
      port: 5173,
      strictPort: false,
      proxy: {
        "/health/brain": healthProxy("http://localhost:8091", "/health"),
        "/health/brain-alt": healthProxy("http://localhost:8094", "/health"),
        "/health/api": healthProxy(mlApi, "/health"),
        "/health/grafana": healthProxy("http://localhost:3000", "/api/health"),
        "/health/prometheus": healthProxy("http://localhost:9090", "/-/healthy"),
        "/health/mlflow": healthProxy("http://localhost:5000", "/health"),
        "/health/kafka-ui": healthProxy("http://localhost:8080", "/"),
        "/health/spark": healthProxy("http://localhost:8080", "/"),
        "/health/horizonx": healthProxy("http://localhost:8888", "/"),
        "/health/emqx": healthProxy("http://localhost:18083", "/"),
        "/health/minio": healthProxy("http://localhost:9001", "/"),
        "/health/feast": healthProxy("http://localhost:6566", "/"),
        "/api/horizonx/health": healthProxy("http://localhost:8888", "/health"),
        "/api/horizonx/state": healthProxy("http://localhost:8888", "/api/state"),
        "/api/horizonx/events": {
          target: "http://localhost:8888",
          changeOrigin: true,
          rewrite: () => "/events",
          configure: (proxy) => {
            proxy.on("proxyReq", (proxyReq) => {
              proxyReq.setHeader("Accept", "text/event-stream");
            });
          },
        },
        "/api/ml/model-info": healthProxy(mlApi, "/model-info"),
        "/api/ml/drift": healthProxy(mlApi, "/drift"),
        "/api/ml/metrics": healthProxy(mlApi, "/metrics"),
        "/api/ml/mlops/status": healthProxy(mlApi, "/mlops/status"),
        "/api/ml/retrain": healthProxy(mlApi, "/retrain"),
        "/api/ml/anomaly": healthProxy(mlApi, "/anomaly"),
        "/api/audit/generate": healthProxy(mlApi, "/audit/generate"),
        "/api/ml/mlops/events": {
          target: mlApi,
          changeOrigin: true,
          rewrite: () => "/mlops/events",
          configure: (proxy) => {
            proxy.on("proxyReq", (proxyReq) => {
              proxyReq.setHeader("Accept", "text/event-stream");
            });
          },
        },
        "/api/prom": {
          target: "http://localhost:9090",
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api\/prom/, "/api/v1"),
        },
      },
    },
  };
});

/** Cloud Run production URL (GCP europe-west1). */
export const ML_API_CLOUD_URL = "https://smart-eng-api-dsutlwsmiq-ew.a.run.app";

/**
 * ML API target for Vite dev proxy (/api/ml/*, /health/api).
 * Set VITE_ML_API_URL in `.env.local` to point Command Center at Cloud Run.
 */
export const ML_API_TARGET =
  (import.meta.env.VITE_ML_API_URL as string | undefined)?.trim() ||
  "http://localhost:8000";

export const ML_API_IS_CLOUD = !/localhost|127\.0\.0\.1/.test(ML_API_TARGET);

export const ML_API_LABEL = ML_API_IS_CLOUD ? "Production API" : "Inference API";

export const ML_API_DOCS_URL = `${ML_API_TARGET.replace(/\/$/, "")}/docs`;

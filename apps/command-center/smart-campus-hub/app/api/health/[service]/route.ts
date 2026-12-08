import { NextResponse } from "next/server"

// Mock health data for demo purposes. In production these proxy paths would
// forward to each service's real /health or /metrics endpoint.
const MOCK_STATUS: Record<string, "online" | "degraded" | "offline"> = {
  chatbot: "online",
  fastapi: "online",
  grafana: "online",
  prometheus: "online",
  mlflow: "online",
  kafka: "degraded",
  horizonx: "online",
  emqx: "online",
  inference: "online",
  spark: "degraded",
  minio: "online",
  feast: "offline",
  docs: "online",
}

export async function GET(_req: Request, { params }: { params: Promise<{ service: string }> }) {
  const { service } = await params
  const status = MOCK_STATUS[service] ?? "unknown"

  // Simulate small latency jitter for realism
  const latency = Math.round(20 + Math.random() * 120)

  return NextResponse.json({
    service,
    status,
    latencyMs: latency,
    checkedAt: new Date().toISOString(),
  })
}

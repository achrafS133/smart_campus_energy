output "raw_bucket" {
  value = google_storage_bucket.raw.name
}

output "delta_bucket" {
  value = google_storage_bucket.delta.name
}

output "raw_uri" {
  value = "gs://${google_storage_bucket.raw.name}/ashrae"
}

output "delta_base" {
  value = "gs://${google_storage_bucket.delta.name}"
}

output "pubsub_consumption_topic" {
  value = google_pubsub_topic.consumption.name
}

output "pubsub_weather_topic" {
  value = google_pubsub_topic.weather.name
}

output "service_account_email" {
  value = google_service_account.pipeline.email
}

output "artifact_registry" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.api.repository_id}"
}

output "dataproc_staging_bucket" {
  value = google_storage_bucket.dataproc_staging.name
}

output "env_snippet" {
  value = <<-EOT
    CLOUD_PROVIDER=gcp
    GCP_PROJECT_ID=${var.project_id}
    GCP_REGION=${var.region}
    GCS_RAW_BUCKET=${google_storage_bucket.raw.name}
    GCS_DELTA_BUCKET=${google_storage_bucket.delta.name}
    PUBSUB_CONSUMPTION_TOPIC=${var.consumption_topic}
    PUBSUB_WEATHER_TOPIC=${var.weather_topic}
  EOT
}

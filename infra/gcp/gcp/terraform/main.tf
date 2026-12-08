terraform {
  required_version = ">= 1.5"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# ── APIs ──────────────────────────────────────────────────────────────────────
resource "google_project_service" "apis" {
  for_each = toset([
    "storage.googleapis.com",
    "pubsub.googleapis.com",
    "dataproc.googleapis.com",
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "iam.googleapis.com",
  ])
  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

# ── GCS buckets ───────────────────────────────────────────────────────────────
resource "google_storage_bucket" "raw" {
  name                        = var.raw_bucket_name
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = var.force_destroy

  versioning { enabled = true }

  lifecycle_rule {
    condition { age = 90 }
    action    { type = "Delete" }
  }

  depends_on = [google_project_service.apis]
}

resource "google_storage_bucket" "delta" {
  name                        = var.delta_bucket_name
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = var.force_destroy

  versioning { enabled = true }

  lifecycle_rule {
    condition {
      age                   = 30
      matches_storage_class = ["STANDARD"]
    }
    action { type = "SetStorageClass", storage_class = "NEARLINE" }
  }

  depends_on = [google_project_service.apis]
}

# ── Pub/Sub topics (streaming ingest) ─────────────────────────────────────────
resource "google_pubsub_topic" "consumption" {
  name       = var.consumption_topic
  depends_on = [google_project_service.apis]
}

resource "google_pubsub_topic" "weather" {
  name       = var.weather_topic
  depends_on = [google_project_service.apis]
}

resource "google_pubsub_subscription" "consumption_sub" {
  name  = "${var.consumption_topic}-sub"
  topic = google_pubsub_topic.consumption.name
}

resource "google_pubsub_subscription" "weather_sub" {
  name  = "${var.weather_topic}-sub"
  topic = google_pubsub_topic.weather.name
}

# ── Service account (Dataproc + Cloud Run) ────────────────────────────────────
resource "google_service_account" "pipeline" {
  account_id   = "smart-eng-pipeline"
  display_name = "Smart-Eng pipeline service account"
}

resource "google_storage_bucket_iam_member" "pipeline_raw" {
  bucket = google_storage_bucket.raw.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.pipeline.email}"
}

resource "google_storage_bucket_iam_member" "pipeline_delta" {
  bucket = google_storage_bucket.delta.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.pipeline.email}"
}

resource "google_pubsub_topic_iam_member" "pipeline_pub" {
  for_each = toset([google_pubsub_topic.consumption.name, google_pubsub_topic.weather.name])
  topic    = each.value
  role     = "roles/pubsub.publisher"
  member   = "serviceAccount:${google_service_account.pipeline.email}"
}

resource "google_project_iam_member" "dataproc_worker" {
  project = var.project_id
  role    = "roles/dataproc.worker"
  member  = "serviceAccount:${google_service_account.pipeline.email}"
}

# ── Artifact Registry (Cloud Run images) ──────────────────────────────────────
resource "google_artifact_registry_repository" "api" {
  location      = var.region
  repository_id = "smart-eng"
  format        = "DOCKER"
  depends_on    = [google_project_service.apis]
}

# ── Dataproc staging bucket ───────────────────────────────────────────────────
resource "google_storage_bucket" "dataproc_staging" {
  name                        = "${var.project_id}-dataproc-staging"
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = true
  depends_on                  = [google_project_service.apis]
}

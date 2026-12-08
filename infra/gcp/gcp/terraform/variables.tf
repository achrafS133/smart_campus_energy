variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "europe-west1"
}

variable "raw_bucket_name" {
  description = "GCS bucket for raw ASHRAE CSV files"
  type        = string
}

variable "delta_bucket_name" {
  description = "GCS bucket for Delta Lake layers"
  type        = string
}

variable "consumption_topic" {
  type    = string
  default = "raw_consumption"
}

variable "weather_topic" {
  type    = string
  default = "raw_weather"
}

variable "force_destroy" {
  description = "Allow bucket deletion when non-empty (dev only)"
  type        = bool
  default     = true
}

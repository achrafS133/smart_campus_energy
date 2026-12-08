variable "project_name" {
  description = "Project name prefix for all resources"
  type        = string
  default     = "smartcampus"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "dev"
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "location" {
  description = "Azure region for resources"
  type        = string
  default     = "westeurope"
}

variable "redis_sku" {
  description = "Redis cache SKU"
  type        = string
  default     = "Premium"
}

variable "redis_capacity" {
  description = "Redis cache capacity (1-5 for Premium)"
  type        = number
  default     = 2
}

variable "mlflow_db_admin" {
  description = "MLflow PostgreSQL admin username"
  type        = string
  default     = "mlflowadmin"
}

variable "mlflow_db_password" {
  description = "MLflow PostgreSQL admin password"
  type        = string
  sensitive   = true
}

variable "k8s_version" {
  description = "Kubernetes version for AKS"
  type        = string
  default     = "1.28"
}

variable "kafka_brokers" {
  description = "Kafka bootstrap servers (external or Confluent Cloud)"
  type        = string
  default     = "localhost:9092"
}

variable "mlflow_tracking_uri" {
  description = "MLflow tracking server URI"
  type        = string
  default     = "http://localhost:5000"
}

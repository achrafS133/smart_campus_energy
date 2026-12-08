variable "resource_group_name" {
  type    = string
  default = "smart-eng-rg"
}

variable "location" {
  type    = string
  default = "westeurope"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "storage_account_name" {
  description = "Globally unique ADLS account name (3-24 lowercase alphanumeric)"
  type        = string
}

variable "container_name" {
  type    = string
  default = "delta"
}

variable "eventhub_namespace" {
  type    = string
  default = "smart-eng-eh"
}

variable "consumption_hub" {
  type    = string
  default = "raw_consumption"
}

variable "weather_hub" {
  type    = string
  default = "raw_weather"
}

variable "acr_name" {
  description = "Globally unique ACR name"
  type        = string
}

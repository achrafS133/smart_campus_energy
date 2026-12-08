output "resource_group" {
  value = azurerm_resource_group.main.name
}

output "storage_account" {
  value = azurerm_storage_account.datalake.name
}

output "delta_base_abfss" {
  value = "abfss://${var.container_name}@${azurerm_storage_account.datalake.name}.dfs.core.windows.net"
}

output "eventhub_kafka_endpoint" {
  value = "${azurerm_eventhub_namespace.main.name}.servicebus.windows.net:9093"
}

output "eventhub_connection_string" {
  value     = azurerm_eventhub_authorization_rule.send.primary_connection_string
  sensitive = true
}

output "acr_login_server" {
  value = azurerm_container_registry.acr.login_server
}

output "env_snippet" {
  value = <<-EOT
    CLOUD_PROVIDER=azure
    AZURE_RESOURCE_GROUP=${azurerm_resource_group.main.name}
    AZURE_STORAGE_ACCOUNT=${azurerm_storage_account.datalake.name}
    AZURE_CONTAINER=${var.container_name}
    AZURE_EVENTHUB_NAMESPACE=${azurerm_eventhub_namespace.main.name}
    KAFKA_BOOTSTRAP_SERVERS=${azurerm_eventhub_namespace.main.name}.servicebus.windows.net:9093
  EOT
}

output "resource_group_name" {
  value = azurerm_resource_group.main.name
}

output "storage_account_name" {
  value = azurerm_storage_account.datalake.name
}

output "storage_primary_endpoint" {
  value = azurerm_storage_account.datalake.primary_dfs_endpoint
}

output "redis_hostname" {
  value = azurerm_redis_cache.feature_store.hostname
}

output "redis_port" {
  value = azurerm_redis_cache.feature_store.ssl_port
}

output "redis_primary_key" {
  value     = azurerm_redis_cache.feature_store.primary_access_key
  sensitive = true
}

output "mlflow_db_fqdn" {
  value = azurerm_postgresql_flexible_server.mlflow.fqdn
}

output "acr_login_server" {
  value = azurerm_container_registry.acr.login_server
}

output "aks_cluster_name" {
  value = azurerm_kubernetes_cluster.aks.name
}

output "aks_kube_config" {
  value     = azurerm_kubernetes_cluster.aks.kube_config_raw
  sensitive = true
}

output "log_analytics_workspace_id" {
  value = azurerm_log_analytics_workspace.main.id
}

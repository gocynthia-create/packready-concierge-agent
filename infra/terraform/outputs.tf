output "cloud_run_service_uri" {
  description = "HTTPS endpoint of the deployed PackReady Cloud Run service."
  value       = google_cloud_run_v2_service.packready_service.uri
}

output "artifact_registry_url" {
  description = "Artifact Registry path for pushing container images."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.packready_repo.repository_id}"
}

output "runtime_service_account_email" {
  description = "Least-privilege service account email used by Cloud Run."
  value       = google_service_account.packready_sa.email
}

output "gemini_secret_id" {
  description = "Secret Manager secret ID where GEMINI_API_KEY should be stored."
  value       = google_secret_manager_secret.gemini_api_key.secret_id
}

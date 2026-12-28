terraform {
  required_version = ">= 1.6.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# Enable required GCP APIs for the synthetic PackReady deployment
resource "google_project_service" "required_apis" {
  for_each = toset([
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "cloudtrace.googleapis.com",
    "logging.googleapis.com",
  ])

  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

# Artifact Registry repository for the PackReady container image
resource "google_artifact_registry_repository" "packready_repo" {
  location      = var.region
  repository_id = var.artifact_repo_id
  description   = "Container registry for PackReady Concierge Agent"
  format        = "DOCKER"

  depends_on = [google_project_service.required_apis]
}

# Least-privilege service account for the Cloud Run agent service
resource "google_service_account" "packready_sa" {
  account_id   = "${var.service_name}-sa"
  display_name = "PackReady Concierge Agent Runtime Service Account"
}

# Secret Manager secret container for GEMINI_API_KEY (value populated out-of-band, never in IaC)
resource "google_secret_manager_secret" "gemini_api_key" {
  secret_id = "${var.service_name}-gemini-api-key"

  replication {
    auto {}
  }

  depends_on = [google_project_service.required_apis]
}

resource "google_secret_manager_secret_iam_member" "secret_accessor" {
  secret_id = google_secret_manager_secret.gemini_api_key.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.packready_sa.email}"
}

resource "google_project_iam_member" "logging_writer" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.packready_sa.email}"
}

resource "google_project_iam_member" "trace_agent" {
  project = var.project_id
  role    = "roles/cloudtrace.agent"
  member  = "serviceAccount:${google_service_account.packready_sa.email}"
}

# Cloud Run v2 Service hosting the PackReady Concierge Agent container
resource "google_cloud_run_v2_service" "packready_service" {
  name     = var.service_name
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.packready_sa.email

    scaling {
      min_instance_count = 0
      max_instance_count = var.max_instances
    }

    containers {
      image = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.packready_repo.repository_id}/${var.service_name}:${var.image_tag}"

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }

      env {
        name  = "FAST_MODEL_NAME"
        value = var.fast_model_name
      }

      env {
        name  = "REASONING_MODEL_NAME"
        value = var.reasoning_model_name
      }

      env {
        name  = "REQUIRE_HITL_CONFIRMATION"
        value = "true"
      }

      env {
        name  = "LOG_LEVEL"
        value = "INFO"
      }

      env {
        name = "GEMINI_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.gemini_api_key.secret_id
            version = "latest"
          }
        }
      }
    }
  }

  depends_on = [
    google_project_service.required_apis,
    google_secret_manager_secret_iam_member.secret_accessor,
  ]
}

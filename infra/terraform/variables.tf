variable "project_id" {
  description = "Synthetic/sandbox GCP project ID for deploying PackReady."
  type        = string
}

variable "region" {
  description = "GCP region for Artifact Registry and Cloud Run."
  type        = string
  default     = "us-central1"
}

variable "service_name" {
  description = "Cloud Run service name."
  type        = string
  default     = "packready-concierge-agent"
}

variable "artifact_repo_id" {
  description = "Artifact Registry Docker repository ID."
  type        = string
  default     = "packready-containers"
}

variable "image_tag" {
  description = "Container image tag to deploy."
  type        = string
  default     = "latest"
}

variable "max_instances" {
  description = "Maximum Cloud Run container instances."
  type        = number
  default     = 3
}

variable "fast_model_name" {
  description = "Low-latency Gemini model for routine tool calls and formatting."
  type        = string
  default     = "gemini-2.5-flash"
}

variable "reasoning_model_name" {
  description = "Higher-reasoning Gemini model for packing audits and trade-off optimization."
  type        = string
  default     = "gemini-2.5-pro"
}

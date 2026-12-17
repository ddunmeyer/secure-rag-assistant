variable "region" {
  description = "AWS region."
  type        = string
  default     = "us-east-1"
}

variable "name" {
  description = "Name used for all resources."
  type        = string
  default     = "secure-rag-assistant"
}

variable "image_tag" {
  description = "Image tag to run. Push it to the ECR repository first."
  type        = string
}

variable "gemini_secret_arn" {
  description = "ARN of an existing Secrets Manager secret holding the Gemini API key as plain text."
  type        = string
}

variable "allowed_cidrs" {
  description = "IP ranges allowed to reach the app. The app has no login, so keep this narrow."
  type        = list(string)

  validation {
    condition     = length(var.allowed_cidrs) > 0 && !contains(var.allowed_cidrs, "0.0.0.0/0")
    error_message = "List at least one range, and do not open the app to 0.0.0.0/0."
  }
}

variable "certificate_arn" {
  description = "ACM certificate for HTTPS. Traffic is served over HTTP when this is null."
  type        = string
  default     = null
}

variable "desired_count" {
  description = "Number of tasks. Set to 0 to stop the app without destroying it."
  type        = number
  default     = 1
}

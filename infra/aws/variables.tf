variable "region" {
  type    = string
  default = "us-east-2"
}

variable "name" {
  type    = string
  default = "skillfit"
}

variable "github_repo" {
  type    = string
  default = "brb2004@85084442/jobbot@1439643506"
}

variable "image_tag" {
  type    = string
  default = "none"
}

variable "app_count" {
  type    = number
  default = 0
}

variable "jobs_enabled" {
  type    = bool
  default = false
}

variable "app_url" {
  type    = string
  default = "https://skillfit.dev"
}

variable "time_zone" {
  type    = string
  default = "America/Chicago"
}

variable "secrets" {
  type = list(string)
  default = [
    "SMTP_USER", "SMTP_PASSWORD", "EMAIL_FROM", "EMAIL_REPLY_TO",
    "NOTIFY_URL", "GITHUB_TOKEN",
  ]
}

variable "smtp_host" {
  type    = string
  default = "smtp.resend.com"
}

variable "smtp_port" {
  type    = string
  default = "587"
}

variable "cloudflared_image" {
  type    = string
  default = "cloudflare/cloudflared:2025.1.0"
}

variable "alert_email" {
  type      = string
  default   = ""
  sensitive = true
}

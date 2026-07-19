variable "aws_region" {
  description = "AWS region for the bucket"
  type        = string
  default     = "us-east-1"
}

variable "bucket_name" {
  description = "Globally unique S3 bucket name"
  type        = string
  default     = "spidersilk-casestudy-csv-uploads"
}

variable "environment" {
  description = "Environment tag"
  type        = string
  default     = "production"
}

variable "ia_transition_days" {
  description = "Days before transitioning to STANDARD_IA"
  type        = number
  default     = 30
}

variable "glacier_transition_days" {
  description = "Days before transitioning to GLACIER"
  type        = number
  default     = 90
}

variable "deep_archive_transition_days" {
  description = "Days before transitioning to DEEP_ARCHIVE"
  type        = number
  default     = 365
}

variable "expiration_days" {
  description = "Days before objects are permanently deleted"
  type        = number
  default     = 730
}

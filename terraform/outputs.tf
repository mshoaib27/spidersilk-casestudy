output "bucket_name" {
  description = "Name of the created S3 bucket"
  value       = aws_s3_bucket.csv_uploads.id
}

output "bucket_arn" {
  description = "ARN of the created S3 bucket"
  value       = aws_s3_bucket.csv_uploads.arn
}

output "bucket_region" {
  description = "Region of the bucket"
  value       = var.aws_region
}

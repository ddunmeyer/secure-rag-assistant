output "app_url" {
  description = "Load balancer address."
  value       = "${var.certificate_arn == null ? "http" : "https"}://${aws_lb.app.dns_name}"
}

output "repository_url" {
  description = "ECR repository to push the image to."
  value       = aws_ecr_repository.app.repository_url
}

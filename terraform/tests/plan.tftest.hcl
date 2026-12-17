# Runs with a mocked provider, so it needs no AWS account: terraform test
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = {
      json = "{}"
    }
  }
  mock_data "aws_subnets" {
    defaults = {
      ids = ["subnet-aaaa1111", "subnet-bbbb2222"]
    }
  }
}

variables {
  image_tag         = "1.0.0"
  gemini_secret_arn = "arn:aws:secretsmanager:us-east-1:123456789012:secret:gemini-api-key-AbCdEf"
  allowed_cidrs     = ["203.0.113.10/32"]
}

run "http_by_default" {
  command = plan

  assert {
    condition     = aws_lb_listener.app.port == 80 && aws_lb_listener.app.protocol == "HTTP"
    error_message = "Expected an HTTP listener when no certificate is set."
  }
}

run "https_with_certificate" {
  command = plan

  variables {
    certificate_arn = "arn:aws:acm:us-east-1:123456789012:certificate/00000000-0000-0000-0000-000000000000"
  }

  assert {
    condition     = aws_lb_listener.app.port == 443 && aws_lb_listener.app.protocol == "HTTPS"
    error_message = "Expected an HTTPS listener when a certificate is set."
  }
}

run "rejects_open_access" {
  command = plan

  variables {
    allowed_cidrs = ["0.0.0.0/0"]
  }

  expect_failures = [var.allowed_cidrs]
}

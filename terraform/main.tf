provider "aws" {
  region = "us-east-1"
}

data "aws_caller_identity" "me" {}

resource "aws_s3_bucket" "audit" {
  bucket = "audit-reports-${data.aws_caller_identity.me.account_id}"
}

resource "aws_s3_bucket_public_access_block" "audit" {
  bucket                  = aws_s3_bucket.audit.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_glue_catalog_database" "audit" {
  name = "cost_audit"
}

data "aws_iam_policy_document" "glue" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["glue.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "crawler" {
  name               = "cost-audit-crawler"
  assume_role_policy = data.aws_iam_policy_document.glue.json
}

resource "aws_glue_crawler" "audit" {
  name          = "cost-audit"
  database_name = aws_glue_catalog_database.audit.name
  role          = aws_iam_role.crawler.arn
  s3_target {
    path = "s3://${aws_s3_bucket.audit.bucket}/audit/"
  }
}

resource "aws_athena_workgroup" "audit" {
  name = "cost-audit"
  configuration {
    enforce_workgroup_configuration = true
    result_configuration {
      output_location = "s3://${aws_s3_bucket.audit.bucket}/athena/"
    }
  }
}

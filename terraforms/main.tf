variable "aws_access_key" {
  type    = string
  default = "mock" # LocalStack only. Override with TF_VAR_aws_access_key.
}

variable "aws_secret_key" {
  type      = string
  default   = "mock" # LocalStack only. Override with TF_VAR_aws_secret_key.
  sensitive = true
}

provider "aws" {
  access_key = var.aws_access_key
  secret_key = var.aws_secret_key
  region     = "us-east-1"
  
  endpoints {
    s3 = "http://localhost:4566"
  }
  
  skip_credentials_validation = true
  s3_use_path_style           = true
  skip_requesting_account_id  = true
  skip_metadata_api_check     = true
  
}


resource "aws_s3_bucket" "github_data" {
  bucket = "github-pipeline-bucket"
}
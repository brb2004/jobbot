terraform {
  required_version = ">= 1.10"
  backend "s3" {
    bucket       = "skillfit-tfstate-481374028895"
    key          = "aws/terraform.tfstate"
    region       = "us-east-2"
    encrypt      = true
    use_lockfile = true
  }
  required_providers {
    aws    = { source = "hashicorp/aws", version = "~> 6.0" }
    random = { source = "hashicorp/random", version = "~> 3.6" }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { project = "skillfit", managed_by = "terraform" }
  }
}

data "aws_caller_identity" "me" {}

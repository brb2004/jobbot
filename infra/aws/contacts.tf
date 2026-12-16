locals {
  contacts_params = "arn:aws:ssm:${var.region}:${data.aws_caller_identity.me.account_id}:parameter/${var.name}-contacts"
  contacts_image  = "${aws_ecr_repository.image["contacts"].repository_url}:${var.image_tag}"
  contacts_env = {
    secrets = [for k in ["DATABASE_URL", "SERVICE_TOKEN"] : { name = k, valueFrom = "${local.contacts_params}/${k}" }]
    logs    = { for c in ["contacts", "contacts-migrate", "contacts-job"] : c => merge(local.logs.api, { options = merge(local.logs.api.options, { awslogs-stream-prefix = c }) }) }
  }
}

resource "random_password" "contacts_db" {
  length  = 40
  special = false
}

resource "random_password" "contacts_token" {
  length  = 48
  special = false
}

resource "aws_ssm_parameter" "contacts" {
  for_each = {
    "${var.name}/CONTACTS_DB_PASSWORD"   = random_password.contacts_db.result
    "${var.name}/CONTACTS_TOKEN"         = random_password.contacts_token.result
    "${var.name}-contacts/SERVICE_TOKEN" = random_password.contacts_token.result
    "${var.name}-contacts/DATABASE_URL"  = "postgresql+asyncpg://contacts:${random_password.contacts_db.result}@${aws_db_instance.main.address}:5432/contacts?ssl=require"
  }
  name  = "/${each.key}"
  type  = "SecureString"
  value = each.value
}

resource "aws_iam_role" "contacts_execution" {
  name               = "${var.name}-contacts-execution"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume.json
}

resource "aws_iam_role_policy_attachment" "contacts_execution" {
  role       = aws_iam_role.contacts_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy" "contacts_secrets" {
  role = aws_iam_role.contacts_execution.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = ["ssm:GetParameters"], Resource = "${local.contacts_params}/*" }]
  })
}

resource "aws_security_group" "contacts" {
  name   = "${var.name}-contacts"
  vpc_id = aws_vpc.main.id
  ingress {
    from_port       = 8100
    to_port         = 8100
    protocol        = "tcp"
    security_groups = [aws_security_group.app.id]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_service_discovery_private_dns_namespace" "internal" {
  name = "${var.name}.internal"
  vpc  = aws_vpc.main.id
}

resource "aws_service_discovery_service" "contacts" {
  name = "contacts"
  dns_config {
    namespace_id   = aws_service_discovery_private_dns_namespace.internal.id
    routing_policy = "MULTIVALUE"
    dns_records {
      ttl  = 10
      type = "A"
    }
  }
  health_check_custom_config {}
}

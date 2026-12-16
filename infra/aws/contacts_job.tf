resource "aws_ecs_task_definition" "contacts_job" {
  family                   = "${var.name}-job-contacts"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 256
  memory                   = 512
  execution_role_arn       = aws_iam_role.contacts_execution.arn
  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }
  container_definitions = jsonencode([merge(local.base, {
    name             = "contacts-job"
    image            = local.contacts_image
    essential        = true
    command          = ["timeout", "3600", "python", "-m", "app.ingest.run_formd"]
    secrets          = local.contacts_env.secrets
    linuxParameters  = local.hardened
    logConfiguration = local.contacts_env.logs["contacts-job"]
  })])
}

resource "aws_scheduler_schedule" "contacts" {
  name                         = "${var.name}-contacts"
  schedule_expression          = "cron(41 6 * * ? *)"
  schedule_expression_timezone = var.time_zone
  state                        = var.jobs_enabled ? "ENABLED" : "DISABLED"
  flexible_time_window {
    mode = "OFF"
  }
  target {
    arn      = aws_ecs_cluster.main.arn
    role_arn = aws_iam_role.scheduler.arn
    retry_policy {
      maximum_retry_attempts = 0
    }
    ecs_parameters {
      task_definition_arn = aws_ecs_task_definition.contacts_job.arn
      launch_type         = "FARGATE"
      network_configuration {
        subnets          = aws_subnet.public[*].id
        security_groups  = [aws_security_group.contacts.id]
        assign_public_ip = true
      }
    }
  }
}

resource "aws_iam_role_policy" "run_contacts_job" {
  role = aws_iam_role.scheduler.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "ecs:RunTask", Resource = "${aws_ecs_task_definition.contacts_job.arn_without_revision}:*" },
      { Effect = "Allow", Action = "iam:PassRole", Resource = aws_iam_role.contacts_execution.arn },
    ]
  })
}

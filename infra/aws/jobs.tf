variable "jobs" {
  type = map(object({
    schedule = string
    command  = string
    cpu      = number
    memory   = number
    timeout  = number
  }))
  default = {
    pipeline = {
      schedule = "cron(13 2 1/2 * ? *)"
      command  = "python -m app.ingest.run_ingest && python -m app.services.run_matching 20"
      cpu      = 512
      memory   = 2048
      timeout  = 7200
    }
    issues = {
      schedule = "cron(41 5 1/2 * ? *)"
      command  = "python -m app.ingest.run_issues"
      cpu      = 256
      memory   = 1024
      timeout  = 1800
    }
    digest = {
      schedule = "cron(7 7 ? * MON *)"
      command  = "python -m app.services.run_digest"
      cpu      = 256
      memory   = 1024
      timeout  = 1800
    }
    yc = {
      schedule = "cron(23 4 ? * SUN *)"
      command  = "python -m app.ingest.run_yc && python -m app.services.run_matching 20"
      cpu      = 512
      memory   = 2048
      timeout  = 3600
    }
    funding = {
      schedule = "cron(31 5 * * ? *)"
      command  = "python -m app.ingest.run_funding"
      cpu      = 256
      memory   = 1024
      timeout  = 7200
    }
    feedback = {
      schedule = "rate(5 minutes)"
      command  = "python -m app.services.run_feedback"
      cpu      = 256
      memory   = 512
      timeout  = 240
    }
  }
}

resource "aws_ecs_task_definition" "job" {
  for_each                 = var.jobs
  family                   = "${var.name}-job-${each.key}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = each.value.cpu
  memory                   = each.value.memory
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn
  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }
  container_definitions = jsonencode([merge(local.base, {
    name             = each.key
    image            = local.image.api
    essential        = true
    command          = ["timeout", tostring(each.value.timeout), "sh", "-c", each.value.command]
    environment      = local.env
    secrets          = local.secrets
    linuxParameters  = local.hardened
    logConfiguration = merge(local.logs.api, { options = merge(local.logs.api.options, { awslogs-stream-prefix = each.key }) })
  })])
}

resource "aws_scheduler_schedule" "job" {
  for_each                     = var.jobs
  name                         = "${var.name}-${each.key}"
  schedule_expression          = each.value.schedule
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
      task_definition_arn = aws_ecs_task_definition.job[each.key].arn
      launch_type         = "FARGATE"
      network_configuration {
        subnets          = aws_subnet.public[*].id
        security_groups  = [aws_security_group.app.id]
        assign_public_ip = true
      }
    }
  }
}

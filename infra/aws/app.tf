locals {
  image = { for k, r in aws_ecr_repository.image : k => "${r.repository_url}:${var.image_tag}" }
  env = [for k, v in {
    APP_URL                = var.app_url
    COOKIE_SECURE          = "true"
    TRUST_CF_CONNECTING_IP = "true"
    DOCS_ENABLED           = "false"
    SMTP_HOST              = var.smtp_host
    SMTP_PORT              = var.smtp_port
    CONTACTS_URL           = "http://contacts.${var.name}.internal:8100"
  } : { name = k, value = v }]
  secrets = [for k in concat(["DATABASE_URL", "JWT_SECRET_KEY", "CONTACTS_TOKEN"], var.secrets) :
  { name = k, valueFrom = "${local.param_arn}/${k}" }]
  probe    = "import urllib.request,sys; sys.exit(urllib.request.urlopen('http://127.0.0.1:8000/health').status != 200)"
  hardened = { capabilities = { add = [], drop = ["ALL"] }, initProcessEnabled = true }
  base     = { mountPoints = [], volumesFrom = [], systemControls = [], portMappings = [], environment = [] }
  logs = { for c in ["migrate", "api", "web", "tunnel"] : c => {
    logDriver = "awslogs"
    options   = { awslogs-group = aws_cloudwatch_log_group.main.name, awslogs-region = var.region, awslogs-stream-prefix = c }
  } }
}

resource "aws_cloudwatch_log_group" "main" {
  name              = "/ecs/${var.name}"
  retention_in_days = 30
}

resource "aws_ecs_cluster" "main" {
  name = var.name
}

resource "aws_ecs_task_definition" "app" {
  family                   = "${var.name}-app"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 512
  memory                   = 2048
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn
  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }
  container_definitions = jsonencode([
    merge(local.base, {
      name = "migrate", image = local.image.api, essential = false
      command     = ["sh", "-c", "python -m app.services.run_provision && alembic upgrade head"]
      environment = local.env, secrets = concat(local.secrets, [{ name = "CONTACTS_DB_PASSWORD", valueFrom = "${local.param_arn}/CONTACTS_DB_PASSWORD" }]), linuxParameters = local.hardened, logConfiguration = local.logs.migrate
    }),
    merge(local.base, {
      name = "api", image = local.image.api, essential = true, portMappings = [{ containerPort = 8000, hostPort = 8000, protocol = "tcp" }]
      environment = local.env, secrets = local.secrets, linuxParameters = local.hardened, logConfiguration = local.logs.api
      dependsOn   = [{ containerName = "migrate", condition = "SUCCESS" }]
      healthCheck = { command = ["CMD", "python", "-c", local.probe], interval = 15, timeout = 5, retries = 4, startPeriod = 60 }
    }),
    merge(local.base, {
      name = "web", image = local.image.web, essential = true, portMappings = [{ containerPort = 8080, hostPort = 8080, protocol = "tcp" }]
      environment = [{ name = "API_UPSTREAM", value = "127.0.0.1:8000" }]
      linuxParameters = local.hardened, logConfiguration = local.logs.web
      dependsOn       = [{ containerName = "api", condition = "HEALTHY" }]
      healthCheck     = { command = ["CMD", "wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080/"], interval = 15, timeout = 5, retries = 4 }
    }),
    merge(local.base, {
      name = "tunnel", image = var.cloudflared_image, essential = true, command = ["tunnel", "run"]
      secrets         = [{ name = "TUNNEL_TOKEN", valueFrom = "${local.param_arn}/TUNNEL_TOKEN" }]
      linuxParameters = local.hardened, logConfiguration = local.logs.tunnel
      dependsOn       = [{ containerName = "web", condition = "HEALTHY" }]
    }),
  ])
}

resource "aws_ecs_service" "app" {
  name                   = "${var.name}-app"
  cluster                = aws_ecs_cluster.main.id
  task_definition        = aws_ecs_task_definition.app.arn
  desired_count          = var.app_count
  launch_type            = "FARGATE"
  enable_execute_command = true
  wait_for_steady_state  = true
  depends_on             = [aws_ssm_parameter.contacts]
  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.app.id]
    assign_public_ip = true
  }
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }
}

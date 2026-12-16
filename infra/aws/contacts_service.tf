resource "aws_ecs_task_definition" "contacts" {
  family                   = "${var.name}-contacts"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 256
  memory                   = 512
  execution_role_arn       = aws_iam_role.contacts_execution.arn
  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }
  container_definitions = jsonencode([
    merge(local.base, {
      name = "migrate", image = local.contacts_image, essential = false, command = ["alembic", "upgrade", "head"]
      secrets = local.contacts_env.secrets, linuxParameters = local.hardened, logConfiguration = local.contacts_env.logs["contacts-migrate"]
    }),
    merge(local.base, {
      name = "contacts", image = local.contacts_image, essential = true
      portMappings = [{ containerPort = 8100, hostPort = 8100, protocol = "tcp" }]
      secrets      = local.contacts_env.secrets, linuxParameters = local.hardened, logConfiguration = local.contacts_env.logs.contacts
      dependsOn    = [{ containerName = "migrate", condition = "SUCCESS" }]
      healthCheck  = { command = ["CMD", "python", "-c", replace(local.probe, "8000", "8100")], interval = 15, timeout = 5, retries = 4, startPeriod = 30 }
    }),
  ])
}

resource "aws_ecs_service" "contacts" {
  name            = "${var.name}-contacts"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.contacts.arn
  desired_count   = var.app_count
  launch_type     = "FARGATE"
  depends_on      = [aws_ecs_service.app]
  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.contacts.id]
    assign_public_ip = true
  }
  service_registries {
    registry_arn = aws_service_discovery_service.contacts.arn
  }
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }
}

resource "random_password" "db" {
  keepers = { rotated = "2026-12-15" }
  length  = 40
  special = false
}

resource "aws_db_subnet_group" "main" {
  name       = var.name
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_db_instance" "main" {
  identifier                = var.name
  engine                    = "postgres"
  engine_version            = "16"
  instance_class            = "db.t4g.micro"
  allocated_storage         = 20
  storage_type              = "gp3"
  storage_encrypted         = true
  db_name                   = "jobbot"
  username                  = "jobbot"
  password                  = random_password.db.result
  db_subnet_group_name      = aws_db_subnet_group.main.name
  vpc_security_group_ids    = [aws_security_group.db.id]
  publicly_accessible       = false
  backup_retention_period   = 1
  deletion_protection       = true
  skip_final_snapshot       = false
  final_snapshot_identifier = "${var.name}-final"
  apply_immediately         = true
}

resource "aws_ssm_parameter" "database_url" {
  name  = "/${var.name}/DATABASE_URL"
  type  = "SecureString"
  value = "postgresql+asyncpg://jobbot:${random_password.db.result}@${aws_db_instance.main.address}:5432/jobbot?ssl=require"
}

resource "random_password" "jwt" {
  keepers = { rotated = "2026-12-15" }
  length  = 64
  special = false
}

resource "aws_ssm_parameter" "jwt" {
  name  = "/${var.name}/JWT_SECRET_KEY"
  type  = "SecureString"
  value = random_password.jwt.result
}

output "github_role_arn" {
  value = aws_iam_role.github.arn
}

output "registry" {
  value = { for k, r in aws_ecr_repository.image : k => r.repository_url }
}

output "cluster" {
  value = aws_ecs_cluster.main.name
}

output "database_host" {
  value = aws_db_instance.main.address
}

output "subnets" {
  value = aws_subnet.public[*].id
}

output "app_security_group" {
  value = aws_security_group.app.id
}

# 🌐 ZDIMP Networking Module Outputs
# Comprehensive networking outputs for other modules

output "vpc_id" {
  description = "ID of the VPC"
  value       = aws_vpc.main.id
}

output "vpc_cidr_block" {
  description = "CIDR block of the VPC"
  value       = aws_vpc.main.cidr_block
}

output "public_subnet_ids" {
  description = "IDs of the public subnets"
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "IDs of the private subnets"
  value       = aws_subnet.private[*].id
}

output "database_subnet_ids" {
  description = "IDs of the database subnets"
  value       = aws_subnet.database[*].id
}

output "database_subnet_group_name" {
  description = "Name of the database subnet group"
  value       = aws_db_subnet_group.main.name
}

output "internet_gateway_id" {
  description = "ID of the Internet Gateway"
  value       = aws_internet_gateway.main.id
}

output "nat_gateway_ids" {
  description = "IDs of the NAT Gateways"
  value       = var.enable_nat_gateway ? aws_nat_gateway.main[*].id : []
}

output "route_table_ids" {
  description = "IDs of all route tables"
  value = {
    public   = aws_route_table.public.id
    private  = aws_route_table.private[*].id
    database = aws_route_table.database[*].id
  }
}

output "vpc_endpoints" {
  description = "VPC Endpoint information"
  value = {
    s3_endpoint_id       = aws_vpc_endpoint.s3.id
    dynamodb_endpoint_id = aws_vpc_endpoint.dynamodb.id
    ecr_api_endpoint_id  = aws_vpc_endpoint.ecr_api.id
    ecr_dkr_endpoint_id  = aws_vpc_endpoint.ecr_dkr.id
    logs_endpoint_id     = aws_vpc_endpoint.logs.id
  }
}

output "availability_zones" {
  description = "Availability zones used"
  value       = var.availability_zones
}

output "subnet_cidrs" {
  description = "CIDR blocks for all subnets"
  value = {
    public   = aws_subnet.public[*].cidr_block
    private  = aws_subnet.private[*].cidr_block
    database = aws_subnet.database[*].cidr_block
  }
}

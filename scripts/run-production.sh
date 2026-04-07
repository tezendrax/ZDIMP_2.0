#!/bin/bash
# ZDIMP Production Deployment Script

set -e

echo "🚀 Deploying ZDIMP to Production"

# Check if environment variables are set
if [ -z "$SECRET_KEY" ]; then
    echo "❌ SECRET_KEY environment variable is required"
    exit 1
fi

if [ -z "$POSTGRES_PASSWORD" ]; then
    echo "❌ POSTGRES_PASSWORD environment variable is required"
    exit 1
fi

# Create production directories
echo "📁 Creating production directories..."
sudo mkdir -p /opt/zdimp/{data,models,logs,temp,ssl,config}
sudo chown -R 1000:1000 /opt/zdimp

# Copy configuration files
echo "📋 Copying configuration files..."
cp docker-compose.modern.yml /opt/zdimp/
cp env.modern.example /opt/zdimp/.env
cp -r nginx/ /opt/zdimp/
cp -r monitoring/ /opt/zdimp/

# Generate SSL certificates (self-signed for demo)
echo "🔐 Generating SSL certificates..."
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /opt/zdimp/ssl/zdimp.key \
    -out /opt/zdimp/ssl/zdimp.crt \
    -subj "/C=US/ST=State/L=City/O=Organization/CN=zdimp.local"

# Set proper permissions
sudo chmod 600 /opt/zdimp/ssl/zdimp.key
sudo chmod 644 /opt/zdimp/ssl/zdimp.crt

# Create systemd service
echo "⚙️  Creating systemd service..."
cat > /tmp/zdimp.service << EOF
[Unit]
Description=ZDIMP Service
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/zdimp
ExecStart=/usr/bin/docker-compose -f docker-compose.modern.yml up -d
ExecStop=/usr/bin/docker-compose -f docker-compose.modern.yml down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF

sudo mv /tmp/zdimp.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable zdimp

# Deploy with Docker Compose
echo "🐳 Deploying with Docker Compose..."
cd /opt/zdimp
sudo docker-compose -f docker-compose.modern.yml pull
sudo docker-compose -f docker-compose.modern.yml up -d

# Wait for services
echo "⏳ Waiting for services to start..."
sleep 30

# Health check
echo "🏥 Performing health check..."
if curl -f http://localhost/health; then
    echo "✅ ZDIMP deployed successfully!"
    echo "🌐 Access at: https://localhost (or your domain)"
    echo "📊 Grafana: http://localhost:3000 (admin/admin)"
    echo "🔍 Jaeger: http://localhost:16686"
    echo "📈 Prometheus: http://localhost:9090"
else
    echo "❌ Health check failed. Check logs:"
    sudo docker-compose -f docker-compose.modern.yml logs zdimp-app
    exit 1
fi

echo "🎉 Production deployment completed!"

#!/bin/bash
# TechDoc Dev2 Services Restart Script (Gunicorn + Nginx + Domain)

echo "Restarting TechDoc dev2 services (Gunicorn + Nginx)..."

# Set proper permissions
sudo chown -R ubuntu:ubuntu /var/www/techdoc_dev2
sudo chmod -R 755 /var/www/techdoc_dev2

# Navigate to project directory
cd /var/www/techdoc_dev2

# Restart the systemd service
echo "Restarting TechDoc dev2 Gunicorn service..."
sudo systemctl restart techdoc-dev.service

# Wait a moment for service to start
sleep 3

# Check service status
if sudo systemctl is-active --quiet techdoc-dev.service; then
    echo "✅ TechDoc dev2 Gunicorn service is running"
else
    echo "❌ Failed to start TechDoc dev2 Gunicorn service"
    sudo systemctl status techdoc-dev.service --no-pager
fi

# Restart Nginx
echo "Restarting Nginx..."
sudo systemctl restart nginx

# Wait a moment for nginx to start
sleep 2

# Check nginx status
if sudo systemctl is-active --quiet nginx; then
    echo "✅ Nginx is running"
else
    echo "❌ Failed to start Nginx"
    sudo systemctl status nginx --no-pager
fi

# Test the application
echo "Testing application..."
if curl -s -I https://entertechdoc.com | grep -q "HTTP/2 302"; then
    echo "✅ Application is responding correctly at https://entertechdoc.com"
else
    echo "❌ Application test failed"
fi

# Display service status summary
echo ""
echo "=== Service Status Summary ==="
echo "TechDoc Dev2 Gunicorn: $(sudo systemctl is-active techdoc-dev.service)"
echo "Nginx: $(sudo systemctl is-active nginx)"
echo ""
echo "TechDoc dev2 is now available at: https://entertechdoc.com"
echo "Dev2 services restart complete!"
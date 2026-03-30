#!/bin/bash

# Live Object Detection Deployment Script
# This script provides multiple deployment options

echo "🎯 Live Object Detection Deployment Script"
echo "=========================================="

# Function to check if Docker is installed
check_docker() {
    if ! command -v docker &> /dev/null; then
        echo "❌ Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        echo "❌ Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    echo "✅ Docker and Docker Compose are available"
}

# Function to deploy locally
deploy_local() {
    echo "🚀 Starting local deployment..."
    
    # Install dependencies
    echo "📦 Installing dependencies..."
    pip install -r requirements.txt
    pip install flask flask-cors
    
    # Run web application
    echo "🌐 Starting web application..."
    python web_app.py
}

# Function to deploy with Docker
deploy_docker() {
    echo "🐳 Starting Docker deployment..."
    
    check_docker
    
    # Build Docker image
    echo "🔨 Building Docker image..."
    docker build -t object-detection .
    
    # Run container
    echo "🏃 Running Docker container..."
    docker run -d \
        --name live-detection \
        -p 5000:5000 \
        --device /dev/video0:/dev/video0 \
        -v $(pwd)/screenshots:/app/screenshots \
        object-detection
    
    echo "✅ Docker deployment started!"
    echo "🌐 Access at: http://localhost:5000"
    echo "📊 View logs: docker logs -f live-detection"
}

# Function to deploy with Docker Compose
deploy_docker_compose() {
    echo "🐳 Starting Docker Compose deployment..."
    
    check_docker
    
    # Create necessary directories
    mkdir -p screenshots models ssl
    
    # Start all services
    echo "🏃 Starting all services with Docker Compose..."
    docker-compose up -d
    
    echo "✅ Docker Compose deployment started!"
    echo "🌐 Main app: http://localhost:5000"
    echo "📊 Grafana: http://localhost:3000 (admin/admin123)"
    echo "📈 Prometheus: http://localhost:9090"
    echo "📋 View logs: docker-compose logs -f"
}

# Function to deploy to cloud (AWS example)
deploy_cloud() {
    echo "☁️ Cloud Deployment Setup"
    echo "=========================="
    
    echo "📋 This script provides setup instructions for cloud deployment."
    echo "🔧 Please follow these steps manually:"
    echo ""
    echo "1. AWS EC2 Setup:"
    echo "   - Launch EC2 instance (t3.medium or larger)"
    echo "   - Security Group: Allow ports 80, 443, 5000"
    echo "   - IAM Role: S3 access for screenshots"
    echo ""
    echo "2. Connect to instance:"
    echo "   ssh -i your-key.pem ec2-user@your-instance-ip"
    echo ""
    echo "3. Setup environment:"
    echo "   sudo yum update -y"
    echo "   sudo yum install docker git -y"
    echo "   sudo systemctl start docker"
    echo "   sudo systemctl enable docker"
    echo ""
    echo "4. Deploy application:"
    echo "   git clone <your-repo>"
    echo "   cd object-detection"
    echo "   chmod +x deploy.sh"
    echo "   ./deploy.sh --docker"
    echo ""
    echo "5. Setup domain and SSL (optional)"
    echo "   - Use Route 53 for domain"
    echo "   - Use AWS Certificate Manager for SSL"
    echo ""
}

# Function to stop deployment
stop_deployment() {
    echo "🛑 Stopping deployment..."
    
    # Stop Docker containers
    if docker ps | grep -q "live-detection\|object-detection"; then
        echo "🐳 Stopping Docker containers..."
        docker stop $(docker ps -q --filter "name=live-detection\|object-detection")
        docker rm $(docker ps -aq --filter "name=live-detection\|object-detection")
    fi
    
    # Stop Docker Compose
    if [ -f "docker-compose.yml" ]; then
        echo "🐳 Stopping Docker Compose services..."
        docker-compose down
    fi
    
    # Kill local Python processes
    if pgrep -f "web_app.py" > /dev/null; then
        echo "🐍 Stopping Python processes..."
        pkill -f "web_app.py"
        pkill -f "object_detection.py"
    fi
    
    echo "✅ Deployment stopped!"
}

# Function to show status
show_status() {
    echo "📊 Deployment Status"
    echo "===================="
    
    # Check Docker containers
    echo "🐳 Docker Containers:"
    docker ps --filter "name=live-detection\|object-detection" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
    
    # Check Docker Compose
    if [ -f "docker-compose.yml" ]; then
        echo ""
        echo "🐳 Docker Compose Services:"
        docker-compose ps
    fi
    
    # Check Python processes
    echo ""
    echo "🐍 Python Processes:"
    pgrep -f "web_app.py\|object_detection.py" && echo "Running" || echo "Not running"
    
    # Check ports
    echo ""
    echo "🌐 Port Status:"
    netstat -tlnp 2>/dev/null | grep ":5000\|:80\|:3000\|:9090" || echo "No services listening on common ports"
}

# Function to test deployment
test_deployment() {
    echo "🧪 Testing Deployment"
    echo "====================="
    
    # Test web interface
    echo "🌐 Testing web interface..."
    if curl -s http://localhost:5000/health > /dev/null; then
        echo "✅ Web interface is responding"
    else
        echo "❌ Web interface is not responding"
    fi
    
    # Test video stream
    echo "📹 Testing video stream..."
    if curl -s -I http://localhost:5000/video_feed | grep "200 OK" > /dev/null; then
        echo "✅ Video stream is accessible"
    else
        echo "❌ Video stream is not accessible"
    fi
    
    # Test stats endpoint
    echo "📊 Testing stats endpoint..."
    if curl -s http://localhost:5000/stats > /dev/null; then
        echo "✅ Stats endpoint is working"
    else
        echo "❌ Stats endpoint is not working"
    fi
    
    echo "🎯 Deployment test completed!"
}

# Main script logic
case "${1:-local}" in
    "local")
        deploy_local
        ;;
    "docker")
        deploy_docker
        ;;
    "compose"|"docker-compose")
        deploy_docker_compose
        ;;
    "cloud")
        deploy_cloud
        ;;
    "stop")
        stop_deployment
        ;;
    "status")
        show_status
        ;;
    "test")
        test_deployment
        ;;
    "help"|"-h"|"--help")
        echo "Usage: $0 [COMMAND]"
        echo ""
        echo "Commands:"
        echo "  local         - Deploy locally with Flask (default)"
        echo "  docker        - Deploy with single Docker container"
        echo "  compose       - Deploy with Docker Compose (full stack)"
        echo "  cloud         - Show cloud deployment instructions"
        echo "  stop          - Stop all deployments"
        echo "  status        - Show deployment status"
        echo "  test          - Test deployment endpoints"
        echo "  help          - Show this help message"
        echo ""
        echo "Examples:"
        echo "  $0                    # Deploy locally"
        echo "  $0 docker            # Deploy with Docker"
        echo "  $0 compose           # Deploy with Docker Compose"
        echo "  $0 stop              # Stop all services"
        echo ""
        ;;
    *)
        echo "❌ Unknown command: $1"
        echo "Use '$0 help' for available commands"
        exit 1
        ;;
esac

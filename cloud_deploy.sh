#!/bin/bash

# Cloud Deployment Script for Object Detection System
# Supports AWS, GCP, and Azure deployment

set -e

echo "☁️  Cloud Deployment Script for Object Detection System"
echo "======================================================="

# Configuration
PROJECT_NAME="object-detection"
INSTANCE_TYPE="t3.medium"  # AWS
MACHINE_TYPE="e2-medium"   # GCP
VM_SIZE="Standard_B2s"      # Azure

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if required tools are installed
check_dependencies() {
    print_status "Checking dependencies..."
    
    # Check for AWS CLI
    if ! command -v aws &> /dev/null; then
        print_warning "AWS CLI not found. Install with: curl 'https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip' -o 'awscliv2.zip'"
    fi
    
    # Check for GCP CLI
    if ! command -v gcloud &> /dev/null; then
        print_warning "GCP CLI not found. Install with: curl https://sdk.cloud.google.com | bash"
    fi
    
    # Check for Azure CLI
    if ! command -v az &> /dev/null; then
        print_warning "Azure CLI not found. Install with: curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash"
    fi
    
    # Check for Docker
    if ! command -v docker &> /dev/null; then
        print_error "Docker is required but not installed"
        exit 1
    fi
    
    print_status "Dependencies check completed"
}

# AWS Deployment
deploy_aws() {
    print_status "Starting AWS deployment..."
    
    # Check AWS credentials
    if ! aws sts get-caller-identity &> /dev/null; then
        print_error "AWS credentials not configured. Run 'aws configure'"
        exit 1
    fi
    
    # Create security group
    SG_NAME="$PROJECT_NAME-sg"
    print_status "Creating security group: $SG_NAME"
    
    SG_ID=$(aws ec2 create-security-group \
        --group-name "$SG_NAME" \
        --description "Security group for object detection" \
        --query 'GroupId' \
        --output text)
    
    # Add security group rules
    aws ec2 authorize-security-group-ingress \
        --group-id "$SG_ID" \
        --protocol tcp \
        --port 22 \
        --cidr 0.0.0.0/0
    
    aws ec2 authorize-security-group-ingress \
        --group-id "$SG_ID" \
        --protocol tcp \
        --port 5000 \
        --cidr 0.0.0.0/0
    
    aws ec2 authorize-security-group-ingress \
        --group-id "$SG_ID" \
        --protocol tcp \
        --port 80 \
        --cidr 0.0.0.0/0
    
    # Create key pair
    KEY_NAME="$PROJECT_NAME-key"
    print_status "Creating key pair: $KEY_NAME"
    
    if ! aws ec2 describe-key-pairs --key-names "$KEY_NAME" &> /dev/null; then
        aws ec2 create-key-pair \
            --key-name "$KEY_NAME" \
            --query 'KeyMaterial' \
            --output text > "$KEY_NAME.pem"
        
        chmod 400 "$KEY_NAME.pem"
        print_status "Key pair saved as $KEY_NAME.pem"
    fi
    
    # Launch EC2 instance
    print_status "Launching EC2 instance..."
    
    INSTANCE_ID=$(aws ec2 run-instances \
        --image-id ami-0c02fb55956c7d316 \
        --instance-type "$INSTANCE_TYPE" \
        --key-name "$KEY_NAME" \
        --security-group-ids "$SG_ID" \
        --user-data file://cloud-init-aws.sh \
        --query 'Instances[0].InstanceId' \
        --output text)
    
    print_status "Instance launched: $INSTANCE_ID"
    
    # Wait for instance to be running
    print_status "Waiting for instance to be ready..."
    aws ec2 wait instance-running --instance-ids "$INSTANCE_ID"
    
    # Get public IP
    PUBLIC_IP=$(aws ec2 describe-instances \
        --instance-ids "$INSTANCE_ID" \
        --query 'Reservations[0].Instances[0].PublicIpAddress' \
        --output text)
    
    print_status "Instance is ready!"
    print_status "Public IP: $PUBLIC_IP"
    print_status "Access your app at: http://$PUBLIC_IP:5000"
    print_status "SSH command: ssh -i $KEY_NAME.pem ubuntu@$PUBLIC_IP"
    
    # Save deployment info
    cat > aws_deployment_info.txt << EOF
AWS Deployment Information
=========================
Instance ID: $INSTANCE_ID
Public IP: $PUBLIC_IP
SSH Command: ssh -i $KEY_NAME.pem ubuntu@$PUBLIC_IP
App URL: http://$PUBLIC_IP:5000
Security Group: $SG_ID ($SG_ID)
Key Pair: $KEY_NAME.pem

To stop the instance:
aws ec2 terminate-instances --instance-ids $INSTANCE_ID

To get status:
aws ec2 describe-instances --instance-ids $INSTANCE_ID
EOF
    
    print_status "Deployment information saved to aws_deployment_info.txt"
}

# GCP Deployment
deploy_gcp() {
    print_status "Starting GCP deployment..."
    
    # Check GCP credentials
    if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | head -n1 | grep -q "@"; then
        print_error "GCP credentials not configured. Run 'gcloud auth login'"
        exit 1
    fi
    
    # Get project ID
    PROJECT_ID=$(gcloud config get-value project)
    if [ -z "$PROJECT_ID" ]; then
        print_error "GCP project not set. Run 'gcloud config set project YOUR_PROJECT_ID'"
        exit 1
    fi
    
    print_status "Using GCP project: $PROJECT_ID"
    
    # Create firewall rules
    print_status "Creating firewall rules..."
    
    gcloud compute firewall-rules create "$PROJECT_NAME-http" \
        --allow tcp:80,tcp:5000 \
        --source-ranges 0.0.0.0/0 \
        --target-tags "$PROJECT_NAME-web" \
        --description "Allow HTTP and app traffic"
    
    gcloud compute firewall-rules create "$PROJECT_NAME-ssh" \
        --allow tcp:22 \
        --source-ranges 0.0.0.0/0 \
        --target-tags "$PROJECT_NAME-ssh" \
        --description "Allow SSH"
    
    # Create compute instance
    INSTANCE_NAME="$PROJECT_NAME-server"
    ZONE="us-central1-a"
    
    print_status "Creating compute instance: $INSTANCE_NAME"
    
    gcloud compute instances create "$INSTANCE_NAME" \
        --zone="$ZONE" \
        --machine-type="$MACHINE_TYPE" \
        --image-family=ubuntu-2004-lts \
        --image-project=ubuntu-os-cloud \
        --tags="$PROJECT_NAME-web,$PROJECT_NAME-ssh" \
        --metadata-from-file=startup-script=cloud-init-gcp.sh \
        --scopes=cloud-platform
    
    # Get external IP
    EXTERNAL_IP=$(gcloud compute instances describe "$INSTANCE_NAME" \
        --zone="$ZONE" \
        --format='get(networkInterfaces[0].accessConfigs[0].natIP)')
    
    print_status "Instance is ready!"
    print_status "External IP: $EXTERNAL_IP"
    print_status "Access your app at: http://$EXTERNAL_IP:5000"
    print_status "SSH command: gcloud compute ssh $INSTANCE_NAME --zone=$ZONE"
    
    # Save deployment info
    cat > gcp_deployment_info.txt << EOF
GCP Deployment Information
=========================
Instance Name: $INSTANCE_NAME
Zone: $ZONE
External IP: $EXTERNAL_IP
Project ID: $PROJECT_ID
App URL: http://$EXTERNAL_IP:5000
SSH Command: gcloud compute ssh $INSTANCE_NAME --zone=$ZONE

To stop the instance:
gcloud compute instances delete $INSTANCE_NAME --zone=$ZONE

To get status:
gcloud compute instances describe $INSTANCE_NAME --zone=$ZONE
EOF
    
    print_status "Deployment information saved to gcp_deployment_info.txt"
}

# Azure Deployment
deploy_azure() {
    print_status "Starting Azure deployment..."
    
    # Check Azure login
    if ! az account show &> /dev/null; then
        print_error "Azure not logged in. Run 'az login'"
        exit 1
    fi
    
    # Get subscription
    SUBSCRIPTION_ID=$(az account show --query 'id' -o tsv)
    RESOURCE_GROUP="$PROJECT_NAME-rg"
    LOCATION="eastus"
    VM_NAME="$PROJECT_NAME-vm"
    
    print_status "Using subscription: $SUBSCRIPTION_ID"
    
    # Create resource group
    print_status "Creating resource group: $RESOURCE_GROUP"
    
    az group create \
        --name "$RESOURCE_GROUP" \
        --location "$LOCATION"
    
    # Create VM
    print_status "Creating virtual machine: $VM_NAME"
    
    az vm create \
        --resource-group "$RESOURCE_GROUP" \
        --name "$VM_NAME" \
        --image Canonical:0001-com-ubuntu-server-focal:20_04-lts-gen2:latest \
        --size "$VM_SIZE" \
        --admin-username azureuser \
        --generate-ssh-keys \
        --custom-data cloud-init-azure.sh
    
    # Open ports
    print_status "Opening firewall ports..."
    
    az vm open-port \
        --resource-group "$RESOURCE_GROUP" \
        --name "$VM_NAME" \
        --port 5000
    
    az vm open-port \
        --resource-group "$RESOURCE_GROUP" \
        --name "$VM_NAME" \
        --port 80
    
    # Get public IP
    PUBLIC_IP=$(az vm show \
        --resource-group "$RESOURCE_GROUP" \
        --name "$VM_NAME" \
        --show-details \
        --query 'publicIps' \
        -o tsv)
    
    print_status "VM is ready!"
    print_status "Public IP: $PUBLIC_IP"
    print_status "Access your app at: http://$PUBLIC_IP:5000"
    print_status "SSH command: ssh azureuser@$PUBLIC_IP"
    
    # Save deployment info
    cat > azure_deployment_info.txt << EOF
Azure Deployment Information
===========================
Resource Group: $RESOURCE_GROUP
Location: $LOCATION
VM Name: $VM_NAME
Public IP: $PUBLIC_IP
App URL: http://$PUBLIC_IP:5000
SSH Command: ssh azureuser@$PUBLIC_IP

To stop the VM:
az vm delete --resource-group $RESOURCE_GROUP --name $VM_NAME --yes

To delete resource group:
az group delete --name $RESOURCE_GROUP --yes

To get status:
az vm show --resource-group $RESOURCE_GROUP --name $VM_NAME
EOF
    
    print_status "Deployment information saved to azure_deployment_info.txt"
}

# Create cloud-init scripts
create_cloud_init_scripts() {
    print_status "Creating cloud-init scripts..."
    
    # AWS cloud-init
    cat > cloud-init-aws.sh << 'EOF'
#!/bin/bash
# Cloud-init script for AWS EC2

# Update system
apt-get update -y
apt-get upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
usermod -aG docker ubuntu

# Install Docker Compose
curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Install Git
apt-get install -y git

# Clone repository
cd /home/ubuntu
git clone https://github.com/Shivateja-31/object-detection.git
cd object-detection

# Deploy with Docker Compose
docker-compose up -d

# Setup auto-start
echo "cd /home/ubuntu/object-detection && docker-compose up -d" >> /etc/rc.local
chmod +x /etc/rc.local

# Create status script
cat > /home/ubuntu/status.sh << 'EOS'
#!/bin/bash
echo "=== Object Detection System Status ==="
echo "Docker containers:"
docker-compose ps
echo ""
echo "Service URLs:"
echo "Main App: http://$(curl -s ifconfig.me):5000"
echo "Grafana: http://$(curl -s ifconfig.me):3000"
echo "Prometheus: http://$(curl -s ifconfig.me):9090"
EOS

chmod +x /home/ubuntu/status.sh
EOF

    # GCP cloud-init
    cat > cloud-init-gcp.sh << 'EOF'
#!/bin/bash
# Cloud-init script for GCP Compute Engine

# Update system
apt-get update -y
apt-get upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
usermod -aG docker ubuntu

# Install Docker Compose
curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Install Git
apt-get install -y git

# Clone repository
cd /home/ubuntu
git clone https://github.com/Shivateja-31/object-detection.git
cd object-detection

# Deploy with Docker Compose
docker-compose up -d

# Setup auto-start
echo "cd /home/ubuntu/object-detection && docker-compose up -d" >> /etc/rc.local
chmod +x /etc/rc.local
EOF

    # Azure cloud-init
    cat > cloud-init-azure.sh << 'EOF'
#!/bin/bash
# Cloud-init script for Azure VM

# Update system
apt-get update -y
apt-get upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
usermod -aG docker azureuser

# Install Docker Compose
curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Install Git
apt-get install -y git

# Clone repository
cd /home/azureuser
git clone https://github.com/Shivateja-31/object-detection.git
cd object-detection

# Deploy with Docker Compose
docker-compose up -d

# Setup auto-start
echo "cd /home/azureuser/object-detection && docker-compose up -d" >> /etc/rc.local
chmod +x /etc/rc.local
EOF
    
    print_status "Cloud-init scripts created"
}

# Main deployment function
main() {
    echo "Select deployment platform:"
    echo "1) AWS EC2"
    echo "2) Google Cloud Platform"
    echo "3) Microsoft Azure"
    echo "4) Exit"
    read -p "Enter your choice (1-4): " choice
    
    case $choice in
        1)
            check_dependencies
            create_cloud_init_scripts
            deploy_aws
            ;;
        2)
            check_dependencies
            create_cloud_init_scripts
            deploy_gcp
            ;;
        3)
            check_dependencies
            create_cloud_init_scripts
            deploy_azure
            ;;
        4)
            print_status "Exiting..."
            exit 0
            ;;
        *)
            print_error "Invalid choice"
            exit 1
            ;;
    esac
    
    print_status "Deployment completed successfully!"
    print_status "Check the deployment info files for connection details."
}

# Help function
show_help() {
    echo "Cloud Deployment Script for Object Detection System"
    echo ""
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  aws     Deploy to AWS EC2"
    echo "  gcp     Deploy to Google Cloud Platform"
    echo "  azure   Deploy to Microsoft Azure"
    echo "  help    Show this help message"
    echo ""
    echo "Requirements:"
    echo "  - Docker installed locally"
    echo "  - Cloud CLI tools installed and configured"
    echo "  - Sufficient cloud account permissions"
    echo ""
    echo "Examples:"
    echo "  $0 aws      # Deploy to AWS"
    echo "  $0 gcp      # Deploy to GCP"
    echo "  $0 azure    # Deploy to Azure"
}

# Handle command line arguments
case "${1:-}" in
    "aws")
        check_dependencies
        create_cloud_init_scripts
        deploy_aws
        ;;
    "gcp")
        check_dependencies
        create_cloud_init_scripts
        deploy_gcp
        ;;
    "azure")
        check_dependencies
        create_cloud_init_scripts
        deploy_azure
        ;;
    "help"|"-h"|"--help")
        show_help
        ;;
    "")
        main
        ;;
    *)
        print_error "Unknown option: $1"
        show_help
        exit 1
        ;;
esac

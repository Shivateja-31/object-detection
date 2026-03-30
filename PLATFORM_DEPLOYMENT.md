# Platform Deployment Guide for Object Detection System

## 🚀 Deployment Options Overview

Your object detection system has special requirements:
- **Camera/Webcam access**
- **GPU acceleration (recommended)**
- **Real-time processing**
- **OpenCV dependencies**

Here are the best deployment platforms for this type of application:

---

## 🏠 **Local/On-Premise Deployment** (Recommended)

### Option 1: Local Machine
```bash
# Clone your repository
git clone https://github.com/Shivateja-31/object-detection.git
cd object-detection

# Install dependencies
pip install -r requirements.txt

# Run locally
python object_detection.py

# Or run web version
pip install -r requirements-web.txt
python web_app.py
```

### Option 2: Local Server
```bash
# Set up on a local machine with webcam
# Use the deployment script
chmod +x deploy.sh
./deploy.sh docker-compose
```

**✅ Pros:** Full camera access, no latency, no cloud costs  
**❌ Cons:** Requires hardware maintenance

---

## 🐳 **Docker Deployment** (Most Flexible)

### Single Container
```bash
# Build and run
docker build -t object-detection .
docker run -p 5000:5000 --device /dev/video0:/dev/video0 object-detection
```

### Docker Compose (Full Stack)
```bash
# Deploy with monitoring
docker-compose up -d

# Access services:
# Main App: http://localhost:5000
# Grafana: http://localhost:3000
# Prometheus: http://localhost:9090
```

**✅ Pros:** Portable, scalable, includes monitoring  
**❌ Cons:** Requires Docker host with camera access

---

## ☁️ **Cloud Deployment Options**

### 1. AWS (Amazon Web Services)

#### AWS EC2 + Docker
```bash
# Launch EC2 instance with GPU
# Ubuntu 20.04 or 22.04
# At least t3.medium (2GB RAM, 2 CPU)

# SSH into instance
ssh -i your-key.pem ubuntu@your-instance-ip

# Setup
sudo apt update
sudo apt install docker.io docker-compose -y
sudo usermod -aG docker ubuntu

# Clone and deploy
git clone https://github.com/Shivateja-31/object-detection.git
cd object-detection
docker-compose up -d
```

#### AWS Lambda (Serverless API)
**⚠️ Limited:** No camera access, only for image processing

```python
# lambda_function.py
import json
import cv2
import numpy as np
from ultralytics import YOLO

model = YOLO('yolov8n.pt')

def lambda_handler(event, context):
    # Process uploaded image
    image_data = base64.b64decode(event['image'])
    nparr = np.frombuffer(image_data, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    results = model(frame)
    
    return {
        'statusCode': 200,
        'body': json.dumps({'detections': results})
    }
```

#### AWS ECS (Elastic Container Service)
```bash
# Build and push to ECR
aws ecr create-repository --repository-name object-detection
docker build -t object-detection .
docker tag object-detection:latest your-account.dkr.ecr.region.amazonaws.com/object-detection:latest
docker push your-account.dkr.ecr.region.amazonaws.com/object-detection:latest

# Deploy to ECS
aws ecs create-cluster --cluster-name object-detection-cluster
# ... (use AWS console for full setup)
```

### 2. Google Cloud Platform

#### Google Cloud Run
```bash
# Build container
gcloud builds submit --tag gcr.io/your-project/object-detection

# Deploy to Cloud Run
gcloud run deploy object-detection \
  --image gcr.io/your-project/object-detection \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

#### Google Compute Engine
```bash
# Similar to AWS EC2
gcloud compute instances create object-detection-vm \
  --machine-type=e2-medium \
  --image-family=ubuntu-2004-lts \
  --accelerator-type=nvidia-tesla-t4 \
  --metadata='install-nvidia-driver=True'
```

### 3. Microsoft Azure

#### Azure Container Instances
```bash
# Create container instance
az container create \
  --resource-group object-detection-rg \
  --name object-detection \
  --image your-registry/object-detection:latest \
  --cpu 2 \
  --memory 4 \
  --ports 5000
```

#### Azure Virtual Machine
```bash
# Create VM with GPU
az vm create \
  --resource-group object-detection-rg \
  --name object-detection-vm \
  --image Canonical:0001-com-ubuntu-server-focal:20_04-lts-gen2:latest \
  --size Standard_NC4as_T4_v3 \
  --admin-username azureuser
```

---

## 🚫 **Platforms That WON'T Work**

### Vercel
❌ **Not Suitable:** 
- No camera/webcam access
- No GPU support
- Limited to 10-second function execution
- No OpenCV support

### Netlify
❌ **Not Suitable:**
- Static site hosting only
- No backend processing
- No camera access

### Heroku (Free Tier)
❌ **Limited:**
- No camera access on free tier
- No GPU support
- Limited resources

---

## 🌐 **Web-Specific Deployment (Camera API)**

For browser-based camera access, modify your app to use WebRTC:

### Browser Camera Version
```javascript
// In your web app
navigator.mediaDevices.getUserMedia({ video: true })
  .then(stream => {
    // Process video frames in browser
    // Send frames to backend for detection
  })
  .catch(err => console.error('Camera access denied:', err));
```

### Backend API Modification
```python
# Modify web_app.py to accept uploaded frames
@app.route('/detect', methods=['POST'])
def detect_frame():
    file = request.files['frame']
    frame = cv2.imdecode(np.frombuffer(file.read(), np.uint8), cv2.IMREAD_COLOR)
    results = detector.process_frame(frame)
    return jsonify(results)
```

---

## 📱 **Mobile Deployment**

### React Native App
```javascript
// Use react-native-vision-camera
import { Camera, useCameraDevices } from 'react-native-vision-camera';

export default function App() {
  const devices = useCameraDevices();
  const device = devices.back;

  if (!device) return <LoadingView />;
  
  return (
    <Camera
      style={StyleSheet.absoluteFill}
      device={device}
      isActive={true}
      // Send frames to your backend API
    />
  );
}
```

### Flutter App
```dart
// Use camera package
import 'package:camera/camera.dart';

void main() async {
  cameras = await availableCameras();
  runApp(MyApp());
}
```

---

## 🎯 **Recommended Deployment Strategy**

### For Development/Testing
1. **Local deployment** with webcam
2. **Docker Compose** for full stack testing

### For Production
1. **Cloud VM** (AWS EC2, GCP Compute Engine, Azure VM)
2. **Docker containerized** deployment
3. **Load balancer** for multiple instances
4. **Monitoring** with Prometheus/Grafana

### For Web-Only Access
1. **Browser camera API** + **Backend API**
2. **WebRTC** for real-time streaming
3. **CDN** for static assets

---

## 🚀 **Quick Start Deployment Commands**

### AWS EC2 Deployment
```bash
#!/bin/bash
# deploy_aws.sh

# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Clone repository
git clone https://github.com/Shivateja-31/object-detection.git
cd object-detection

# Deploy
docker-compose up -d

# Setup auto-start
sudo systemctl enable docker
echo "docker-compose up -d" | sudo tee -a /etc/rc.local
```

### Google Cloud Deployment
```bash
#!/bin/bash
# deploy_gcp.sh

# Create instance with GPU
gcloud compute instances create object-detection-server \
  --machine-type=n1-standard-2 \
  --accelerator-type=nvidia-tesla-t4 \
  --image-family=ubuntu-2004-lts \
  --metadata=startup-script='#!/bin/bash
    apt-get update
    apt-get install -y docker.io docker-compose
    usermod -aG docker ubuntu
    curl -fsSL https://github.com/Shivateja-31/object-detection.git | git clone
    cd object-detection
    docker-compose up -d'
```

---

## 📊 **Performance Comparison**

| Platform | Camera Access | GPU Support | Cost | Complexity |
|----------|---------------|-------------|-------|------------|
| Local Machine | ✅ | ✅ | Free | Low |
| Docker | ✅ | ✅ | Free | Medium |
| AWS EC2 | ✅ | ✅ | $$ | Medium |
| Google Cloud | ✅ | ✅ | $$ | Medium |
| Azure VM | ✅ | ✅ | $$ | Medium |
| Vercel | ❌ | ❌ | Free | Low |
| Netlify | ❌ | ❌ | Free | Low |

---

## 🔧 **Troubleshooting Common Issues**

### Camera Access Issues
```bash
# Check camera permissions
ls -l /dev/video*
# Add user to video group
sudo usermod -aG video $USER
```

### Docker Camera Issues
```bash
# Pass camera device to container
docker run --device /dev/video0:/dev/video0 object-detection
```

### GPU Issues
```bash
# Check NVIDIA driver
nvidia-smi
# Install NVIDIA Docker
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
```

---

## 🎯 **Final Recommendation**

For your object detection system, I recommend:

1. **Development**: Local Docker deployment
2. **Production**: Cloud VM with Docker (AWS EC2/GCP)
3. **Web Access**: Browser camera API + backend API
4. **Mobile**: React Native/Flutter app

**Start with local deployment, then scale to cloud based on your needs!**

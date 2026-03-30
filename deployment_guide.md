# Live Deployment Guide for Real-Time Object Detection

This guide covers multiple deployment scenarios for production use of your object detection system.

## 🚀 Deployment Options

### 1. Web Application Deployment (Flask/FastAPI)

#### Setup
```bash
pip install flask flask-cors
# or
pip install fastapi uvicorn
```

#### Flask Web App Example
```python
from flask import Flask, Response, render_template_string
import cv2
import json

app = Flask(__name__)

# HTML Template
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Live Object Detection</title>
    <style>
        body { font-family: Arial; margin: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        .video-container { text-align: center; }
        img { max-width: 100%; border: 2px solid #333; }
        .stats { background: #f0f0f0; padding: 10px; margin: 10px 0; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎯 Live Object Detection System</h1>
        <div class="video-container">
            <img src="/video_feed" alt="Live Detection Feed">
        </div>
        <div class="stats" id="stats">
            FPS: <span id="fps">0</span> | 
            Objects: <span id="objects">0</span>
        </div>
    </div>
    <script>
        setInterval(() => {
            fetch('/stats')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('fps').textContent = data.fps;
                    document.getElementById('objects').textContent = data.objects;
                });
        }, 1000);
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/stats')
def get_stats():
    return jsonify({
        'fps': detector.current_fps,
        'objects': len(detector.current_detections)
    })

def generate_frames():
    while True:
        frame, detections = detector.get_frame_with_detections()
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
```

#### Run Web Deployment
```bash
python web_app.py
# Access at: http://localhost:5000
```

---

### 2. Docker Container Deployment

#### Create Dockerfile
```dockerfile
FROM python:3.9-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port
EXPOSE 5000

# Run the application
CMD ["python", "web_app.py"]
```

#### docker-compose.yml
```yaml
version: '3.8'
services:
  object-detection:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - ./models:/app/models
      - ./logs:/app/logs
    environment:
      - MODEL_SIZE=nano
      - CONFIDENCE_THRESHOLD=0.5
    devices:
      - /dev/video0:/dev/video0  # Webcam access
    restart: unless-stopped
```

#### Deploy with Docker
```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

---

### 3. Cloud Deployment (AWS/GCP/Azure)

#### AWS EC2 Deployment
```bash
# 1. Launch EC2 instance with GPU support
# 2. SSH into instance
ssh -i your-key.pem ec2-user@your-instance-ip

# 3. Setup environment
sudo yum update -y
sudo yum install python3 python3-pip -y
pip3 install virtualenv
virtualenv venv
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run with screen for persistence
screen -S detection
python object_detection.py --source 0

# Detach: Ctrl+A, D
# Reattach: screen -r detection
```

#### AWS Lambda Deployment (Serverless)
```python
import json
import boto3
import cv2
import numpy as np
from ultralytics import YOLO
import base64

# Initialize model (cold start)
model = YOLO('yolov8n.pt')

def lambda_handler(event, context):
    try:
        # Get image from event
        image_data = base64.b64decode(event['image'])
        nparr = np.frombuffer(image_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Run detection
        results = model(frame)
        
        # Process results
        detections = []
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    detection = {
                        'class': model.names[int(box.cls[0])],
                        'confidence': float(box.conf[0]),
                        'bbox': box.xyxy[0].tolist()
                    }
                    detections.append(detection)
        
        return {
            'statusCode': 200,
            'body': json.dumps({'detections': detections})
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
```

---

### 4. Kubernetes Deployment

#### k8s-deployment.yaml
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: object-detection
spec:
  replicas: 3
  selector:
    matchLabels:
      app: object-detection
  template:
    metadata:
      labels:
        app: object-detection
    spec:
      containers:
      - name: detection
        image: your-registry/object-detection:latest
        ports:
        - containerPort: 5000
        env:
        - name: MODEL_SIZE
          value: "nano"
        - name: CONFIDENCE_THRESHOLD
          value: "0.5"
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
---
apiVersion: v1
kind: Service
metadata:
  name: object-detection-service
spec:
  selector:
    app: object-detection
  ports:
  - port: 80
    targetPort: 5000
  type: LoadBalancer
```

#### Deploy to Kubernetes
```bash
# Apply deployment
kubectl apply -f k8s-deployment.yaml

# Check status
kubectl get pods
kubectl get services

# Get external IP
kubectl get service object-detection-service
```

---

### 5. Edge Device Deployment (Raspberry Pi/Jetson)

#### Raspberry Pi Setup
```bash
# 1. Flash Raspberry Pi OS
# 2. Enable camera and SSH
# 3. Connect and setup

# Install dependencies
sudo apt update
sudo apt install python3-pip python3-opencv -y
pip3 install -r requirements.txt

# Run optimized version
python3 object_detection.py --model nano --confidence 0.6
```

#### NVIDIA Jetson Setup
```bash
# Use JetPack SDK
# Install optimized versions
pip3 install torch torchvision --index-url https://download.pytorch.org/whl/cu118
pip3 install ultralytics opencv-python

# Run with GPU acceleration
python3 object_detection.py --model small --device 0
```

---

### 6. Production Monitoring Setup

#### Monitoring with Prometheus
```python
from prometheus_client import start_http_server, Counter, Gauge
import time

# Metrics
detection_counter = Counter('detections_total', 'Total detections')
fps_gauge = Gauge('fps_current', 'Current FPS')
objects_gauge = Gauge('objects_detected', 'Objects currently detected')

# Start metrics server
start_http_server(8000)

# In your detection loop:
fps_gauge.set(detector.current_fps)
objects_gauge.set(len(detector.current_detections))
detection_counter.inc()
```

#### Health Check Endpoint
```python
@app.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'model_loaded': detector.model is not None,
        'camera_active': detector.cap.isOpened() if detector.cap else False,
        'fps': detector.current_fps
    })
```

---

### 7. Load Balancing & Scaling

#### Nginx Configuration
```nginx
upstream detection_servers {
    server 127.0.0.1:5000;
    server 127.0.0.1:5001;
    server 127.0.0.1:5002;
}

server {
    listen 80;
    location / {
        proxy_pass http://detection_servers;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    location /video_feed {
        proxy_pass http://detection_servers;
        proxy_cache off;
        proxy_buffering off;
    }
}
```

---

### 8. Security & Authentication

#### Add API Keys
```python
from functools import wraps

API_KEY = "your-secret-key"

def require_api_key(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if request.headers.get('X-API-Key') != API_KEY:
            return jsonify({'error': 'Invalid API key'}), 401
        return f(*args, **kwargs)
    return decorated_function

@app.route('/video_feed')
@require_api_key
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')
```

---

## 🎯 Quick Deployment Commands

### Local Development
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run locally
python object_detection.py

# 3. Run web version
pip install flask
python web_app.py
```

### Docker Deployment
```bash
# 1. Build image
docker build -t object-detection .

# 2. Run container
docker run -p 5000:5000 --device /dev/video0:/dev/video0 object-detection

# 3. Or use docker-compose
docker-compose up -d
```

### Cloud Deployment
```bash
# 1. Setup cloud instance
# 2. Clone repository
git clone <your-repo>
cd object-detection

# 3. Install and run
pip install -r requirements.txt
python web_app.py
```

---

## 📊 Performance Optimization

### Production Settings
```python
# For high-performance production
detector = RealTimeObjectDetection(
    model_size='nano',  # Fastest model
    confidence_threshold=0.6,  # Filter weak detections
    source=0
)

# Optimize OpenCV
detector.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
detector.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
detector.cap.set(cv2.CAP_PROP_FPS, 30)
```

### GPU Acceleration
```python
# Use GPU if available
device = 'cuda' if torch.cuda.is_available() else 'cpu'
model = YOLO('yolov8n.pt').to(device)
```

---

## 🔧 Troubleshooting

### Common Issues
1. **Camera Access**: Ensure `/dev/video0` permissions
2. **Memory Issues**: Use smaller models or reduce resolution
3. **Network Issues**: Check firewall settings for web deployment
4. **Docker Issues**: Mount camera device properly

### Monitoring
```bash
# Check system resources
htop
nvidia-smi  # For GPU

# Check logs
docker-compose logs -f
tail -f /var/log/detection.log
```

This deployment guide covers everything from local testing to enterprise-scale cloud deployment!

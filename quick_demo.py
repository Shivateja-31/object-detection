"""
Quick Demo of Live Object Detection System
Shows deployment capabilities without webcam
"""

import cv2
import numpy as np
from ultralytics import YOLO
import time
import threading
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse

class DetectionDemo:
    def __init__(self):
        self.model = YOLO('yolov8n.pt')
        self.current_fps = 0
        self.detections = []
        self.frame_count = 0
        self.start_time = time.time()
        
    def create_demo_frame(self):
        """Create a demo frame with simulated objects"""
        # Create colorful background
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[:] = (20, 20, 40)  # Dark blue background
        
        # Add some geometric shapes to simulate objects
        # Rectangle (simulating person)
        cv2.rectangle(frame, (100, 150), (200, 350), (0, 255, 0), -1)
        cv2.putText(frame, "PERSON", (120, 250), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        
        # Circle (simulating ball)
        cv2.circle(frame, (400, 200), 50, (255, 0, 0), -1)
        cv2.putText(frame, "BALL", (370, 205), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Triangle (simulating traffic cone)
        pts = np.array([[500, 350], [450, 450], [550, 450]], np.int32)
        cv2.fillPoly(frame, [pts], (0, 165, 255))
        cv2.putText(frame, "CONE", (470, 440), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        
        return frame
    
    def process_frame(self, frame):
        """Process frame with YOLO detection"""
        results = self.model(frame, conf=0.5, verbose=False)
        
        detections = []
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    confidence = box.conf[0].cpu().numpy()
                    class_id = int(box.cls[0].cpu().numpy())
                    class_name = self.model.names[class_id]
                    
                    detections.append({
                        'bbox': (int(x1), int(y1), int(x2), int(y2)),
                        'confidence': float(confidence),
                        'class_name': class_name
                    })
        
        return frame, detections
    
    def draw_detections(self, frame, detections):
        """Draw detections on frame"""
        for detection in detections:
            bbox = detection['bbox']
            confidence = detection['confidence']
            class_name = detection['class_name']
            
            # Draw green bounding box
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), 
                         (0, 255, 0), 2)
            
            # Add label
            label = f"{class_name} {confidence:.2f}"
            cv2.putText(frame, label, (bbox[0], bbox[1] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        return frame
    
    def update_fps(self):
        """Update FPS counter"""
        self.frame_count += 1
        current_time = time.time()
        
        if current_time - self.start_time >= 1.0:
            self.current_fps = self.frame_count / (current_time - self.start_time)
            self.frame_count = 0
            self.start_time = current_time
    
    def draw_ui(self, frame):
        """Draw UI elements"""
        # Title
        cv2.putText(frame, "Real-Time Object Detection System", (150, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        
        # FPS
        cv2.putText(frame, f"FPS: {self.current_fps:.1f}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # Model info
        cv2.putText(frame, "Model: YOLOv8-Nano", (10, 55),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # Demo notice
        cv2.putText(frame, "DEMO MODE - Simulated Objects", (150, 450),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        
        return frame

class DemoHTTPHandler(BaseHTTPRequestHandler):
    def __init__(self, demo, *args, **kwargs):
        self.demo = demo
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        if self.path == '/':
            self.send_html_response()
        elif self.path == '/video_feed':
            self.send_video_feed()
        elif self.path == '/stats':
            self.send_stats()
        elif self.path == '/detections':
            self.send_detections()
        else:
            self.send_404()
    
    def send_html_response(self):
        html = """
<!DOCTYPE html>
<html>
<head>
    <title>Live Object Detection Demo</title>
    <style>
        body { font-family: Arial; margin: 20px; background: #1a1a1a; color: white; }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { text-align: center; margin-bottom: 30px; }
        .video-container { text-align: center; margin-bottom: 20px; }
        img { max-width: 100%; border: 3px solid #4CAF50; border-radius: 10px; }
        .stats { background: #333; padding: 20px; border-radius: 10px; }
        .stat-item { display: inline-block; margin: 10px; padding: 10px; background: #4CAF50; border-radius: 5px; }
        .detections { background: #333; padding: 20px; border-radius: 10px; margin-top: 20px; }
        .detection-item { background: #555; padding: 10px; margin: 5px 0; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎯 Live Object Detection System - DEMO</h1>
            <p>Real-time AI-powered object detection powered by YOLOv8</p>
        </div>
        
        <div class="video-container">
            <img src="/video_feed" alt="Detection Feed">
        </div>
        
        <div class="stats">
            <h3>📊 Live Statistics</h3>
            <div class="stat-item">FPS: <span id="fps">0</span></div>
            <div class="stat-item">Objects: <span id="objects">0</span></div>
            <div class="stat-item">Model: YOLOv8-Nano</div>
        </div>
        
        <div class="detections">
            <h3>🔍 Current Detections</h3>
            <div id="detections-list">
                <p>Loading detections...</p>
            </div>
        </div>
    </div>
    
    <script>
        setInterval(() => {
            fetch('/stats')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('fps').textContent = data.fps.toFixed(1);
                    document.getElementById('objects').textContent = data.objects;
                });
            
            fetch('/detections')
                .then(response => response.json())
                .then(data => {
                    const list = document.getElementById('detections-list');
                    if (data.detections.length > 0) {
                        list.innerHTML = data.detections.map(d => 
                            '<div class="detection-item">' + d.class_name + ' - ' + d.confidence.toFixed(2) + '</div>'
                        ).join('');
                    } else {
                        list.innerHTML = '<p>No objects detected</p>';
                    }
                });
        }, 1000);
    </script>
</body>
</html>
        """
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode())
    
    def send_video_feed(self):
        def generate_frames():
            while True:
                frame = self.demo.create_demo_frame()
                processed_frame, detections = self.demo.process_frame(frame)
                output_frame = self.demo.draw_detections(processed_frame, detections)
                output_frame = self.demo.draw_ui(output_frame)
                
                self.demo.detections = detections
                self.demo.update_fps()
                
                ret, buffer = cv2.imencode('.jpg', output_frame)
                if ret:
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                time.sleep(0.1)  # 10 FPS for demo
        
        self.send_response(200)
        self.send_header('Content-type', 'multipart/x-mixed-replace; boundary=frame')
        self.end_headers()
        
        for frame in generate_frames():
            self.wfile.write(frame)
            self.wfile.flush()
    
    def send_stats(self):
        stats = {
            'fps': self.demo.current_fps,
            'objects': len(self.demo.detections),
            'model': 'YOLOv8-Nano'
        }
        self.send_json_response(stats)
    
    def send_detections(self):
        detections_data = {
            'detections': [
                {
                    'class_name': det['class_name'],
                    'confidence': det['confidence']
                }
                for det in self.demo.detections
            ]
        }
        self.send_json_response(detections_data)
    
    def send_json_response(self, data):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def send_404(self):
        self.send_response(404)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(b'404 Not Found')

def run_demo_server():
    """Run the demo server"""
    demo = DetectionDemo()
    
    # Create HTTP server
    def handler(*args, **kwargs):
        DemoHTTPHandler(demo, *args, **kwargs)
    
    server = HTTPServer(('localhost', 8080), handler)
    print("🚀 Demo server starting...")
    print("🌐 Open http://localhost:8080 in your browser")
    print("🎯 This is a simulated demo with geometric shapes")
    print("📹 Real deployment requires webcam access")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Demo server stopped")
        server.shutdown()

if __name__ == "__main__":
    print("=" * 60)
    print("🎯 LIVE OBJECT DETECTION DEMO")
    print("=" * 60)
    print("This demo shows the web interface without requiring a webcam")
    print("Real deployment uses actual camera feed")
    print("")
    
    run_demo_server()

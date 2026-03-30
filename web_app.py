"""
Web Application for Live Object Detection
Deploy as Flask web service for browser-based access
"""

from flask import Flask, Response, render_template_string, jsonify, request
from flask_cors import CORS
import cv2
import json
import threading
import time
from object_detection import RealTimeObjectDetection
import os

app = Flask(__name__)
CORS(app)

# Global detector instance
detector = None
detection_thread = None
frame_lock = threading.Lock()
latest_frame = None
latest_detections = []
is_running = False

# HTML Template for the web interface
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🎯 Live Object Detection System</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: #333;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        
        .main-content {
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 20px;
            margin-bottom: 20px;
        }
        
        .video-container {
            background: white;
            border-radius: 15px;
            padding: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        
        .video-stream {
            width: 100%;
            border-radius: 10px;
            border: 3px solid #4CAF50;
            background: #000;
        }
        
        .controls-panel {
            background: white;
            border-radius: 15px;
            padding: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            margin-bottom: 20px;
        }
        
        .stat-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 15px;
            border-radius: 10px;
            text-align: center;
        }
        
        .stat-value {
            font-size: 2em;
            font-weight: bold;
            margin-bottom: 5px;
        }
        
        .stat-label {
            font-size: 0.9em;
            opacity: 0.9;
        }
        
        .control-group {
            margin-bottom: 20px;
        }
        
        .control-group label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
            color: #555;
        }
        
        .control-group select,
        .control-group input {
            width: 100%;
            padding: 10px;
            border: 2px solid #ddd;
            border-radius: 5px;
            font-size: 16px;
        }
        
        .btn {
            width: 100%;
            padding: 12px;
            border: none;
            border-radius: 5px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            transition: all 0.3s ease;
            margin-bottom: 10px;
        }
        
        .btn-primary {
            background: #4CAF50;
            color: white;
        }
        
        .btn-primary:hover {
            background: #45a049;
            transform: translateY(-2px);
        }
        
        .btn-danger {
            background: #f44336;
            color: white;
        }
        
        .btn-danger:hover {
            background: #da190b;
            transform: translateY(-2px);
        }
        
        .btn-secondary {
            background: #2196F3;
            color: white;
        }
        
        .btn-secondary:hover {
            background: #0b7dda;
            transform: translateY(-2px);
        }
        
        .detections-list {
            background: white;
            border-radius: 15px;
            padding: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            max-height: 400px;
            overflow-y: auto;
        }
        
        .detection-item {
            background: #f8f9fa;
            padding: 10px;
            margin-bottom: 10px;
            border-radius: 8px;
            border-left: 4px solid #4CAF50;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .detection-name {
            font-weight: bold;
            color: #333;
        }
        
        .detection-confidence {
            background: #4CAF50;
            color: white;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 0.9em;
        }
        
        .status-indicator {
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
        }
        
        .status-online {
            background: #4CAF50;
            animation: pulse 2s infinite;
        }
        
        .status-offline {
            background: #f44336;
        }
        
        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.5; }
            100% { opacity: 1; }
        }
        
        .footer {
            text-align: center;
            color: white;
            margin-top: 30px;
            opacity: 0.8;
        }
        
        @media (max-width: 768px) {
            .main-content {
                grid-template-columns: 1fr;
            }
            
            .stats-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎯 Live Object Detection System</h1>
            <p>Real-time AI-powered object detection powered by YOLOv8</p>
        </div>
        
        <div class="main-content">
            <div class="video-container">
                <img id="videoStream" class="video-stream" src="/video_feed" alt="Live Detection Feed">
                <div style="text-align: center; margin-top: 10px; color: #666;">
                    <span class="status-indicator status-online" id="statusIndicator"></span>
                    <span id="statusText">Live Stream Active</span>
                </div>
            </div>
            
            <div class="controls-panel">
                <h3 style="margin-bottom: 20px;">🎮 Controls & Settings</h3>
                
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-value" id="fpsValue">0</div>
                        <div class="stat-label">FPS</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="objectsValue">0</div>
                        <div class="stat-label">Objects</div>
                    </div>
                </div>
                
                <div class="control-group">
                    <label for="modelSelect">Model Size:</label>
                    <select id="modelSelect">
                        <option value="nano">YOLOv8 Nano (Fastest)</option>
                        <option value="small">YOLOv8 Small (Balanced)</option>
                        <option value="medium">YOLOv8 Medium (Accurate)</option>
                    </select>
                </div>
                
                <div class="control-group">
                    <label for="confidenceSlider">Confidence Threshold: <span id="confidenceValue">0.5</span></label>
                    <input type="range" id="confidenceSlider" min="0.1" max="1.0" step="0.1" value="0.5">
                </div>
                
                <button class="btn btn-primary" onclick="updateSettings()">Apply Settings</button>
                <button class="btn btn-secondary" onclick="saveScreenshot()">📸 Save Screenshot</button>
                <button class="btn btn-danger" onclick="toggleDetection()">⏸️ Pause Detection</button>
            </div>
        </div>
        
        <div class="detections-list">
            <h3 style="margin-bottom: 15px;">🔍 Current Detections</h3>
            <div id="detectionsList">
                <p style="color: #666; text-align: center;">No objects detected yet...</p>
            </div>
        </div>
        
        <div class="footer">
            <p>Powered by YOLOv8 & OpenCV | Real-time AI Object Detection</p>
        </div>
    </div>

    <script>
        let isPaused = false;
        
        // Update stats periodically
        setInterval(updateStats, 1000);
        
        function updateStats() {
            if (isPaused) return;
            
            fetch('/stats')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('fpsValue').textContent = data.fps.toFixed(1);
                    document.getElementById('objectsValue').textContent = data.objects;
                    
                    // Update status indicator
                    const indicator = document.getElementById('statusIndicator');
                    const statusText = document.getElementById('statusText');
                    
                    if (data.fps > 0) {
                        indicator.className = 'status-indicator status-online';
                        statusText.textContent = 'Live Stream Active';
                    } else {
                        indicator.className = 'status-indicator status-offline';
                        statusText.textContent = 'Stream Offline';
                    }
                })
                .catch(error => {
                    console.error('Error fetching stats:', error);
                });
            
            // Update detections list
            updateDetectionsList();
        }
        
        function updateDetectionsList() {
            fetch('/detections')
                .then(response => response.json())
                .then(data => {
                    const listContainer = document.getElementById('detectionsList');
                    
                    if (data.detections && data.detections.length > 0) {
                        listContainer.innerHTML = data.detections.map(det => `
                            <div class="detection-item">
                                <span class="detection-name">${det.class_name}</span>
                                <span class="detection-confidence">${det.confidence.toFixed(2)}</span>
                            </div>
                        `).join('');
                    } else {
                        listContainer.innerHTML = '<p style="color: #666; text-align: center;">No objects detected...</p>';
                    }
                })
                .catch(error => {
                    console.error('Error fetching detections:', error);
                });
        }
        
        // Update confidence slider value display
        document.getElementById('confidenceSlider').addEventListener('input', function(e) {
            document.getElementById('confidenceValue').textContent = e.target.value;
        });
        
        function updateSettings() {
            const model = document.getElementById('modelSelect').value;
            const confidence = parseFloat(document.getElementById('confidenceSlider').value);
            
            fetch('/update_settings', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    model_size: model,
                    confidence_threshold: confidence
                })
            })
            .then(response => response.json())
            .then(data => {
                alert('Settings updated successfully!');
            })
            .catch(error => {
                console.error('Error updating settings:', error);
                alert('Error updating settings');
            });
        }
        
        function saveScreenshot() {
            fetch('/save_screenshot', { method: 'POST' })
                .then(response => response.json())
                .then(data => {
                    alert('Screenshot saved: ' + data.filename);
                })
                .catch(error => {
                    console.error('Error saving screenshot:', error);
                    alert('Error saving screenshot');
                });
        }
        
        function toggleDetection() {
            const btn = event.target;
            
            if (isPaused) {
                // Resume
                fetch('/resume_detection', { method: 'POST' })
                    .then(response => response.json())
                    .then(data => {
                        isPaused = false;
                        btn.textContent = '⏸️ Pause Detection';
                        btn.className = 'btn btn-danger';
                    });
            } else {
                // Pause
                fetch('/pause_detection', { method: 'POST' })
                    .then(response => response.json())
                    .then(data => {
                        isPaused = true;
                        btn.textContent = '▶️ Resume Detection';
                        btn.className = 'btn btn-primary';
                    });
            }
        }
        
        // Handle video stream errors
        document.getElementById('videoStream').addEventListener('error', function() {
            document.getElementById('statusIndicator').className = 'status-indicator status-offline';
            document.getElementById('statusText').textContent = 'Stream Connection Error';
        });
    </script>
</body>
</html>
"""

def initialize_detector():
    """Initialize the detector in a separate thread"""
    global detector, is_running
    
    detector = RealTimeObjectDetection(
        model_size='nano',
        confidence_threshold=0.5,
        source=0
    )
    
    if detector.load_model() and detector.initialize_capture():
        is_running = True
        detection_loop()
    else:
        print("Failed to initialize detector")

def detection_loop():
    """Main detection loop running in separate thread"""
    global latest_frame, latest_detections, is_running
    
    while is_running:
        if detector and detector.cap and detector.cap.isOpened():
            ret, frame = detector.cap.read()
            if ret:
                # Process frame
                processed_frame, detections = detector.process_frame(frame)
                
                # Update object tracking
                tracked_detections = detector.update_object_tracking(detections)
                
                # Draw detections
                output_frame = detector.draw_detections(processed_frame, tracked_detections)
                
                # Update FPS
                detector.update_fps()
                
                # Draw UI
                output_frame = detector.draw_ui(output_frame)
                
                # Update global variables with thread lock
                with frame_lock:
                    latest_frame = output_frame.copy()
                    latest_detections = tracked_detections
                    detector.current_detections = tracked_detections
        
        time.sleep(0.01)  # Small delay to prevent excessive CPU usage

@app.route('/')
def index():
    """Main web interface"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/video_feed')
def video_feed():
    """Video streaming endpoint"""
    def generate_frames():
        while True:
            with frame_lock:
                if latest_frame is not None:
                    ret, buffer = cv2.imencode('.jpg', latest_frame)
                    if ret:
                        frame_bytes = buffer.tobytes()
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            time.sleep(0.033)  # ~30 FPS
    
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/stats')
def get_stats():
    """Get current statistics"""
    if detector:
        return jsonify({
            'fps': detector.current_fps,
            'objects': len(latest_detections),
            'model': f"YOLOv8-{detector.model_size.upper()}",
            'confidence': detector.confidence_threshold
        })
    return jsonify({'fps': 0, 'objects': 0, 'model': 'None', 'confidence': 0.5})

@app.route('/detections')
def get_detections():
    """Get current detections"""
    return jsonify({
        'detections': [
            {
                'class_name': det['class_name'],
                'confidence': det['confidence'],
                'object_id': det.get('object_id', None)
            }
            for det in latest_detections
        ]
    })

@app.route('/update_settings', methods=['POST'])
def update_settings():
    """Update detection settings"""
    global detector
    
    if not detector:
        return jsonify({'error': 'Detector not initialized'}), 400
    
    data = request.get_json()
    model_size = data.get('model_size', 'nano')
    confidence_threshold = data.get('confidence_threshold', 0.5)
    
    # Update settings (would require reinitialization in production)
    detector.model_size = model_size
    detector.confidence_threshold = confidence_threshold
    
    return jsonify({'success': True, 'message': 'Settings updated'})

@app.route('/save_screenshot', methods=['POST'])
def save_screenshot():
    """Save current frame as screenshot"""
    if latest_frame is not None:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"web_detection_{timestamp}.jpg"
        cv2.imwrite(filename, latest_frame)
        return jsonify({'success': True, 'filename': filename})
    return jsonify({'error': 'No frame available'}), 400

@app.route('/pause_detection', methods=['POST'])
def pause_detection():
    """Pause detection"""
    global is_running
    is_running = False
    return jsonify({'success': True, 'message': 'Detection paused'})

@app.route('/resume_detection', methods=['POST'])
def resume_detection():
    """Resume detection"""
    global is_running
    if not is_running:
        is_running = True
        # Start detection loop again
        threading.Thread(target=detection_loop, daemon=True).start()
    return jsonify({'success': True, 'message': 'Detection resumed'})

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy' if is_running else 'stopped',
        'detector_loaded': detector is not None,
        'camera_active': detector.cap.isOpened() if detector and detector.cap else False,
        'fps': detector.current_fps if detector else 0
    })

if __name__ == '__main__':
    print("🚀 Starting Web Object Detection System...")
    
    # Start detection in background thread
    detection_thread = threading.Thread(target=initialize_detector, daemon=True)
    detection_thread.start()
    
    # Start Flask app
    print("🌐 Web interface starting on http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)

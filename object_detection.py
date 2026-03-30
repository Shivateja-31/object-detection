import cv2
import numpy as np
from ultralytics import YOLO
import time
import argparse
from collections import defaultdict
import os

class RealTimeObjectDetection:
    def __init__(self, model_size='nano', confidence_threshold=0.5, source=0):
        """
        Initialize the Real-Time Object Detection system
        
        Args:
            model_size (str): YOLOv8 model size ('nano', 'small', 'medium')
            confidence_threshold (float): Minimum confidence score for detections
            source (int or str): Camera index (0, 1, etc.) or video file path
        """
        self.model_size = model_size
        self.confidence_threshold = confidence_threshold
        self.source = source
        self.model = None
        self.cap = None
        self.fps_counter = 0
        self.fps_start_time = time.time()
        self.current_fps = 0
        self.object_tracker = defaultdict(list)
        self.next_object_id = 1
        
        # Available YOLOv8 models
        self.available_models = {
            'nano': 'yolov8n.pt',
            'small': 'yolov8s.pt', 
            'medium': 'yolov8m.pt'
        }
        
    def load_model(self):
        """Load YOLOv8 model"""
        try:
            model_path = self.available_models.get(self.model_size, 'yolov8n.pt')
            print(f"Loading YOLOv8 model: {model_path}")
            self.model = YOLO(model_path)
            print("Model loaded successfully!")
            return True
        except Exception as e:
            print(f"Error loading model: {e}")
            return False
    
    def initialize_capture(self):
        """Initialize video capture from webcam or video file"""
        try:
            if isinstance(self.source, str) and os.path.exists(self.source):
                self.cap = cv2.VideoCapture(self.source)
                print(f"Opening video file: {self.source}")
            else:
                self.cap = cv2.VideoCapture(int(self.source))
                print(f"Opening webcam: {self.source}")
                
            if not self.cap.isOpened():
                print("Error: Could not open video source")
                return False
                
            # Set camera resolution for better performance
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            return True
        except Exception as e:
            print(f"Error initializing capture: {e}")
            return False
    
    def process_frame(self, frame):
        """
        Process a single frame for object detection
        
        Args:
            frame (numpy.ndarray): Input frame
            
        Returns:
            tuple: (processed_frame, detections)
        """
        # Run YOLOv8 inference
        results = self.model(frame, conf=self.confidence_threshold, verbose=False)
        
        detections = []
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    # Extract bounding box coordinates
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    confidence = box.conf[0].cpu().numpy()
                    class_id = int(box.cls[0].cpu().numpy())
                    class_name = self.model.names[class_id]
                    
                    detections.append({
                        'bbox': (int(x1), int(y1), int(x2), int(y2)),
                        'confidence': float(confidence),
                        'class_id': class_id,
                        'class_name': class_name
                    })
        
        return frame, detections
    
    def update_object_tracking(self, detections):
        """Update object tracking with unique IDs"""
        # Simple tracking based on proximity to previous detections
        current_objects = []
        
        for detection in detections:
            bbox = detection['bbox']
            center_x = (bbox[0] + bbox[2]) // 2
            center_y = (bbox[1] + bbox[3]) // 2
            
            # Find closest previous object
            best_match_id = None
            min_distance = float('inf')
            
            for obj_id, prev_data in self.object_tracker.items():
                if prev_data:
                    prev_center = prev_data[-1]['center']
                    distance = np.sqrt((center_x - prev_center[0])**2 + 
                                     (center_y - prev_center[1])**2)
                    
                    if distance < min_distance and distance < 100:  # Threshold for matching
                        min_distance = distance
                        best_match_id = obj_id
            
            if best_match_id is not None:
                object_id = best_match_id
            else:
                object_id = self.next_object_id
                self.next_object_id += 1
            
            # Update tracking data
            self.object_tracker[object_id].append({
                'bbox': bbox,
                'center': (center_x, center_y),
                'class_name': detection['class_name'],
                'confidence': detection['confidence']
            })
            
            # Keep only recent history (last 5 frames)
            if len(self.object_tracker[object_id]) > 5:
                self.object_tracker[object_id].pop(0)
            
            current_objects.append({
                **detection,
                'object_id': object_id
            })
        
        # Remove objects that haven't been detected recently
        inactive_ids = [obj_id for obj_id, data in self.object_tracker.items() 
                       if not data or len(data) == 0]
        for obj_id in inactive_ids:
            del self.object_tracker[obj_id]
        
        return current_objects
    
    def draw_detections(self, frame, detections):
        """
        Draw bounding boxes, labels, and confidence scores on frame
        
        Args:
            frame (numpy.ndarray): Input frame
            detections (list): List of detection dictionaries
            
        Returns:
            numpy.ndarray: Frame with drawn detections
        """
        for detection in detections:
            bbox = detection['bbox']
            confidence = detection['confidence']
            class_name = detection['class_name']
            object_id = detection.get('object_id', None)
            
            # Draw green bounding box
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), 
                         (0, 255, 0), 2)
            
            # Prepare label text
            label = f"{class_name}"
            if object_id is not None:
                label += f" ID:{object_id}"
            label += f" {confidence:.2f}"
            
            # Calculate text size for background rectangle
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.6
            thickness = 2
            (text_width, text_height), baseline = cv2.getTextSize(
                label, font, font_scale, thickness)
            
            # Draw background rectangle for label
            cv2.rectangle(frame, 
                         (bbox[0], bbox[1] - text_height - baseline - 5),
                         (bbox[0] + text_width, bbox[1]), 
                         (0, 255, 0), -1)
            
            # Draw text
            cv2.putText(frame, label, (bbox[0], bbox[1] - baseline - 5),
                       font, font_scale, (0, 0, 0), thickness)
        
        return frame
    
    def update_fps(self):
        """Update FPS counter"""
        self.fps_counter += 1
        current_time = time.time()
        
        if current_time - self.fps_start_time >= 1.0:
            self.current_fps = self.fps_counter / (current_time - self.fps_start_time)
            self.fps_counter = 0
            self.fps_start_time = current_time
    
    def draw_ui(self, frame):
        """Draw UI elements on frame"""
        # Draw title
        title = "Real-Time Object Detection System"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.8
        thickness = 2
        
        # Get text size for centering
        (text_width, text_height), _ = cv2.getTextSize(title, font, font_scale, thickness)
        title_x = (frame.shape[1] - text_width) // 2
        
        # Draw title background
        cv2.rectangle(frame, (title_x - 10, 10), 
                     (title_x + text_width + 10, text_height + 20),
                     (0, 0, 0), -1)
        
        # Draw title text
        cv2.putText(frame, title, (title_x, text_height + 10),
                   font, font_scale, (0, 255, 0), thickness)
        
        # Draw FPS
        fps_text = f"FPS: {self.current_fps:.1f}"
        cv2.putText(frame, fps_text, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # Draw model info
        model_text = f"Model: YOLOv8-{self.model_size.upper()}"
        cv2.putText(frame, model_text, (10, 55),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # Draw controls info
        controls = "Controls: Q=Quit, S=Screenshot"
        cv2.putText(frame, controls, (10, frame.shape[0] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        return frame
    
    def save_screenshot(self, frame):
        """Save current frame as screenshot"""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"object_detection_{timestamp}.jpg"
        cv2.imwrite(filename, frame)
        print(f"Screenshot saved: {filename}")
    
    def run(self):
        """Main detection loop"""
        print("Starting Real-Time Object Detection...")
        
        if not self.load_model():
            return
        
        if not self.initialize_capture():
            return
        
        print("Detection started. Press 'Q' to quit, 'S' to save screenshot.")
        
        try:
            while True:
                ret, frame = self.cap.read()
                if not ret:
                    print("Error: Could not read frame")
                    break
                
                # Process frame for detections
                processed_frame, detections = self.process_frame(frame)
                
                # Update object tracking
                tracked_detections = self.update_object_tracking(detections)
                
                # Draw detections
                output_frame = self.draw_detections(processed_frame, tracked_detections)
                
                # Update FPS
                self.update_fps()
                
                # Draw UI elements
                output_frame = self.draw_ui(output_frame)
                
                # Display output
                cv2.imshow('Real-Time Object Detection', output_frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    print("Quitting...")
                    break
                elif key == ord('s'):
                    self.save_screenshot(output_frame)
                
        except KeyboardInterrupt:
            print("\nDetection stopped by user")
        except Exception as e:
            print(f"Error during detection: {e}")
        finally:
            # Cleanup
            if self.cap is not None:
                self.cap.release()
            cv2.destroyAllWindows()
            print("Cleanup completed")

def main():
    parser = argparse.ArgumentParser(description='Real-Time Object Detection with YOLOv8')
    parser.add_argument('--model', choices=['nano', 'small', 'medium'], 
                       default='nano', help='YOLOv8 model size')
    parser.add_argument('--confidence', type=float, default=0.5,
                       help='Confidence threshold for detections')
    parser.add_argument('--source', default='0',
                       help='Video source (camera index or video file path)')
    
    args = parser.parse_args()
    
    # Convert source to appropriate type
    try:
        source = int(args.source)
    except ValueError:
        source = args.source
    
    # Create and run detection system
    detector = RealTimeObjectDetection(
        model_size=args.model,
        confidence_threshold=args.confidence,
        source=source
    )
    
    detector.run()

if __name__ == "__main__":
    main()

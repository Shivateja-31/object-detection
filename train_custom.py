"""
Custom YOLOv8 Training Script
Train YOLOv8 on your custom dataset
"""

from ultralytics import YOLO
import argparse

def train_custom_model(data_yaml, epochs=100, imgsz=640, model_size='nano'):
    """Train custom YOLOv8 model"""
    
    # Load base model
    model_paths = {
        'nano': 'yolov8n.pt',
        'small': 'yolov8s.pt',
        'medium': 'yolov8m.pt'
    }
    
    model = YOLO(model_paths[model_size])
    
    # Train
    results = model.train(
        data=data_yaml,
        epochs=epochs,
        imgsz=imgsz,
        save=True,
        device='0'  # Use GPU if available
    )
    
    print(f"Training completed! Model saved in runs/detect/train/")
    return results

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Train custom YOLOv8 model')
    parser.add_argument('--data', required=True, help='Path to data.yaml file')
    parser.add_argument('--epochs', type=int, default=100, help='Number of epochs')
    parser.add_argument('--imgsz', type=int, default=640, help='Image size')
    parser.add_argument('--model', choices=['nano', 'small', 'medium'], 
                       default='nano', help='Base model size')
    
    args = parser.parse_args()
    train_custom_model(args.data, args.epochs, args.imgsz, args.model)

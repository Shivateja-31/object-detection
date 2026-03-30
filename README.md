# Real-Time Object Detection System

A powerful real-time object detection system built with YOLOv8, OpenCV, and Python. This system can detect multiple objects in real-time from webcam or video files with advanced features like object tracking, model switching, and performance optimization.

## Features

### Core Functionality
- **YOLOv8 Integration**: Uses Ultralytics YOLOv8 pretrained models for accurate object detection
- **Real-time Processing**: Captures and processes video from webcam or video files
- **Multiple Object Detection**: Detects various objects (person, phone, bottle, car, etc.)
- **Green Bounding Boxes**: Clean visual representation with green rectangles
- **Class Labels & Confidence**: Displays object name and confidence scores

### Performance Features
- **FPS Counter**: Real-time frames per second display
- **Optimized Processing**: Efficient frame processing for smooth performance
- **Model Selection**: Switch between nano, small, and medium models

### UI Enhancements
- **Professional Interface**: Clean bounding box design with label backgrounds
- **Title Display**: "Real-Time Object Detection System" header
- **Model Information**: Shows current YOLOv8 model being used
- **Control Instructions**: On-screen keyboard controls guide

### Advanced Features
- **Object Tracking**: Assigns unique IDs to detected objects for tracking
- **Keyboard Controls**:
  - `Q`: Quit the application
  - `S`: Save screenshot of current frame
- **Video File Support**: Process video files instead of webcam
- **Confidence Threshold**: Filter detections based on confidence scores

## Requirements

- Python 3.8 or higher
- Webcam or video file
- Standard laptop/desktop computer

## Installation

### 1. Clone or Download the Project
```bash
git clone <repository-url>
cd object-detection
```

### 2. Create Virtual Environment (Recommended)
```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### Manual Installation (Alternative)
```bash
pip install ultralytics>=8.0.0
pip install opencv-python>=4.5.0
pip install numpy>=1.21.0
pip install torch>=1.9.0
pip install torchvision>=0.10.0
pip install Pillow>=8.0.0
```

## Usage

### Basic Usage (Webcam)
```bash
python object_detection.py
```

### Advanced Usage

#### Use Different Model Size
```bash
# Use YOLOv8-small model (better accuracy, slower)
python object_detection.py --model small

# Use YOLOv8-medium model (best accuracy, slowest)
python object_detection.py --model medium

# Use YOLOv8-nano model (fastest, default)
python object_detection.py --model nano
```

#### Adjust Confidence Threshold
```bash
# Only show detections with 70% confidence or higher
python object_detection.py --confidence 0.7

# Show all detections (50% confidence, default)
python object_detection.py --confidence 0.5
```

#### Use Video File Instead of Webcam
```bash
python object_detection.py --source path/to/your/video.mp4

# Use different camera (if you have multiple webcams)
python object_detection.py --source 1
```

#### Combined Options
```bash
python object_detection.py --model small --confidence 0.6 --source video.mp4
```

## Command Line Arguments

| Argument | Options | Default | Description |
|----------|---------|---------|-------------|
| `--model` | nano, small, medium | nano | YOLOv8 model size |
| `--confidence` | 0.0-1.0 | 0.5 | Minimum confidence threshold |
| `--source` | 0, 1, 2... or file path | 0 | Video source (camera index or file) |

## Model Performance Comparison

| Model | Size | Speed | Accuracy | Best For |
|-------|------|-------|----------|----------|
| YOLOv8-nano | 6MB | Fastest | Good | Real-time applications |
| YOLOv8-small | 22MB | Fast | Better | Balance of speed/accuracy |
| YOLOv8-medium | 50MB | Medium | Best | High accuracy requirements |

## Keyboard Controls

| Key | Function |
|-----|----------|
| `Q` | Quit the application |
| `S` | Save screenshot of current frame |

## Output

The system will display:
- Real-time video feed with detected objects
- Green bounding boxes around detected objects
- Object class names and confidence scores
- Unique object IDs for tracking
- Current FPS counter
- Model information
- Title and control instructions

Screenshots are saved as `object_detection_YYYYMMDD_HHMMSS.jpg` in the current directory.

## Custom Dataset Training

### 1. Prepare Your Dataset
Create a dataset in YOLO format:
```
dataset/
├── images/
│   ├── train/
│   └── val/
├── labels/
│   ├── train/
│   └── val/
└── data.yaml
```

### 2. Create data.yaml
```yaml
train: dataset/images/train
val: dataset/images/val

nc: 2  # number of classes
names: ['class1', 'class2']  # your class names
```

### 3. Train Custom Model
```python
from ultralytics import YOLO

# Load a model
model = YOLO('yolov8n.pt')  # load a pretrained model

# Train the model
results = model.train(
    data='dataset/data.yaml',
    epochs=100,
    imgsz=640
)
```

### 4. Use Custom Model
Replace the model path in the script or modify the `load_model()` method:
```python
model = YOLO('path/to/your/custom/model.pt')
```

## Troubleshooting

### Common Issues

#### 1. Camera Not Found
```bash
# Try different camera indices
python object_detection.py --source 1
python object_detection.py --source 2
```

#### 2. Low FPS
- Use YOLOv8-nano model: `--model nano`
- Increase confidence threshold: `--confidence 0.7`
- Reduce camera resolution in the code

#### 3. Model Download Issues
The models are downloaded automatically on first run. If download fails:
```python
from ultralytics import YOLO
model = YOLO('yolov8n.pt')  # This will trigger download
```

#### 4. OpenCV Issues on Windows
If you encounter OpenCV-related errors:
```bash
pip uninstall opencv-python
pip install opencv-python-headless
```

### Performance Tips

1. **For Better Performance**:
   - Use YOLOv8-nano model
   - Increase confidence threshold
   - Close other applications using the camera

2. **For Better Accuracy**:
   - Use YOLOv8-medium model
   - Lower confidence threshold
   - Ensure good lighting conditions

## System Requirements

### Minimum Requirements
- Python 3.8+
- 4GB RAM
- Integrated graphics
- Webcam or video file

### Recommended Requirements
- Python 3.9+
- 8GB RAM
- Dedicated GPU (NVIDIA CUDA supported)
- Good quality webcam

## Project Structure

```
object-detection/
├── object_detection.py    # Main detection script
├── requirements.txt       # Python dependencies
├── README.md             # This file
└── screenshots/          # Saved screenshots (created automatically)
```

## License

This project is for educational and research purposes. Please refer to the licenses of the underlying libraries:
- Ultralytics YOLOv8: AGPL-3.0 License
- OpenCV: Apache License 2.0
- NumPy: BSD License

## Contributing

Feel free to submit issues and enhancement requests!

## Acknowledgments

- [Ultralytics](https://ultralytics.com/) for YOLOv8
- [OpenCV](https://opencv.org/) for computer vision
- [PyTorch](https://pytorch.org/) for deep learning framework

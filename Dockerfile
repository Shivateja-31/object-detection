# Dockerfile for Live Object Detection System
FROM python:3.9-slim

# Install system dependencies for OpenCV and camera access
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libgtk-3-dev \
    libavcodec-dev \
    libavformat-dev \
    libswscale-dev \
    v4l-utils \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Flask for web deployment
RUN pip install flask flask-cors

# Copy application code
COPY . .

# Create directory for screenshots
RUN mkdir -p screenshots

# Expose port for web interface
EXPOSE 5000

# Environment variables
ENV PYTHONUNBUFFERED=1
ENV MODEL_SIZE=nano
ENV CONFIDENCE_THRESHOLD=0.5

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:5000/health || exit 1

# Run the web application
CMD ["python", "web_app.py"]

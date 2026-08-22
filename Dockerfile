# Backend-only Dockerfile for Render deployment
# Frontend is deployed separately on Vercel
FROM python:3.11-slim
WORKDIR /app

# Install system dependencies needed for geospatial libraries
RUN apt-get update && apt-get install -y \
    build-essential \
    libgdal-dev \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source code
COPY main.py .
COPY data/ ./data/
COPY graph/ ./graph/
COPY models/ ./models/
COPY optimization/ ./optimization/
COPY simulation/ ./simulation/
COPY interface/ ./interface/
COPY outputs/ ./outputs/

# Expose port and start ASGI server
EXPOSE 8000
CMD ["uvicorn", "interface.app:app", "--host", "0.0.0.0", "--port", "8000"]

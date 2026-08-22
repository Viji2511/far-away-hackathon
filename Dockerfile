# Stage 1: Build Frontend
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend

# Copy frontend packages and install
COPY interface/frontend/package*.json ./
RUN npm install

# Copy frontend source and build
COPY interface/frontend/ ./
RUN npm run build

# Stage 2: Serve Backend & Frontend
FROM python:3.11-slim
WORKDIR /app

# Install system dependencies needed for shapefile/geospatial libraries (geopandas)
RUN apt-get update && apt-get install -y \
    build-essential \
    libgdal-dev \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY requirements.md .
RUN pip install --no-cache-dir -r requirements.md

# Copy backend code and pre-trained models
COPY main.py .
COPY data/ ./data/
COPY graph/ ./graph/
COPY models/ ./models/
COPY optimization/ ./optimization/
COPY simulation/ ./simulation/
COPY interface/ ./interface/
COPY outputs/ ./outputs/

# Copy compiled frontend dist from Stage 1 into the backend's expected directory
COPY --from=frontend-builder /app/frontend/dist ./interface/frontend/dist

# Expose port and start ASGI server
EXPOSE 8000
CMD ["uvicorn", "interface.app:app", "--host", "0.0.0.0", "--port", "8000"]

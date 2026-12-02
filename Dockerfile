# TowerIQ — Dockerfile
# Multi-stage build for a production-ready Streamlit application.

FROM python:3.11-slim AS base

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Working directory
WORKDIR /app

# Install Python dependencies (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create required directories
RUN mkdir -p data/demo data/templates models assets

# Non-root user for security
RUN adduser --disabled-password --gecos "" toweriq && \
    chown -R toweriq:toweriq /app
USER toweriq

# Streamlit configuration
RUN mkdir -p /home/toweriq/.streamlit
RUN echo '[server]\nheadless = true\naddress = "0.0.0.0"\nport = 8501\nenableCORS = false\nenableXsrfProtection = false\n[browser]\ngatherUsageStats = false\n' > /home/toweriq/.streamlit/config.toml

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

EXPOSE 8501

# Entry point
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]

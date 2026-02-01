FROM python:3.11-slim

WORKDIR /app

# Install system dependencies - this layer is cached unless base image changes
# Need build tools for Pillow, aiohttp, cffi compilation
# Package names updated for Debian Trixie (t64 suffix for 64-bit time_t transition)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libffi-dev \
    libjpeg62-turbo-dev \
    zlib1g-dev \
    libfreetype6-dev \
    libopenjp2-7-dev \
    libtiff-dev \
    libpng-dev \
    libharfbuzz-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching - only rebuilds when requirements.txt changes
COPY requirements.txt .

# Install Python dependencies (cached as long as requirements.txt doesn't change)
# Download PyMuPDF wheel from piwheels directly (pip doesn't always find it)
# Then install everything else
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install https://archive1.piwheels.org/simple/pymupdf/PyMuPDF-1.22.3-cp311-cp311-linux_armv7l.whl && \
    pip install -r requirements.txt

# Create data directories (cached layer)
RUN mkdir -p /app/data/papers /app/data/images /app/data/summaries

# Copy application code LAST - this layer changes most frequently
COPY . .

# Expose port
EXPOSE 8000

# Run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

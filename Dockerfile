# syntax=docker/dockerfile:1.7
FROM python:3.12-slim

# Basic sane defaults
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# System deps (certs); keep image small
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Create non-root user
RUN useradd -ms /bin/bash appuser

# Copy server
COPY server.py /app/server.py

# Install Python deps
# mcp[cli] provides `mcp` CLI and FastMCP runtime
RUN python -m pip install --upgrade pip \
 && python -m pip install "mcp[cli]" requests pydantic

USER appuser

# Default: run MCP server over stdio
ENTRYPOINT ["mcp", "run", "/app/server.py"]

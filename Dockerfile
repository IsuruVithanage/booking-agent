# =============================================================
# Booking Agent – Dockerfile
# For deploying as a Platform-Hosted Agent in WSO2 Agent Manager
# =============================================================

# Python 3.11 slim base (matches the venv we already tested with)
FROM python:3.11-slim

# --- Build arguments (override at build time if needed) ------
ARG APP_DIR=/app

# --- OS-level dependencies -----------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# --- Application setup ---------------------------------------
WORKDIR ${APP_DIR}

# Copy dependency manifest first (leverages Docker layer cache)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY agent.py .

# --- Runtime environment defaults ----------------------------
# These are overridden by the Agent Manager console secrets/config
ENV OPENAI_MODEL=gpt-4o
ENV MCP_PROXY_URL=http://localhost:8080/mcp/booking-proxy/sse
ENV AMP_OTEL_ENDPOINT=http://localhost:4318

# Expose no HTTP port – this is a long-running CLI agent.
# If you add an HTTP interface later, EXPOSE it here.

# --- Entrypoint via amp-instrument for automatic OTel tracing --
# amp-instrument wraps the python process and forwards all
# OTel signals to AMP_OTEL_ENDPOINT using AMP_AGENT_API_KEY.
ENTRYPOINT ["amp-instrument", "python", "agent.py"]

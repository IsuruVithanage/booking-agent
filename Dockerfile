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

# --- Security: Run as non-root user ------------------------
RUN useradd -m -u 10001 agentuser \
    && chown -R agentuser:agentuser ${APP_DIR}

USER agentuser

# Expose port 8000 for the WSO2 "Chat Agent" interface
EXPOSE 8000

# --- Entrypoint via amp-instrument for automatic OTel tracing --
# amp-instrument wraps the uvicorn process and forwards all
# OTel signals to AMP_OTEL_ENDPOINT using AMP_AGENT_API_KEY.
ENTRYPOINT ["amp-instrument", "uvicorn", "agent:app", "--host", "0.0.0.0", "--port", "8000"]

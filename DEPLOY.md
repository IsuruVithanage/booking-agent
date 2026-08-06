# ================================================================
# Booking Agent – Platform-Hosted Deployment Guide
# WSO2 Agent Manager (Quick-Start / dev environment)
# ================================================================
#
# This file is the step-by-step reference for deploying this
# booking agent as a "Platform-Hosted Agent" in WSO2 Agent Manager.
# Keep it alongside the source code so any developer can follow it.

# ================================================================
# PREREQUISITES
# ================================================================
# 1. WSO2 Agent Manager (AMP) is running.
#    Quick-start (local dev):
#      docker run --rm -it --name amp-quick-start \
#        -v /var/run/docker.sock:/var/run/docker.sock \
#        --network=host \
#        ghcr.io/wso2/amp-quick-start:v1.0.0-alpha1
#    Inside the container run: ./install.sh
#    Console: http://localhost:3000
#
# 2. Your booking MCP server is running and an MCP Proxy has
#    already been created + deployed in AMP.
#    MCP Proxy SSE URL: http://<gateway>:<port>/mcp/<context>/sse
#
# 3. This agent project has been pushed to a GitHub repository
#    (or accessible via another Git provider supported by AMP).

# ================================================================
# STEP 1 – Push project to GitHub
# ================================================================
# git init (if not done already)
# git remote add origin https://github.com/<org>/<repo>.git
# git add .
# git commit -m "feat: booking agent"
# git push -u origin main

# ================================================================
# STEP 2 – Open the AMP Console
# ================================================================
# URL (local quick-start):  http://localhost:3000
# Log in as Admin (default creds shown after ./install.sh).

# ================================================================
# STEP 3 – Connect Your GitHub Repository
# ================================================================
# 3a. In the left sidebar go to: Agents → + Create Agent
# 3b. Choose "Platform-Hosted Agent"
# 3c. Click "Connect Git Repository"
# 3d. Authorize AMP to access your GitHub account / org
# 3e. Select the repository and branch (e.g., main)

# ================================================================
# STEP 4 – Configure Build Settings
# ================================================================
# Build preset  : Dockerfile
# Dockerfile path: Dockerfile          (root of the repo)
# Build context : .                    (repo root)
# Port          : (leave blank – no HTTP server)

# ================================================================
# STEP 5 – Configure Environment Variables / Secrets
# ================================================================
# In the AMP console "Environment Variables" section add:
#
#   Key                  Value                   Secret?
#   ─────────────────── ──────────────────────── ───────
#   OPENAI_API_KEY       sk-proj-...              ✅ Yes
#   MCP_PROXY_URL        http://..../sse          No
#   OPENAI_MODEL         gpt-4o                   No
#   AMP_OTEL_ENDPOINT    http://localhost:4318     No
#   AMP_AGENT_API_KEY    <from step 6 below>      ✅ Yes
#
# Mark API keys as secrets so they are stored encrypted and
# never appear in build logs.

# ================================================================
# STEP 6 – Register the Agent & Get Its API Key
# ================================================================
# 6a. After creating the component, go to:
#     Agents → booking-agent → API Keys → + Generate Key
# 6b. Copy the generated key.
# 6c. Go back to Environment Variables and set:
#       AMP_AGENT_API_KEY = <copied key>
# 6d. Also copy the AMP OTEL Endpoint shown in:
#       Agents → booking-agent → Observability → Instrumentation
# 6e. Set  AMP_OTEL_ENDPOINT  to that value.

# ================================================================
# STEP 7 – Build & Deploy
# ================================================================
# 7a. Click "Save & Deploy" (or "Build" then "Deploy")
# 7b. AMP will:
#       • Pull your source from GitHub
#       • Build the Docker image using Dockerfile
#       • Push the image to the platform's internal registry
#       • Schedule the agent on the Kubernetes runtime
#       • Inject AMP_OTEL_ENDPOINT + AMP_AGENT_API_KEY at runtime
#       (the amp-instrument entrypoint handles all tracing)

# ================================================================
# STEP 8 – Verify Deployment
# ================================================================
# 8a. Go to Agents → booking-agent → Logs
#     You should see the agent start banner:
#       ============================================================
#         WSO2 Agent Manager – Booking Agent
#         Connected MCP Proxy: http://<proxy>/sse
#       ============================================================
#
# 8b. Send a test message via the AMP console playground (if available)
#     or by calling the agent directly.
#
# 8c. Go to Agents → booking-agent → Traces
#     You should see traces for:
#       • LLM calls (gpt-4o)
#       • MCP tool invocations (search_flights, book_hotel, …)

# ================================================================
# STEP 9 – Re-deploys (CI/CD)
# ================================================================
# Any push to the configured branch automatically triggers a new
# build + deploy in AMP (if GitHub webhooks are configured).
# Manual re-deploy: Agents → booking-agent → Deploy → Redeploy

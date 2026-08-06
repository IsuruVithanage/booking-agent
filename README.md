# Booking Agent for WSO2 Agent Manager

A Python booking agent that connects to your **WSO2 Agent Manager MCP proxy**
and uses **OpenAI GPT-4o** as the LLM backbone. Every run is automatically
traced and visible in the WSO2 Agent Manager console via the
`amp-instrumentation` package.

---

## Architecture

```
User CLI / HTTP Client
        │
        ▼
   booking_agent (agent.py)
        │  OpenAI Agents SDK
        ├──► gpt-4o  (OpenAI)
        │
        │  MCP SSE transport
        └──► WSO2 MCP Proxy ──► Booking MCP Server (tools)
                                  • search_flights
                                  • book_flight
                                  • cancel_flight
                                  • search_hotels
                                  • book_hotel
                                  • cancel_hotel
                                  • list_bookings
                                  • get_booking_details
                                  • ... (all tools your MCP server exposes)

        │  OpenTelemetry (OTLP/HTTP)
        └──► WSO2 Agent Manager  (traces, metrics, logs)
```

---

## Prerequisites

| Tool | Version |
|------|---------|
| Python | ≥ 3.10 |
| WSO2 Agent Manager | running (quick-start or Kubernetes) |
| An MCP Proxy | deployed in AMP for your booking MCP server |
| OpenAI API key | from platform.openai.com |

---

## Quick Start

### 1 – Start WSO2 Agent Manager (dev environment)

```bash
docker run --rm -it --name amp-quick-start \
  -v /var/run/docker.sock:/var/run/docker.sock \
  --network=host \
  ghcr.io/wso2/amp-quick-start:v1.0.0-alpha1
```

Then run `./install.sh` inside the container to complete setup.  
Open `http://localhost:3000` to access the AMP console.

---

### 2 – Deploy your MCP Server and create an MCP Proxy in AMP

1. Make sure your booking MCP server is running and accessible.
2. In the AMP console navigate to **MCP > MCP Proxies** → **+ Create MCP Proxy**.
3. Enter:
   - **Name**: `booking-proxy`
   - **MCP Server URL**: URL of your MCP server (e.g. `http://localhost:3001/sse`)
   - **Version**: `1.0.0`
4. Click **Deploy to Gateway**.
5. Note the proxy SSE endpoint (e.g. `http://localhost:8080/mcp/booking-proxy/sse`).

---

### 3 – Register this agent in AMP

1. Navigate to **Agents** → **+ Register Agent**.
2. Fill in:
   - **Name**: `booking-agent`
   - **Display Name**: `Booking Agent`
   - **Description**: `OpenAI-based booking agent for flights, hotels, and cars`
3. After saving, go to **API Keys** and generate a key → copy it.
4. Go to **Observability > Instrumentation** and copy the **OTEL Endpoint**.

---

### 4 – Configure environment

```bash
cp .env.example .env
# Edit .env and set your real values:
#   OPENAI_API_KEY
#   MCP_PROXY_URL       (from step 2)
#   AMP_OTEL_ENDPOINT   (from step 3)
#   AMP_AGENT_API_KEY   (from step 3)
```

---

### 5 – Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

---

### 6 – Run the agent

**Interactive CLI (with WSO2 tracing):**

```bash
amp-instrument python agent.py
```

**Single-shot query:**

```bash
amp-instrument python agent.py "Find me a flight from Colombo to London on 2026-09-15"
```

**Without WSO2 tracing (development):**

```bash
python agent.py
```

---

## Example Conversations

```
You: I need to book a flight from Colombo to London on September 15, 2026 for 2 adults.

Agent: I'll search for available flights from Colombo (CMB) to London (LHR/LGW)
on 15 September 2026 for 2 adults. One moment...

[searches via MCP tools]

I found the following options:
1. SriLankan Airlines UL504 – CMB 23:45 → LHR 06:30+1 – Economy £420/person
2. Emirates EK651 – CMB 04:15 → LHR 10:50 (via DXB) – Economy £385/person
3. Qatar Airways QR663 – CMB 02:30 → LHR 11:45 (via DOH) – Economy £410/person

Which option would you like to book?
```

```
You: Show me all my bookings for customer ID CUST-12345

Agent: Here are all bookings for customer CUST-12345:

| # | Type   | Reference  | Route/Property        | Date       | Status    |
|---|--------|------------|-----------------------|------------|-----------|
| 1 | Flight | BK-FL-0021 | CMB → LHR (UL504)    | 2026-09-15 | Confirmed |
| 2 | Hotel  | BK-HT-0008 | The Shard Hotel, LDN  | 2026-09-15 | Confirmed |
```

---

## Project Structure

```
agent/
├── agent.py          # Main booking agent
├── requirements.txt  # Python dependencies
├── .env.example      # Environment variable template
└── README.md         # This file
```

---

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | ✅ | Your OpenAI API key |
| `OPENAI_MODEL` | optional | Model to use (default: `gpt-4o`) |
| `MCP_PROXY_URL` | ✅ | WSO2 MCP Proxy SSE endpoint |
| `AMP_OTEL_ENDPOINT` | ✅ (tracing) | AMP OTEL collector endpoint |
| `AMP_AGENT_API_KEY` | ✅ (tracing) | Agent API key from AMP console |

---

## Tracing in the AMP Console

Once `amp-instrument python agent.py` is running, every interaction appears
in the WSO2 Agent Manager console under **Agents > booking-agent > Traces**.
You can see:

- Full conversation traces
- Each LLM call (model, prompt, completion, token counts)
- Every MCP tool call (tool name, inputs, outputs, latency)

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `OPENAI_API_KEY` not set | Add it to `.env` |
| MCP connection refused | Check `MCP_PROXY_URL` and that the proxy is deployed & running |
| No traces in AMP | Verify `AMP_OTEL_ENDPOINT` and `AMP_AGENT_API_KEY`, run with `amp-instrument` |
| Tool not found | Ensure the MCP server is running and the proxy can reach it |

"""
Booking Agent for WSO2 Agent Manager (FastAPI)
-----------------------------------------------
This agent acts as a WSO2 "Chat Agent" by exposing a POST /chat
endpoint on port 8000. It connects to an MCP proxy to access
booking tools using the OpenAI Agents SDK.

MCP is optional: if MCP_PROXY_URL is empty or set to "none",
the agent runs as a plain OpenAI assistant (useful for local testing).
"""

import os
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

# pyrefly: ignore [missing-import]
from fastapi import FastAPI, HTTPException
# pyrefly: ignore [missing-import]
from pydantic import BaseModel

# pyrefly: ignore [missing-import]
from agents import Agent, Runner
# pyrefly: ignore [missing-import]
from agents.mcp import MCPServerSse

# Load .env for local development only — in the AMP platform,
# environment variables are injected directly by the runtime.
try:
    # pyrefly: ignore [missing-import]
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")
_raw_mcp_url: str = os.getenv("MCP_PROXY_URL") or os.getenv("BOOKING_MCP_URL", "")
if _raw_mcp_url and _raw_mcp_url.lower() != "none":
    MCP_PROXY_URL: Optional[str] = _raw_mcp_url if _raw_mcp_url.endswith("/sse") else f"{_raw_mcp_url.rstrip('/')}/sse"
else:
    MCP_PROXY_URL = None
MCP_PROXY_API_KEY: str = os.getenv("MCP_PROXY_API_KEY") or os.getenv("BOOKING_MCP_API_KEY", "")
MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")

MCP_ENABLED = MCP_PROXY_URL is not None

# ---------------------------------------------------------------------------
# Agent System Prompt
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """
You are a smart, friendly Booking Assistant. You help users with:

1. **Flight bookings** – search available flights, book tickets, cancel bookings,
   check booking status, and retrieve booking receipts.
2. **Hotel reservations** – find hotels, check availability, make reservations,
   modify reservations, and cancel bookings.
3. **Car rentals** – search rental options, book vehicles, and manage existing
   rental bookings.
4. **Booking management** – list all bookings for a customer, retrieve
   confirmation details, and process refund requests.

Always:
- Confirm key details (dates, locations, passenger/guest counts) before booking.
- Present options clearly before finalising a transaction.
- Summarise completed actions with confirmation numbers.
- Ask clarifying questions if any required information is missing.
""" + (
    "\nYou have access to live booking tools through the MCP proxy. Use them to answer every request accurately."
    if MCP_ENABLED else
    "\n[TEST MODE – No MCP tools connected. Answer conversationally based on your training data only.]"
)

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="WSO2 Booking Agent",
    description="Booking agent with optional MCP proxy support",
)

# ---------------------------------------------------------------------------
# Request / Response models matching WSO2 Chat Agent interface
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str
    session_id: str = "default-session"
    context: Dict[str, Any] = {}

class ChatResponse(BaseModel):
    response: str

# ---------------------------------------------------------------------------
# Chat endpoint  –  POST /chat  (required by WSO2 "Chat Agent")
# ---------------------------------------------------------------------------
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not OPENAI_API_KEY:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not set.")

    try:
        if MCP_ENABLED:
            # ── With MCP proxy ────────────────────────────────────────────
            mcp_params = {"url": MCP_PROXY_URL}
            if MCP_PROXY_API_KEY:
                mcp_params["headers"] = {"Authorization": f"Bearer {MCP_PROXY_API_KEY}"}
                
            async with MCPServerSse(
                name="booking-mcp-proxy",
                params=mcp_params,
            ) as mcp_server:
                agent = Agent(
                    name="BookingAgent",
                    model=MODEL,
                    instructions=SYSTEM_PROMPT,
                    mcp_servers=[mcp_server],
                )
                result = await Runner.run(agent, request.message)
        else:
            # ── Without MCP (local / test mode) ───────────────────────────
            agent = Agent(
                name="BookingAgent",
                model=MODEL,
                instructions=SYSTEM_PROMPT,
            )
            result = await Runner.run(agent, request.message)

        return ChatResponse(response=result.final_output)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health")
async def health():
    return {
        "status": "ok",
        "model": MODEL,
        "mcp_enabled": MCP_ENABLED,
        "mcp_proxy_url": MCP_PROXY_URL or "not configured (test mode)",
    }

# ---------------------------------------------------------------------------
# Entry point (local dev — run directly without Docker)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # pyrefly: ignore [missing-import]
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

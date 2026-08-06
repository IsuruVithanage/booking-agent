"""
Booking Agent for WSO2 Agent Manager (FastAPI)
-----------------------------------------------
This agent acts as a WSO2 "Chat Agent" by exposing a POST /chat
endpoint on port 8000. It connects to an MCP proxy to access
booking tools using the OpenAI Agents SDK.
"""

import os
from typing import Any, Dict

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from agents import Agent, Runner
from agents.mcp import MCPServerSse

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")
MCP_PROXY_URL: str = os.getenv(
    "MCP_PROXY_URL", "http://localhost:8080/mcp/booking-proxy/sse"
)
MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")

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

You have access to booking tools through the MCP proxy. Use them to answer
every request accurately.
"""

# ---------------------------------------------------------------------------
# FastAPI Setup for WSO2 "Chat Agent" Interface
# ---------------------------------------------------------------------------
app = FastAPI(title="WSO2 Booking Agent")

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default-session"
    context: Dict[str, Any] = {}

class ChatResponse(BaseModel):
    response: str

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    if not OPENAI_API_KEY:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not set.")

    try:
        # We connect to the MCP Proxy for every request.
        # In a highly optimized production app, you might maintain this connection,
        # but connecting per request works well for standard usage.
        async with MCPServerSse(
            name="booking-mcp-proxy",
            params={
                "url": MCP_PROXY_URL,
            },
        ) as mcp_server:
            
            agent = Agent(
                name="BookingAgent",
                model=MODEL,
                instructions=SYSTEM_PROMPT,
                mcp_servers=[mcp_server],
            )

            # Pass the user's message to the agent
            result = await Runner.run(agent, request.message)
            return ChatResponse(response=result.final_output)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "ok", "mcp_proxy": MCP_PROXY_URL}

# ---------------------------------------------------------------------------
# Entry point (for local testing without Docker)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    # WSO2 "Chat Agent" expects port 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)

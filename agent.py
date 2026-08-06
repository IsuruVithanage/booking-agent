"""
Booking Agent for WSO2 Agent Manager
-------------------------------------
A fully-featured booking agent that connects to an MCP proxy exposed by
WSO2 Agent Manager to access booking-related tools.

Architecture
------------
  User / Chat UI
       │
       ▼
  booking_agent.py  (this file)
       │  uses OpenAI Agents SDK  (openai-agents)
       │  uses MCP SSE client     ──► WSO2 MCP Proxy  ──► Booking MCP Server
       │
       ▼
  amp-instrumentation (zero-code OTel tracing ──► WSO2 Agent Manager console)

Environment Variables (see .env)
---------------------------------
  OPENAI_API_KEY           – OpenAI API key
  MCP_PROXY_URL            – WSO2 MCP Proxy SSE endpoint
                             e.g. http://localhost:8080/mcp/booking-proxy/sse
  AMP_OTEL_ENDPOINT        – WSO2 Agent Manager OTEL endpoint (for tracing)
  AMP_AGENT_API_KEY        – API key obtained after registering this agent
                             in the WSO2 Agent Manager console
"""

import asyncio
import os
import sys

from dotenv import load_dotenv
from agents import Agent, Runner
from agents.mcp import MCPServerSse

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
OPENAI_API_KEY: str = os.environ["OPENAI_API_KEY"]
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
# Build and run the agent
# ---------------------------------------------------------------------------
async def run_agent(user_message: str) -> str:
    """Run the booking agent with a single user message and return the reply."""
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

        result = await Runner.run(agent, user_message)
        return result.final_output


# ---------------------------------------------------------------------------
# Interactive CLI loop
# ---------------------------------------------------------------------------
async def interactive_loop() -> None:
    print("=" * 60)
    print("  WSO2 Agent Manager – Booking Agent")
    print("  Connected MCP Proxy:", MCP_PROXY_URL)
    print("  Model:", MODEL)
    print("  Type 'quit' or 'exit' to stop.")
    print("=" * 60)
    print()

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

        while True:
            try:
                user_input = input("You: ").strip()
            except (KeyboardInterrupt, EOFError):
                print("\nGoodbye!")
                break

            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit"):
                print("Goodbye!")
                break

            try:
                result = await Runner.run(agent, user_input)
                print(f"\nAgent: {result.final_output}\n")
            except Exception as exc:  # noqa: BLE001
                print(f"\n[ERROR] {exc}\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Support both:
    #   python agent.py                   → interactive CLI
    #   python agent.py "book me a flight" → single-shot
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        answer = asyncio.run(run_agent(query))
        print(answer)
    else:
        asyncio.run(interactive_loop())

"""
AgriAlert — Multi-Agent System powered by Google ADK
------------------------------------------------------
Architecture:

  User Query
      │
      ▼
  ┌─────────────────────┐
  │  agrialert_orchestrator  │  ← Root ADK Agent
  │  (root_agent)       │     instructs Gemini to delegate
  └──────────┬──────────┘     to each sub-agent in turn
             │  ADK sub_agents
   ┌──────────┬──────────┬──────────┐
   ▼          ▼          ▼          ▼
diagnosis  treatment   market    weather
  agent      agent      agent     agent
             │
             ▼
      Synthesized report (final response from root agent)

What ADK gives us over raw API calls:
  - Declared agent objects with names, models, and instructions
  - Built-in session management (InMemorySessionService)
  - Native agent-to-agent delegation via sub_agents
  - A Runner that handles the event loop and message passing
  - Structured events (is_final_response, tool calls, etc.)
"""

import os
import asyncio
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai.types import Content, Part

APP_NAME = "agrialert"


# ── Specialist Agents ────────────────────────────────────────────────────────
# Each agent has one job. The model + instruction combo defines its expertise.

diagnosis_agent = Agent(
    name="diagnosis_agent",
    model="gemini-2.0-flash",
    instruction=(
        "You are an expert agricultural pathologist. "
        "Given a farmer's crop symptom description, identify the most likely "
        "disease or pest. Include: disease name, confidence (high/medium/low), "
        "affected crop, and which symptoms match. Be concise."
    ),
)

treatment_agent = Agent(
    name="treatment_agent",
    model="gemini-2.0-flash",
    instruction=(
        "You are an agricultural extension officer specialising in crop treatment. "
        "Recommend both an organic and a chemical treatment option for the described "
        "crop problem. Include application method and dosage. Prioritise products "
        "available in West Africa and Nigeria."
    ),
)

market_agent = Agent(
    name="market_agent",
    model="gemini-2.0-flash",
    instruction=(
        "You are an agricultural market analyst covering Nigeria. "
        "Given a crop problem, list the key inputs needed (pesticides, fungicides, "
        "fertilizers) with realistic price ranges in NGN and where to buy them "
        "(e.g. local agro-dealers, markets). Be practical."
    ),
)

weather_agent = Agent(
    name="weather_agent",
    model="gemini-2.0-flash",
    instruction=(
        "You are a meteorological advisor for farmers in Nigeria. "
        "Given a crop problem, advise on the best time and weather conditions "
        "to apply treatments — morning vs evening, before or after rain, "
        "dry season vs rainy season considerations. Be brief and practical."
    ),
)


# ── Root Orchestrator ─────────────────────────────────────────────────────────
# ADK's sub_agents lets the root agent delegate to specialists natively.
# The LLM follows the instruction to consult each agent and then synthesize.

root_agent = Agent(
    name="agrialert_orchestrator",
    model="gemini-2.0-flash",
    instruction=(
        "You are AgriAlert, an agricultural intelligence system for Nigerian farmers. "
        "When a farmer describes a crop problem, do the following in order:\n\n"
        "1. Transfer to diagnosis_agent — get the disease or pest identification\n"
        "2. Transfer to treatment_agent — get recommended treatments\n"
        "3. Transfer to market_agent — get input costs in NGN\n"
        "4. Transfer to weather_agent — get timing and weather advice\n\n"
        "After collecting all four responses, synthesize everything into a single "
        "farmer-friendly report with these sections:\n"
        "  **What's Wrong** — the diagnosis\n"
        "  **How to Fix It** — treatment steps\n"
        "  **What to Buy & Cost** — inputs with NGN prices\n"
        "  **When to Apply** — timing advice\n"
        "  **Quick Summary** — 2-3 bullet points\n\n"
        "Keep the final report under 400 words. Use plain, simple language."
    ),
    sub_agents=[diagnosis_agent, treatment_agent, market_agent, weather_agent],
)


# ── ADK Runner & Session ──────────────────────────────────────────────────────
# InMemorySessionService stores conversation state between agent turns.
# Runner manages the event loop: it feeds messages to the agent and
# yields events (tool calls, agent transfers, final response, etc.)

session_service = InMemorySessionService()


async def _run_async(query: str) -> dict:
    """Run the ADK agent pipeline asynchronously."""
    # Create a fresh session for each request
    session = await session_service.create_session(
        app_name=APP_NAME,
        user_id="demo_user",
    )

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    message = Content(parts=[Part(text=query)])
    final_report = ""
    agent_events = []

    async for event in runner.run_async(
        user_id="demo_user",
        session_id=session.id,
        new_message=message,
    ):
        # Track which agents were called (for UI display)
        if hasattr(event, "author") and event.author:
            agent_events.append(event.author)

        # Capture the final synthesized response
        if event.is_final_response() and event.content:
            for part in event.content.parts:
                if hasattr(part, "text") and part.text:
                    final_report += part.text

    return {
        "query": query,
        "report": final_report,
        "agents_called": list(dict.fromkeys(agent_events)),  # deduplicated, ordered
    }


def orchestrate(query: str) -> dict:
    """
    Synchronous entry point called by Flask.
    Wraps the async ADK runner with asyncio.run().
    """
    return asyncio.run(_run_async(query))

author: Iyiola Akanbi
summary: Build a multi-agent crop intelligence system using Gemini API and Python. Four AI agents run concurrently — diagnosis, treatment, market pricing, and weather — orchestrated into a single farmer-friendly report.
id: agrialert-multi-agent
categories: AI, Multi-Agent, Gemini, Agriculture
environments: web
status: Published
feedback link: https://github.com/iyiola/agrialert/issues
analytics account:

# Build a Multi-Agent Crop Intelligence System with Gemini

## Overview
Duration: 3

### What you'll build
**AgriAlert** — a multi-agent system where a farmer describes a crop problem in plain language and four specialized AI agents collaborate concurrently to produce an actionable report.

**Architecture:**
```
User Query
    │
    ▼
┌─────────────────────┐
│ agrialert_orchestrator │ ← Root ADK Agent
│ (root_agent)          │   delegates via sub_agents
└──────────┬────────────┘
           │  ADK sub_agents
  ┌────────┼────────┬──────────┐
  ▼        ▼        ▼          ▼
Diag    Treat    Market    Weather
Agent   Agent    Agent      Agent
  │        │        │          │
  └────────┼────────┼──────────┘
           ▼
   Synthesized report
   (final response from root agent)
```

### What you'll learn
- How to design a multi-agent system with specialized roles
- Using Google ADK's `Agent`, `Runner`, and `sub_agents` for orchestration
- Calling the Gemini API with system instructions
- Building an ADK orchestrator that delegates to specialist agents

### What you'll need
- A Google Cloud account (free tier works)
- A Gemini API key from [AI Studio](https://aistudio.google.com/apikey)
- Google Cloud Shell (no local setup needed)

## Setup & Installation
Duration: 5

### Open Cloud Shell

Go to [shell.cloud.google.com](https://shell.cloud.google.com/) to open Google Cloud Shell in your browser. No local installation is required.

### Clone the project and install dependencies

```bash
git clone https://github.com/YOUR_USERNAME/agrialert.git
cd agrialert
pip install -r requirements.txt
```

### Set your Gemini API key

Get a free API key from [AI Studio](https://aistudio.google.com/apikey), then set it:

```bash
export GOOGLE_API_KEY="your-api-key-here"
```

> aside positive
> **Tip:** To keep your key across Cloud Shell sessions, add it to your shell profile:
> ```bash
> echo 'export GOOGLE_API_KEY="your-api-key-here"' >> ~/.bashrc
> ```

> aside negative
> **Important:** Never commit API keys to Git. The `.gitignore` file already excludes `.env` files.

## Understanding the Agent Architecture
Duration: 5

The core idea is **separation of concerns**. Instead of one monolithic prompt, we split work across four specialist agents coordinated by an orchestrator — all managed by **Google ADK**.

| Agent | Role | Instruction persona |
|-------|------|---------------------|
| **Diagnosis** | Identifies disease/pest | Agricultural pathologist |
| **Treatment** | Recommends remedies | Extension officer |
| **Market** | Estimates input costs | Market analyst (Nigerian prices) |
| **Weather** | Advises on timing | Meteorological advisor |
| **Orchestrator** | Delegates + synthesizes | AgriAlert coordinator |

### What ADK gives us

Without ADK, you'd manage agent calls, sessions, and message passing manually. ADK provides:

- **`Agent` objects** — declared agents with names, models, and instructions
- **`sub_agents`** — native agent-to-agent delegation, no custom routing code
- **`InMemorySessionService`** — built-in session and conversation state management
- **`Runner`** — handles the async event loop, agent transfers, and final response

The root agent's `sub_agents` list tells ADK which specialists it can delegate to. The LLM follows the orchestrator's instruction to consult each one in turn, then synthesize.

## Build the Agents with ADK
Duration: 10

Open `agents/agents.py`. This is the heart of the system.

### Step 1: Import ADK and set up session management

```python
import os
import asyncio
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai.types import Content, Part

APP_NAME = "agrialert"
```

`InMemorySessionService` stores the conversation state between agent turns — ADK handles this automatically.

### Step 2: Declare specialist agents

In ADK, agents are **objects**, not functions. Each has a name, a model, and an instruction:

```python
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
```

Create `treatment_agent`, `market_agent`, and `weather_agent` the same way — each with a different `instruction` persona and `name`.

> aside positive
> **Key insight:** The `instruction` is the agent's identity. Swapping it turns the same model into a different expert. No fine-tuning required.

## Build the ADK Orchestrator
Duration: 8

This is what makes it a **multi-agent system**. The root agent uses ADK's `sub_agents` to delegate natively — no manual routing code needed.

### Declare the root agent

```python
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
```

> aside positive
> **`sub_agents`** tells ADK which agents the root can delegate to. The LLM follows the instruction and calls each one — ADK handles the session state, message passing, and agent transfers automatically.

### Run with the ADK Runner

```python
session_service = InMemorySessionService()


async def _run_async(query: str) -> dict:
    session = await session_service.create_session(
        app_name=APP_NAME, user_id="demo_user"
    )
    runner = Runner(
        agent=root_agent, app_name=APP_NAME, session_service=session_service
    )
    message = Content(parts=[Part(text=query)])
    final_report = ""
    agent_events = []

    async for event in runner.run_async(
        user_id="demo_user", session_id=session.id, new_message=message
    ):
        if hasattr(event, "author") and event.author:
            agent_events.append(event.author)

        if event.is_final_response() and event.content:
            for part in event.content.parts:
                if hasattr(part, "text") and part.text:
                    final_report += part.text

    return {
        "query": query,
        "report": final_report,
        "agents_called": list(dict.fromkeys(agent_events)),
    }


def orchestrate(query: str) -> dict:
    """Synchronous wrapper so Flask can call the async ADK runner."""
    return asyncio.run(_run_async(query))
```

> aside positive
> **Event-driven architecture:** ADK's `runner.run_async()` yields events — agent transfers, tool calls, intermediate responses, and the final answer. We track `event.author` to know which agents ran, and use `is_final_response()` for the synthesized report.

## Build the Web Interface
Duration: 5

### Flask app (`app.py`)

```python
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from agents.agents import orchestrate

load_dotenv()
app = Flask(__name__)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    query = data.get("query", "")
    if not query:
        return jsonify({"error": "No query provided"}), 400
    result = orchestrate(query)
    return jsonify(result)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
```

The frontend (`templates/index.html`) shows a pipeline visualization where each agent card lights up as it runs, so the audience can literally see the agents working concurrently.

> aside positive
> **Cloud Shell note:** We bind to `0.0.0.0:8080` so Cloud Shell's Web Preview can access the app.

## Run and Test
Duration: 5

### Start the server

```bash
python app.py
```

### Open Web Preview

In Cloud Shell, click the **Web Preview** button (top right) and select **Preview on port 8080**.

### Try a query

Enter this in the text box:

```
My tomato leaves have yellow spots and are curling. The fruits have dark patches. I'm farming in Ilorin, Kwara State.
```

You should see:
1. All four agent cards light up simultaneously (concurrent execution)
2. Each card shows its completion time
3. A synthesized report appears with diagnosis, treatment, costs, and timing

> aside negative
> **Troubleshooting:** If you get an API error, verify your key is set:
> ```bash
> echo $GOOGLE_API_KEY
> ```

## Extend It (Bonus Challenges)
Duration: 3

Now that the base system works, here are extension ideas ranked by difficulty:

### Easy
- Add a **Location Agent** that tailors advice to the specific Nigerian state
- Add **image upload** so farmers can photograph symptoms (use Gemini Vision)

### Medium
- Add **agent-to-agent communication** — let the Treatment Agent read the Diagnosis Agent's output for more specific recommendations
- Add a **confidence scoring** system where the orchestrator weighs agent reliability

### Hard
- Replace `InMemorySessionService` with **`DatabaseSessionService`** so agent memory persists across restarts
- Add **ADK tools** (Python functions decorated with `@tool`) so agents can call real APIs — live weather data, actual market prices from Farmcrowdy or TradeDepot
- Add **parallel agent execution** using ADK's `ParallelAgent` wrapper for even faster responses

## Congratulations
Duration: 1

You've built a multi-agent AI system that:

- Uses **four specialized agents** with distinct system instructions
- Runs them **concurrently** using fan-out/fan-in orchestration
- **Synthesizes** their outputs into a single actionable report
- Serves it through a **web interface** with real-time agent visualization

### Key takeaways
- Multi-agent systems split complex problems across specialists
- Concurrency dramatically improves response time
- The orchestrator pattern (fan-out → fan-in → synthesize) is reusable across domains
- Gemini's system instructions make it easy to create focused agents without fine-tuning

### What's next
- Push to GitHub and add the project to your portfolio
- Try replacing the topic (agriculture) with healthcare, logistics, or education — the architecture stays the same
- Explore [Google ADK](https://google.github.io/adk-docs/) for production multi-agent systems

### Resources
- [Gemini API Documentation](https://ai.google.dev/docs)
- [Google ADK](https://google.github.io/adk-docs/)
- [Agent Design Patterns](https://www.deeplearning.ai/short-courses/multi-ai-agent-systems-with-crewai/)

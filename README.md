# AgriAlert — Multi-Agent Crop & Market Intelligence System

A multi-agent AI system where farmers describe crop problems in plain language and four specialized AI agents collaborate concurrently to diagnose, recommend treatment, estimate costs, and advise on timing.

Built with **Python**, **Gemini API**, and **Flask**. Presented at **GDG Ilorin Build with AI 2026**.

## Architecture

```
User Query
    │
    ▼
┌─────────────┐
│ Orchestrator │── parses query, fans out to agents, merges results
└─────┬───────┘
      │ concurrent dispatch (ThreadPoolExecutor)
 ┌────┼────────┬──────────┐
 ▼    ▼        ▼          ▼
Diag  Treat  Market    Weather
Agent Agent  Agent      Agent
 │    │        │          │
 └────┼────────┼──────────┘
      ▼
┌─────────────┐
│  Synthesizer │── merges all outputs into farmer-friendly report
└─────────────┘
```

### Agents

| Agent | Role | What it returns |
|-------|------|-----------------|
| Diagnosis | Identifies disease/pest from symptoms | Disease name, confidence, symptoms matched |
| Treatment | Recommends organic + chemical remedies | Treatment options, application method |
| Market | Estimates costs for inputs | Product names, price ranges (NGN), where to buy |
| Weather | Advises on treatment timing | Best application time, seasonal advice |
| Synthesizer | Merges all outputs | Farmer-friendly report |

## Quick Start

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/agrialert.git
cd agrialert
pip install -r requirements.txt
```

### 2. Set your Gemini API key

Get a free key from [AI Studio](https://aistudio.google.com/apikey):

```bash
export GOOGLE_API_KEY="your-key-here"
```

### 3. Run

```bash
python app.py
```

Open [http://localhost:8080](http://localhost:8080) in your browser.

### Google Cloud Shell

If using Cloud Shell, use **Web Preview** on port 8080 after starting the server.

## Project Structure

```
agrialert/
├── agents/
│   ├── __init__.py
│   └── agents.py          # 4 agents + orchestrator + synthesizer
├── templates/
│   └── index.html          # Frontend with agent pipeline visualization
├── app.py                  # Flask server
├── requirements.txt
├── agrialert-codelab.md    # Google Codelab source (claat format)
└── README.md
```

## Key Design Decisions

**Why concurrent execution?** Sequential execution of 4 agents = ~8s. Concurrent = ~2s. We use `ThreadPoolExecutor` to fan-out all agents simultaneously.

**Why separate agents instead of one big prompt?** Each agent has a focused system instruction, making outputs more reliable and the system easier to debug and extend.

**Why a synthesizer?** Raw agent outputs are JSON fragments. The synthesizer is itself an agent that combines them into language a farmer can act on.

## Extending

- Add **image upload** for crop photos (Gemini Vision)
- Add **agent-to-agent communication** for richer recommendations
- Replace ThreadPoolExecutor with **Google ADK** for production orchestration
- Add **memory** with a database to track regional crop patterns

## Tech Stack

- Python 3.10+
- Google Gemini API (`google-genai`)
- Flask
- HTML/CSS/JS (no framework)

## License

MIT

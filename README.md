# AI Web Research Agent

[![CI](https://github.com/sarusarvesh993-cyber/AI-Web-Research-Agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sarusarvesh993-cyber/AI-Web-Research-Agent/actions/workflows/ci.yml)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A source-first research pipeline that searches the live web, extracts readable webpage
content, and generates a structured Markdown report with traceable source IDs.

**[Try the live demo](https://ai-web-research-agent-ejn5mec3hkf7pn58hf5ck8.streamlit.app/)**

> Streamlit Community Cloud may put an inactive app to sleep. Visitors can wake it from
> the page without the developer running a local terminal.

## Highlights

- Preserves the original question in every search plan
- Enforces a real 3–8 search/fetch call budget
- Ranks results using query relevance and source quality
- Distinguishes fetched evidence from unverified search snippets
- Defends against obvious SSRF destinations and revalidates redirects
- Treats webpage content as untrusted evidence to reduce prompt-injection risk
- Adds deterministic `[S1]`, `[S2]` source identifiers
- Handles unavailable and blocked pages without inventing evidence
- Exports the final report as Markdown
- Includes mocked tests and GitHub Actions quality checks

## Architecture

```mermaid
flowchart LR
    UI[Streamlit UI] --> Agent[Bounded source-first pipeline]
    Agent --> Search[DDGS web search]
    Agent --> Fetch[Safe bounded page fetch]
    Fetch --> Extract[Trafilatura extraction]
    Search --> Context[Ranked source records]
    Extract --> Context
    Context --> LLM[OpenRouter report writer]
    LLM --> Report[Markdown report + deterministic sources]
```

This project deliberately uses a deterministic source-first pipeline rather than claiming
a full ReAct loop. Search and fetch actions are bounded and observable, while the language
model is responsible for report writing—not autonomous tool selection.

## Tech stack

- Python 3.11
- Streamlit
- OpenRouter through the OpenAI-compatible SDK
- DDGS web search
- Requests and Trafilatura
- Pytest, Ruff, Bandit, pip-audit, and GitHub Actions

## Local setup — Windows PowerShell

```powershell
git clone https://github.com/sarusarvesh993-cyber/AI-Web-Research-Agent.git
Set-Location .\AI-Web-Research-Agent

py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Copy-Item .env.example .env
code .env
```

Add your own OpenRouter key to `.env`:

```dotenv
OPENROUTER_API_KEY=your_key_here
OPENROUTER_MODEL=openrouter/free
```

Never commit `.env` or a real API key. Start the app with:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Then open <http://localhost:8501>.

## Testing and quality checks

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m compileall -q agent.py app.py tools.py tests
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m bandit -q -r agent.py app.py tools.py
.\.venv\Scripts\python.exe -m pip_audit -r requirements.txt
```

Tests mock search, HTTP, and model boundaries; they do not require a real API key or live
network access.

## Deployment

The live application is deployed from `main` on Streamlit Community Cloud. Configure these
values under **App settings → Secrets**:

```toml
OPENROUTER_API_KEY = "your-key"
OPENROUTER_MODEL = "openrouter/free"
APP_URL = "https://your-app.streamlit.app"
```

Pushing or merging changes into `main` triggers Streamlit's redeployment. The local `.env`
is intentionally not uploaded.

## Project structure

```text
.
├── .github/workflows/ci.yml   # Automated quality gate
├── tests/                     # Mocked unit and workflow tests
├── agent.py                   # Query planning, budgets, context, report generation
├── app.py                     # Streamlit interface
├── tools.py                   # Search, ranking, URL validation, and extraction
├── requirements.txt           # Runtime dependencies
├── requirements-dev.txt       # Development and CI dependencies
└── runtime.txt                # Deployment Python version
```

## Example questions

- Research Pinecone pricing, free-tier limits, and plan differences.
- Compare ChromaDB, FAISS, and Pinecone for a small startup.
- Compare Streamlit and Gradio for an internal AI prototype.
- Research the AI engineer job market in India for freshers.

## Reliability and security decisions

- Search snippets are labelled unverified and are not treated as fetched evidence.
- Only public HTTP(S) destinations are eligible for fetching.
- Redirect destinations, content types, and response sizes are checked.
- Untrusted activity text is HTML-escaped before rendering.
- Webpage text is explicitly delimited as untrusted in the model prompt.
- Sources are appended deterministically instead of relying on the model to reproduce URLs.

## Limitations

- Search providers and free OpenRouter models can be rate-limited or temporarily unavailable.
- Some websites block automated reading or require JavaScript.
- DNS validation reduces but cannot eliminate every network-level attack; production systems
  should also enforce outbound network policies.
- Model-generated summaries can still contain mistakes. Verify important claims at the cited
  source.
- The pipeline is synchronous and optimized for a portfolio demo, not high-throughput use.

## License

Released under the [MIT License](LICENSE).

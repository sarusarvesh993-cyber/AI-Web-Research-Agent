import os
import time
from dotenv import load_dotenv
from openai import OpenAI

from tools import (
    search_web_results,
    fetch_page,
    is_preferred_url,
)

load_dotenv()

def get_secret(name: str, default=None):
    """
    Read secrets from environment variables locally
    and from Streamlit secrets when deployed.
    """
    value = os.getenv(name)

    if value:
        return value

    try:
        import streamlit as st
        return st.secrets.get(name, default)
    except Exception:
        return default


OPENROUTER_MODEL = get_secret("OPENROUTER_MODEL", "openrouter/free")


def get_openrouter_client() -> OpenAI:
    """
    Create the OpenRouter client only when the model is called.

    This allows the module and unit tests to be imported without requiring
    an API key.
    """
    api_key = get_secret("OPENROUTER_API_KEY")

    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY not found. Please add it to your .env file."
        )

    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        default_headers={
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "AI Web Research Agent",
        },
    )

def build_search_queries(question: str) -> list[str]:
    """
    Build strong search queries instead of trusting the model to search generically.
    """
    q = question.lower()

    if any(word in q for word in ["job", "career", "salary", "fresher", "freshers", "hiring", "market"]):
        return [
            "AI engineer fresher salary India Naukri AmbitionBox Glassdoor",
            "AI jobs India freshers demand report NASSCOM LinkedIn",
            "AI hiring trends India report TeamLease Economic Times",
            "India artificial intelligence talent demand report NASSCOM",
            "entry level AI engineer salary India Glassdoor AmbitionBox",
            question,
        ]

    if any(word in q for word in ["compare", "comparison", "vs", "versus"]):
        return [
            question,
            f"{question} official documentation pricing",
            f"{question} startup comparison pricing scalability",
            f"{question} GitHub documentation",
        ]

    if any(word in q for word in ["pricing", "cost", "free tier"]):
        return [
            question,
            f"{question} official pricing",
            f"{question} pricing documentation",
        ]

    return [
        question,
        f"{question} official source",
        f"{question} report",
        f"{question} latest data",
    ]


def is_usable_page_text(text: str) -> bool:
    """
    Decide whether fetched page text is useful.
    """
    if not text:
        return False

    bad_phrases = [
        "Failed to fetch",
        "Could not extract",
        "Skipped blocked",
        "Fetch failed",
    ]

    if any(phrase in text for phrase in bad_phrases):
        return False

    if len(text.strip()) < 300:
        return False

    return True


def make_sources_markdown(source_records: list[dict]) -> str:
    """
    Deterministically create a sources section.
    This prevents the LLM from forgetting sources.
    """
    if not source_records:
        return "- No useful source URLs were found."

    lines = []

    for idx, source in enumerate(source_records, start=1):
        status = source.get("status", "search result")
        title = source.get("title", "Untitled source")
        url = source.get("url", "")
        snippet = source.get("snippet", "")

        if status == "fetched":
            status_label = "Fetched and read"
        else:
            status_label = "Found in search results; page could not be fully fetched"

        lines.append(
            f"{idx}. **{title}**  \n"
            f"   URL: {url}  \n"
            f"   Status: {status_label}  \n"
            f"   Search snippet: {snippet}"
        )

    return "\n\n".join(lines)


def build_research_context(question: str, source_records: list[dict]) -> str:
    """
    Build research context for the final report model.
    """
    context_blocks = []

    for idx, source in enumerate(source_records, start=1):
        title = source.get("title", "Untitled source")
        url = source.get("url", "")
        snippet = source.get("snippet", "")
        status = source.get("status", "search_result")
        content = source.get("content", "")

        block = f"""
SOURCE {idx}
Title: {title}
URL: {url}
Status: {status}
Search snippet: {snippet}
"""

        if content:
            block += f"""
Fetched page content:
{content[:5000]}
"""

        context_blocks.append(block)

    if not context_blocks:
        return "No useful source records were collected."

    return "\n\n====================\n\n".join(context_blocks)


def call_model_for_report(question: str, research_context: str, sources_markdown: str) -> str:
    """
    Ask OpenRouter model to write a final report using gathered source records.
    """

    system_prompt = """
You are a careful AI research report writer.

You must use ONLY the research context provided by the agent.

Important rules:
- Do not invent URLs.
- Do not claim that no sources were found if source URLs are present.
- You may cite search-result sources, but be honest if a page could not be fully fetched.
- If exact statistics are not available, say they could not be verified.
- Use cautious language for predictions.
- Do not use generic unsupported claims.
- The Sources section must include the URLs provided by the agent.
"""

    user_prompt = f"""
User question:
{question}

Research context collected by the agent:
{research_context}

Source URLs collected by the agent:
{sources_markdown}

Write the final answer in this markdown format:

# Research Report

## Executive Summary
- 3 concise bullets.

## Key Findings
Use clear headings.
Cite URLs from the collected source list.

## Comparison Table
If the question asks for comparison, include a table.
If not relevant, write "Not applicable."

## Sources
Use the provided source URLs.
Mention whether each source was fetched/read or only found in search results.

## What I Could Not Verify
Mention missing, uncertain, or not directly verified details.
"""

    client = get_openrouter_client()

    response = client.chat.completions.create(
        model=OPENROUTER_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
    )

    return response.choices[0].message.content or "No final report generated."


def run_research_agent(question: str, max_tool_calls: int = 6):
    """
    Source-first research agent.

    This version fixes the repeated 'no sources' issue by:
    1. Keeping search result URLs even if fetching fails.
    2. Separating fetched sources from search-result-only sources.
    3. Deterministically appending sources if the LLM forgets them.
    """

    if max_tool_calls < 3:
        max_tool_calls = 3

    yield {
        "type": "activity",
        "content": "🤔 Planning: I will search targeted sources, keep source URLs, fetch what I can, and clearly label source quality."
    }

    queries = build_search_queries(question)

    search_budget = min(4, max(2, max_tool_calls - 2))
    fetch_budget = max(1, max_tool_calls - search_budget)

    all_results = []
    seen_urls = set()

    # -------------------------
    # Step 1: Search
    # -------------------------
    for query in queries[:search_budget]:
        yield {
            "type": "activity",
            "content": f"🔍 Searching: {query}"
        }

        results = search_web_results(query, max_results=8)

        if not results:
            yield {
                "type": "activity",
                "content": "⚠️ No useful results for this query. Trying next query."
            }

        for result in results:
            url = result.get("url", "")

            if not url:
                continue

            if url in seen_urls:
                continue

            seen_urls.add(url)

            result["status"] = "search_result"
            result["content"] = ""

            all_results.append(result)

        time.sleep(1)

    if not all_results:
        yield {
            "type": "activity",
            "content": "⚠️ No useful search results were found. Final report will mention limited verification."
        }

        final_report = """
# Research Report

## Executive Summary
- I could not collect reliable source URLs for this question.
- The report cannot make strong verified claims without sources.
- Try a more specific question or increase maximum tool calls.

## Key Findings
No verified findings could be produced because no useful source URLs were collected.

## Comparison Table
Not applicable.

## Sources
- No useful source URLs were found.

## What I Could Not Verify
- Demand trends.
- Salary expectations.
- Competition level.
- Fresher-specific hiring data.
"""
        yield {
            "type": "final",
            "content": final_report
        }
        return

    # Rank preferred sources first
    all_results = sorted(
        all_results,
        key=lambda item: (
            is_preferred_url(item.get("url", "")),
            item.get("score", 0),
        ),
        reverse=True,
    )

    # -------------------------
    # Step 2: Fetch pages
    # -------------------------
    fetched_count = 0

    for source in all_results:
        if fetched_count >= fetch_budget:
            break

        url = source.get("url", "")

        yield {
            "type": "activity",
            "content": f"📄 Reading: {url}"
        }

        page_text = fetch_page(url)

        if is_usable_page_text(page_text):
            source["status"] = "fetched"
            source["content"] = page_text
            fetched_count += 1

            yield {
                "type": "activity",
                "content": f"✅ Fetched useful content from: {url}"
            }
        else:
            source["status"] = "search_result_only"
            source["content"] = ""

            yield {
                "type": "activity",
                "content": f"⚠️ Page could not be fully fetched. Keeping URL and snippet as search-result source."
            }

        time.sleep(1)

    # Keep top sources for final report
    final_sources = all_results[:8]

    fetched_sources = [s for s in final_sources if s.get("status") == "fetched"]
    search_only_sources = [s for s in final_sources if s.get("status") != "fetched"]

    yield {
        "type": "activity",
        "content": (
            f"✅ Source gathering complete. "
            f"Fetched sources: {len(fetched_sources)}. "
            f"Search-result sources kept: {len(search_only_sources)}."
        )
    }

    # -------------------------
    # Step 3: Final report
    # -------------------------
    research_context = build_research_context(question, final_sources)
    sources_markdown = make_sources_markdown(final_sources)

    yield {
        "type": "activity",
        "content": "📝 Writing final report using collected source URLs."
    }

    final_report = call_model_for_report(
        question=question,
        research_context=research_context,
        sources_markdown=sources_markdown,
    )

    # -------------------------
    # Step 4: Deterministic source appendix
    # -------------------------
    # This guarantees sources are visible even if the model writes weak Sources section.
    final_report += "\n\n---\n\n## Agent-Collected Source URLs\n\n"
    final_report += sources_markdown

    yield {
        "type": "final",
        "content": final_report
    }
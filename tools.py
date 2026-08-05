import time
from urllib.parse import urlparse

import requests
import trafilatura
from duckduckgo_search import DDGS


BLOCKED_DOMAINS = [
    "wikipedia.org",
    "geeksforgeeks.org",
    "tutorialspoint.com",
    "w3schools.com",
    "javatpoint.com",
    "quora.com",
    "reddit.com",
]

PREFERRED_DOMAINS = [
    "linkedin.com",
    "nasscom.in",
    "weforum.org",
    "teamlease.com",
    "indeed.com",
    "naukri.com",
    "glassdoor.co.in",
    "glassdoor.com",
    "ambitionbox.com",
    "economictimes.indiatimes.com",
    "timesofindia.indiatimes.com",
    "business-standard.com",
    "livemint.com",
    "mckinsey.com",
    "deloitte.com",
    "pwc.com",
    "kpmg.com",
    "ey.com",
    "gartner.com",
    "forrester.com",
    "pinecone.io",
    "trychroma.com",
    "docs.trychroma.com",
    "faiss.ai",
    "github.com",
]


def get_domain(url: str) -> str:
    """
    Extract domain from a URL.
    """
    try:
        return urlparse(url).netloc.lower().replace("www.", "")
    except Exception:
        return ""


def is_blocked_url(url: str) -> bool:
    """
    True if URL is from a generic/weak source.
    """
    domain = get_domain(url)
    return any(blocked in domain for blocked in BLOCKED_DOMAINS)


def is_preferred_url(url: str) -> bool:
    """
    True if URL is from a preferred source.
    """
    domain = get_domain(url)
    return any(preferred in domain for preferred in PREFERRED_DOMAINS)


def score_result(url: str, title: str, snippet: str) -> int:
    """
    Give higher score to preferred and relevant sources.
    """
    score = 0
    text = f"{url} {title} {snippet}".lower()

    if is_preferred_url(url):
        score += 10

    useful_words = [
        "salary",
        "jobs",
        "hiring",
        "career",
        "freshers",
        "fresher",
        "india",
        "report",
        "market",
        "demand",
        "skills",
        "ai engineer",
        "artificial intelligence",
    ]

    for word in useful_words:
        if word in text:
            score += 1

    return score


def search_web_results(query: str, max_results: int = 8) -> list[dict]:
    """
    Search the web and return structured results.

    This is stronger than returning plain text because the agent can preserve
    title, URL, snippet, domain, and source quality.
    """
    collected = []
    seen_urls = set()

    search_attempts = [
        query,
        f"{query} report",
        f"{query} latest",
    ]

    for search_query in search_attempts:
        try:
            with DDGS() as ddgs:
                results = list(
                    ddgs.text(
                        search_query,
                        region="wt-wt",
                        safesearch="moderate",
                        max_results=max_results * 2,
                    )
                )

            for result in results:
                title = result.get("title", "No title")
                url = result.get("href", "")
                snippet = result.get("body", "No snippet")

                if not url:
                    continue

                if url in seen_urls:
                    continue

                if is_blocked_url(url):
                    continue

                seen_urls.add(url)

                collected.append(
                    {
                        "title": title,
                        "url": url,
                        "snippet": snippet,
                        "domain": get_domain(url),
                        "preferred": is_preferred_url(url),
                        "score": score_result(url, title, snippet),
                    }
                )

            if collected:
                break

            time.sleep(1)

        except Exception:
            continue

    collected = sorted(
        collected,
        key=lambda item: item["score"],
        reverse=True,
    )

    return collected[:max_results]


def search_web(query: str, max_results: int = 8) -> str:
    """
    Search web and return formatted text.
    Kept for compatibility with earlier tests.
    """
    results = search_web_results(query, max_results=max_results)

    if not results:
        return "No useful search results found."

    formatted_results = []

    for item in results:
        formatted_results.append(
            f"Title: {item['title']}\n"
            f"URL: {item['url']}\n"
            f"Snippet: {item['snippet']}"
        )

    return "\n\n---\n\n".join(formatted_results)


def fetch_page(url: str) -> str:
    """
    Fetch a webpage and extract clean readable text.
    If a source blocks scraping, return a clear failure message.
    """
    try:
        if is_blocked_url(url):
            return f"Skipped blocked/generic source: {url}"

        response = requests.get(
            url,
            timeout=15,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0 Safari/537.36"
                )
            },
        )

        if response.status_code != 200:
            return f"Failed to fetch page. Status code: {response.status_code}"

        extracted_text = trafilatura.extract(
            response.text,
            include_comments=False,
            include_tables=True,
        )

        if not extracted_text:
            return "Could not extract readable content from this page."

        max_chars = 7000
        return extracted_text[:max_chars]

    except Exception as e:
        return f"Fetch failed: {str(e)}"
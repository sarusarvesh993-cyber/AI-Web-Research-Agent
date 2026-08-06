import ipaddress
import logging
import re
import socket
from urllib.parse import urljoin, urlsplit

import requests
import trafilatura
from ddgs import DDGS
from ddgs.exceptions import DDGSException

logger = logging.getLogger(__name__)

BLOCKED_DOMAINS = {
    "geeksforgeeks.org",
    "javatpoint.com",
    "quora.com",
    "reddit.com",
    "tutorialspoint.com",
    "w3schools.com",
    "wikipedia.org",
}

PREFERRED_DOMAINS = {
    "ambitionbox.com",
    "business-standard.com",
    "deloitte.com",
    "docs.trychroma.com",
    "economictimes.indiatimes.com",
    "ey.com",
    "faiss.ai",
    "forrester.com",
    "gartner.com",
    "github.com",
    "glassdoor.co.in",
    "glassdoor.com",
    "indeed.com",
    "kpmg.com",
    "linkedin.com",
    "livemint.com",
    "mckinsey.com",
    "nasscom.in",
    "naukri.com",
    "pinecone.io",
    "pwc.com",
    "teamlease.com",
    "timesofindia.indiatimes.com",
    "trychroma.com",
    "weforum.org",
}

ALLOWED_CONTENT_TYPES = (
    "application/xhtml+xml",
    "text/html",
    "text/plain",
)
MAX_DOWNLOAD_BYTES = 2_000_000
MAX_REDIRECTS = 3
REQUEST_TIMEOUT = (5, 15)
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)
STOP_WORDS = {
    "about",
    "and",
    "are",
    "for",
    "from",
    "how",
    "into",
    "latest",
    "of",
    "official",
    "report",
    "the",
    "to",
    "what",
    "with",
}


def get_domain(url: str) -> str:
    """Return a normalized hostname or an empty string for an invalid URL."""
    try:
        domain = (urlsplit(url).hostname or "").lower().rstrip(".")
        return domain.removeprefix("www.")
    except ValueError:
        return ""


def domain_matches(domain: str, expected: str) -> bool:
    """Match an exact domain or one of its subdomains."""
    return domain == expected or domain.endswith(f".{expected}")


def is_blocked_url(url: str) -> bool:
    """Return whether a URL belongs to a deliberately excluded domain."""
    domain = get_domain(url)
    return any(domain_matches(domain, blocked) for blocked in BLOCKED_DOMAINS)


def is_preferred_url(url: str) -> bool:
    """Return whether a URL belongs to a generally authoritative domain."""
    domain = get_domain(url)
    return any(domain_matches(domain, preferred) for preferred in PREFERRED_DOMAINS)


def _is_public_ip(address: str) -> bool:
    try:
        return ipaddress.ip_address(address).is_global
    except ValueError:
        return False


def is_safe_public_url(url: str) -> bool:
    """Allow only public HTTP(S) destinations to reduce SSRF exposure."""
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False

    if parsed.scheme not in {"http", "https"}:
        return False
    if not parsed.hostname or parsed.username or parsed.password:
        return False

    hostname = parsed.hostname.rstrip(".")
    if hostname.lower() == "localhost":
        return False

    try:
        addresses = {
            result[4][0]
            for result in socket.getaddrinfo(
                hostname,
                parsed.port or (443 if parsed.scheme == "https" else 80),
                type=socket.SOCK_STREAM,
            )
        }
    except (OSError, ValueError):
        return False

    return bool(addresses) and all(_is_public_ip(address) for address in addresses)


def _query_terms(query: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]+", query.lower())
        if len(token) > 2 and token not in STOP_WORDS
    }


def score_result(query: str, url: str, title: str, snippet: str) -> int:
    """Score authority and relevance against the current query."""
    score = 3 if is_preferred_url(url) else 0
    text = f"{get_domain(url)} {title} {snippet}".lower()
    score += sum(1 for term in _query_terms(query) if term in text)
    return score


def search_web_results(query: str, max_results: int = 8) -> list[dict]:
    """Perform one web search and return structured, ranked results."""
    collected: list[dict] = []
    seen_urls: set[str] = set()

    try:
        with DDGS() as ddgs:
            results = ddgs.text(
                query,
                region="wt-wt",
                safesearch="moderate",
                max_results=max_results * 2,
            )

            for result in results:
                title = result.get("title", "No title")
                url = result.get("href", "")
                snippet = result.get("body", "No snippet")

                if not url or url in seen_urls or is_blocked_url(url):
                    continue
                if urlsplit(url).scheme not in {"http", "https"}:
                    continue

                seen_urls.add(url)
                collected.append(
                    {
                        "title": title,
                        "url": url,
                        "snippet": snippet,
                        "domain": get_domain(url),
                        "preferred": is_preferred_url(url),
                        "score": score_result(query, url, title, snippet),
                    }
                )
    except (DDGSException, OSError, RuntimeError, ValueError) as exc:
        logger.warning("Search failed for %r: %s", query, exc)
        return []

    return sorted(collected, key=lambda item: item["score"], reverse=True)[:max_results]


def search_web(query: str, max_results: int = 8) -> str:
    """Search the web and return a human-readable representation."""
    results = search_web_results(query, max_results=max_results)

    if not results:
        return "No useful search results found."

    return "\n\n---\n\n".join(
        f"Title: {item['title']}\nURL: {item['url']}\nSnippet: {item['snippet']}"
        for item in results
    )


def _decode_response(body: bytes, encoding: str | None) -> str:
    return body.decode(encoding or "utf-8", errors="replace")


def fetch_page(url: str) -> str:
    """Fetch and extract a bounded amount of text from a public webpage."""
    if is_blocked_url(url):
        return f"Skipped blocked/generic source: {url}"

    current_url = url

    try:
        for redirect_number in range(MAX_REDIRECTS + 1):
            if not is_safe_public_url(current_url):
                return "Fetch failed: URL is not a safe public HTTP(S) destination."

            response = requests.get(
                current_url,
                timeout=REQUEST_TIMEOUT,
                headers={"User-Agent": USER_AGENT},
                allow_redirects=False,
                stream=True,
            )

            if response.is_redirect or response.is_permanent_redirect:
                location = response.headers.get("Location")
                response.close()
                if not location:
                    return "Fetch failed: redirect had no destination."
                if redirect_number >= MAX_REDIRECTS:
                    return "Fetch failed: too many redirects."
                current_url = urljoin(current_url, location)
                continue

            if response.status_code != 200:
                response.close()
                return f"Failed to fetch page. Status code: {response.status_code}"

            content_type = response.headers.get("Content-Type", "").lower()
            if content_type and not any(
                allowed_type in content_type for allowed_type in ALLOWED_CONTENT_TYPES
            ):
                response.close()
                return f"Fetch failed: unsupported content type: {content_type}"

            declared_size = response.headers.get("Content-Length")
            if declared_size and int(declared_size) > MAX_DOWNLOAD_BYTES:
                response.close()
                return "Fetch failed: page exceeded the download limit."

            body = bytearray()
            for chunk in response.iter_content(chunk_size=65_536):
                body.extend(chunk)
                if len(body) > MAX_DOWNLOAD_BYTES:
                    response.close()
                    return "Fetch failed: page exceeded the download limit."

            encoding = response.encoding
            response.close()
            html = _decode_response(bytes(body), encoding)
            extracted_text = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=True,
            )

            if not extracted_text:
                return "Could not extract readable content from this page."

            return extracted_text[:7000]
    except (requests.RequestException, OSError, UnicodeError, ValueError) as exc:
        logger.warning("Fetch failed for %s: %s", current_url, exc)
        return f"Fetch failed: {exc!s}"

    return "Fetch failed: too many redirects."

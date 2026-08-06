from unittest.mock import Mock

import tools


def test_domain_matching_uses_boundaries():
    assert tools.is_blocked_url("https://en.wikipedia.org/wiki/Test")
    assert not tools.is_blocked_url("https://notwikipedia.org/article")
    assert tools.is_preferred_url("https://docs.github.com/actions")
    assert not tools.is_preferred_url("https://evilgithub.com/phishing")


def test_safe_url_rejects_local_and_non_http_destinations(monkeypatch):
    assert not tools.is_safe_public_url("file:///etc/passwd")
    assert not tools.is_safe_public_url("http://localhost/admin")
    assert not tools.is_safe_public_url("http://user:password@example.com")

    monkeypatch.setattr(
        tools.socket,
        "getaddrinfo",
        lambda *_args, **_kwargs: [(None, None, None, None, ("127.0.0.1", 80))],
    )
    assert not tools.is_safe_public_url("http://example.com")


def test_safe_url_accepts_public_address(monkeypatch):
    monkeypatch.setattr(
        tools.socket,
        "getaddrinfo",
        lambda *_args, **_kwargs: [(None, None, None, None, ("93.184.216.34", 443))],
    )

    assert tools.is_safe_public_url("https://example.com/page")


def test_score_uses_query_relevance():
    relevant = tools.score_result(
        "pinecone pricing",
        "https://example.com",
        "Pinecone pricing guide",
        "Current plans",
    )
    irrelevant = tools.score_result(
        "pinecone pricing",
        "https://example.com",
        "Cooking guide",
        "Current recipes",
    )

    assert relevant > irrelevant


def test_search_returns_ranked_structured_results(monkeypatch):
    class FakeDDGS:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def text(self, *_args, **_kwargs):
            return [
                {
                    "title": "Irrelevant",
                    "href": "https://example.com/a",
                    "body": "Other text",
                },
                {
                    "title": "Pinecone pricing",
                    "href": "https://www.pinecone.io/pricing/",
                    "body": "Official Pinecone plans",
                },
            ]

    monkeypatch.setattr(tools, "DDGS", FakeDDGS)

    results = tools.search_web_results("pinecone pricing", max_results=2)

    assert len(results) == 2
    assert results[0]["domain"] == "pinecone.io"
    assert results[0]["preferred"] is True


def test_fetch_rejects_unsafe_url_without_request(monkeypatch):
    request = Mock()
    monkeypatch.setattr(tools.requests, "get", request)
    monkeypatch.setattr(tools, "is_safe_public_url", lambda _url: False)

    result = tools.fetch_page("http://127.0.0.1/private")

    assert "not a safe public" in result
    request.assert_not_called()


def test_fetch_extracts_bounded_html(monkeypatch):
    response = Mock()
    response.is_redirect = False
    response.is_permanent_redirect = False
    response.status_code = 200
    response.headers = {"Content-Type": "text/html; charset=utf-8"}
    response.encoding = "utf-8"
    response.iter_content.return_value = [b"<html><body>Useful article</body></html>"]

    monkeypatch.setattr(tools, "is_safe_public_url", lambda _url: True)
    monkeypatch.setattr(tools.requests, "get", lambda *_args, **_kwargs: response)
    monkeypatch.setattr(tools.trafilatura, "extract", lambda *_args, **_kwargs: "x" * 8000)

    result = tools.fetch_page("https://example.com/article")

    assert len(result) == 7000
    response.close.assert_called_once()


def test_fetch_revalidates_redirect(monkeypatch):
    response = Mock()
    response.is_redirect = True
    response.is_permanent_redirect = False
    response.headers = {"Location": "http://127.0.0.1/private"}

    checked_urls = []

    def fake_safety_check(url):
        checked_urls.append(url)
        return "127.0.0.1" not in url

    monkeypatch.setattr(tools, "is_safe_public_url", fake_safety_check)
    monkeypatch.setattr(tools.requests, "get", lambda *_args, **_kwargs: response)

    result = tools.fetch_page("https://example.com/redirect")

    assert "not a safe public" in result
    assert checked_urls == ["https://example.com/redirect", "http://127.0.0.1/private"]

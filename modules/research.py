import ipaddress
import json
import re
import socket
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qs, quote_plus, urljoin, urlparse

import requests
from bs4 import BeautifulSoup


GOOGLE_NEWS_URL = (
    "https://news.google.com/rss/search?q={}"
    "&hl=en-US&gl=US&ceid=US:en"
)
DUCKDUCKGO_URL = "https://html.duckduckgo.com/html/"
GOOGLE_BATCH_URL = (
    "https://news.google.com/_/DotsSplashUi/data/batchexecute"
)
OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "llama3.2:3b"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    )
}

BLOCKED_PHRASES = (
    "sign up to see",
    "sign up for our newsletter",
    "subscribe to our newsletter",
    "email address",
    "newsletter signup",
    "read more stories",
    "advertisement",
    "thank you for visiting nature.com",
    "you are using a browser version",
    "limited support for css",
    "turn off compatibility mode",
    "internet explorer",
    "displaying the site without styles",
)

STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "and", "or",
    "of", "to", "in", "on", "for", "with", "by", "from", "that",
    "this", "it", "as", "at", "be", "has", "have", "had", "their",
    "its", "they", "them", "which", "could", "would", "should",
    "can", "will", "may", "might", "about", "after", "before",
    "into", "than", "then", "also", "more", "most", "some", "such",
    "article", "report", "says", "said", "according"
}


def clean_text(text):
    return re.sub(r"\s+", " ", text or "").strip()


def is_public_url(url):
    """Allow only public HTTP/HTTPS destinations."""
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        if not parsed.hostname or parsed.username or parsed.password:
            return False

        hostname = parsed.hostname.lower()
        if hostname == "localhost" or hostname.endswith(".localhost"):
            return False

        addresses = socket.getaddrinfo(
            hostname, None, type=socket.SOCK_STREAM
        )
        if not addresses:
            return False

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])
            if not ip.is_global:
                return False
        return True
    except (ValueError, OSError):
        return False


def safe_get(url, timeout=20):
    """Fetch a public URL and validate each redirect destination."""
    current_url = url
    for _ in range(5):
        if not is_public_url(current_url):
            raise ValueError("URL is not a public address.")

        response = requests.get(
            current_url,
            headers=HEADERS,
            timeout=timeout,
            allow_redirects=False
        )
        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location")
            if not location:
                return response
            current_url = urljoin(current_url, location)
            continue

        response.raise_for_status()
        return response

    raise ValueError("Too many redirects.")


def search_google_news(query, max_results=8):
    """Search Google News using its public RSS feed."""
    response = requests.get(
        GOOGLE_NEWS_URL.format(quote_plus(query)),
        headers=HEADERS,
        timeout=25
    )
    response.raise_for_status()
    root = ET.fromstring(response.content)

    results = []
    for item in root.findall(".//item"):
        title = clean_text(item.findtext("title", ""))
        link = item.findtext("link", "") or ""
        article_url = clean_text(link)
        description = item.findtext("description", "") or ""
        snippet = clean_text(
            BeautifulSoup(description, "html.parser").get_text(" ", strip=True)
        )

        source_element = item.find("source")
        source = clean_text(source_element.text if source_element is not None else "")
        source_url = (
            source_element.get("url", "")
            if source_element is not None else ""
        )

        published = item.findtext("pubDate", "") or ""
        if published:
            try:
                published = parsedate_to_datetime(
                    published
                ).astimezone().strftime("%Y-%m-%d %H:%M")
            except (ValueError, TypeError, OverflowError):
                pass

        if not title or not article_url:
            continue

        results.append({
            "title": title,
            "snippet": snippet,
            "url": article_url,
            "google_news_url": article_url,
            "domain": urlparse(source_url).netloc or source,
            "source": source or urlparse(source_url).netloc or "Unknown source",
            "source_url": source_url,
            "published": published,
            "content": "",
            "content_extracted": False,
            "summary_points": []
        })
        if len(results) >= max_results:
            break
    return results


def resolve_google_news_url(google_url):
    """Resolve a Google News article URL to the original publisher URL."""
    try:
        parsed = urlparse(google_url)
        if parsed.hostname != "news.google.com":
            return google_url

        match = re.search(r"/(?:rss/)?articles/([^/?]+)", parsed.path)
        if not match:
            return google_url

        article_id = match.group(1)

        page = requests.get(
            f"https://news.google.com/rss/articles/{article_id}",
            headers=HEADERS,
            timeout=25
        )
        page.raise_for_status()

        signature = re.search(
            r'data-n-a-sg="([^"]+)"', page.text
        )
        timestamp = re.search(
            r'data-n-a-ts="([^"]+)"', page.text
        )

        if not signature or not timestamp:
            return google_url

        inner = [
            "garturlreq",
            [
                [
                    "X", "X", ["X", "X"], None, None, 1, 1,
                    "US:en", None, 1, None, None, None, None,
                    None, 0, 1
                ],
                "X", "X", 1, [1, 1, 1], 1, 1,
                None, 0, 0, None, 0
            ],
            article_id,
            int(timestamp.group(1)),
            signature.group(1)
        ]

        response = requests.post(
            "https://news.google.com/_/DotsSplashUi/data/batchexecute?rpcids=Fbv4je",
            data={
                "f.req": json.dumps(
                    [[["Fbv4je", json.dumps(inner), None, "generic"]]]
                )
            },
            headers={
                **HEADERS,
                "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
                "Referer": "https://news.google.com/"
            },
            timeout=25
        )
        response.raise_for_status()

        for line in response.text.splitlines():
            if not line.startswith("[["):
                continue

            try:
                rows = json.loads(line)
                for row in rows:
                    if row[1] == "Fbv4je" and row[2]:
                        payload = json.loads(row[2])
                        original_url = payload[1]

                        if (
                            isinstance(original_url, str)
                            and original_url.startswith(("https://", "http://"))
                            and is_public_url(original_url)
                        ):
                            return original_url
            except (ValueError, TypeError, IndexError, KeyError):
                continue

    except (
        requests.RequestException, ValueError, TypeError,
        IndexError, KeyError, AttributeError
    ):
        pass

    return google_url

def extract_article_content(url):
    """Extract article text using Trafilatura and BeautifulSoup fallback."""
    if not is_public_url(url):
        return ""

    try:
        response = safe_get(url, timeout=25)
        if "html" not in response.headers.get("Content-Type", "").lower():
            return ""

        html = response.text

        try:
            import trafilatura
            extracted = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=False,
                include_links=False,
                favor_precision=True,
                deduplicate=True
            )
            extracted = clean_text(extracted or "")
            if len(extracted) >= 500:
                return extracted[:15000]
        except Exception:
            pass

        soup = BeautifulSoup(html, "html.parser")

        for tag in soup.find_all([
            "script", "style", "noscript", "svg", "form",
            "button", "nav", "footer", "iframe", "header", "aside"
        ]):
            tag.decompose()

        selectors = [
            "article", '[itemprop="articleBody"]',
            ".article-body", ".article-content",
            ".post-content", ".story-body",
            ".entry-content", "main", "body"
        ]

        best_text = ""

        for selector in selectors:
            for candidate in soup.select(selector):
                paragraphs = []

                for element in candidate.find_all(["h2", "h3", "p"]):
                    text = clean_text(element.get_text(" ", strip=True))
                    if len(text) < 60:
                        continue
                    if any(p in text.lower() for p in BLOCKED_PHRASES):
                        continue
                    paragraphs.append(text)

                candidate_text = "\n\n".join(dict.fromkeys(paragraphs))
                if len(candidate_text) > len(best_text):
                    best_text = candidate_text

        return best_text[:15000] if len(best_text) >= 300 else ""

    except (
        requests.RequestException, ValueError,
        OSError, AttributeError
    ):
        return ""

def extract_real_url(href):
    if not href:
        return None
    parsed = urlparse(href)
    if "duckduckgo.com" in parsed.netloc.lower():
        destination = parse_qs(parsed.query).get("uddg", [None])[0]
        return destination
    if parsed.scheme in ("http", "https"):
        return href
    return None


def search_duckduckgo(query, max_results=8):
    response = requests.post(
        DUCKDUCKGO_URL,
        data={"q": query},
        headers=HEADERS,
        timeout=20
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    results = []
    for block in soup.select(".result"):
        title_tag = block.select_one(".result__a")
        snippet_tag = block.select_one(".result__snippet")
        if not title_tag:
            continue

        title = clean_text(title_tag.get_text(" ", strip=True))
        snippet = clean_text(
            snippet_tag.get_text(" ", strip=True) if snippet_tag else ""
        )
        url = extract_real_url(title_tag.get("href", ""))
        if not title or not url:
            continue

        parsed = urlparse(url)
        results.append({
            "title": title,
            "snippet": snippet,
            "url": url,
            "google_news_url": "",
            "domain": parsed.netloc,
            "source": parsed.netloc or "Unknown source",
            "source_url": "",
            "published": "",
            "content": "",
            "content_extracted": False,
            "summary_points": []
        })
        if len(results) >= max_results:
            break
    return results


def search_web(query, max_results=8):
    try:
        results = search_google_news(query, max_results)
        if results:
            return results
    except (requests.RequestException, ET.ParseError, ValueError):
        pass
    return search_duckduckgo(query, max_results)


def enrich_results(results, max_articles=5):
    """Resolve publisher links and attempt extraction for the selected articles."""
    for index, result in enumerate(results):
        google_url = result.get("google_news_url", "")
        if google_url:
            original_url = resolve_google_news_url(google_url)
            if original_url and original_url != google_url:
                result["url"] = original_url
            time.sleep(0.25)

        if index < max_articles:
            content = extract_article_content(result.get("url", ""))
            result["content"] = content
            result["content_extracted"] = bool(content)
            if content:
                result["snippet"] = content[:500]
            time.sleep(0.25)
    return results


def _keywords(text):
    words = re.findall(r"\b[a-z][a-z'-]{2,}\b", (text or "").lower())
    return {word for word in words if word not in STOP_WORDS}


def are_similar_findings(first, second, threshold=0.48):
    """Compare meaningful terms to filter repeated findings."""
    a = _keywords(first)
    b = _keywords(second)
    if not a or not b:
        return False
    return len(a & b) / max(1, len(a | b)) >= threshold


def validate_summary_numbers(summary, article):
    """Reject numeric claims whose numeric tokens are absent from the article."""
    pattern = r"\b\d+(?:[.,]\d+)?%?\b"
    summary_numbers = set(re.findall(pattern, summary))
    article_numbers = set(re.findall(pattern, article))
    return summary_numbers.issubset(article_numbers)


def normalize_evidence(text):
    """Normalize whitespace and case for evidence matching."""
    return clean_text(text).casefold()


def is_grounded_finding(finding, article):
    """Accept a finding only if its sentence exists in the article."""
    finding = re.sub(
        r"^\s*(?:[-*•]|\d+[.)])\s*", "", finding or ""
    ).strip().strip('"“”').strip()

    if len(finding) < 65 or len(finding) > 550:
        return False

    lowered = finding.casefold()

    rejected = (
        "here are ", "here is ", "finding one",
        "finding two", "finding 1", "finding 2",
        "the article ", "the text ", "in conclusion"
    )

    if lowered.startswith(rejected):
        return False

    if any(p in lowered for p in BLOCKED_PHRASES):
        return False

    return normalize_evidence(finding) in normalize_evidence(article)


def _split_model_points(text):
    """Parse candidate sentences from model output."""
    points = []

    for line in (text or "").splitlines():
        line = re.sub(
            r"^\s*(?:[-*•]|\d+[.)])\s*", "", line
        )
        line = clean_text(line).strip('"“”').strip()

        if line and line not in points:
            points.append(line)

    return points

def _ollama_summary(title, source, content):
    """Select exact evidence sentences from an article."""
    prompt = f"""
You are a research evidence selector.

TITLE: {title}
PUBLISHER: {source}

ARTICLE:
{content[:6500]}

Instructions:
- Select at most TWO important sentences.
- Copy each sentence EXACTLY as written.
- Never paraphrase or invent information.
- Do not add explanations or introductory phrases.
- Do not invent numbers, dates, names or causes.
- Do not repeat the same information.
- Return NONE if no useful sentence exists.

Return only original sentences, one per line.
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": OLLAMA_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": False,
            "options": {"temperature": 0, "num_predict": 300}
        },
        timeout=180
    )
    response.raise_for_status()

    answer = response.json().get("message", {}).get("content", "")
    answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL)

    if answer.strip().upper() == "NONE":
        return []

    accepted = []
    for point in _split_model_points(answer):
        if is_grounded_finding(point, content) and point not in accepted:
            accepted.append(point)
        if len(accepted) == 2:
            break

    return accepted

def _extractive_points(content, limit=2):
    """Fallback: select source sentences without inventing a paraphrase."""
    parts = re.split(r"(?<=[.!?])\s+", (content or "").replace("\n", " "))
    selected = []
    for sentence in parts:
        sentence = clean_text(sentence)
        if len(sentence) < 65 or len(sentence) > 550:
            continue
        lowered = sentence.lower()
        if any(phrase in lowered for phrase in BLOCKED_PHRASES):
            continue
        if sentence not in selected:
            selected.append(sentence)
        if len(selected) >= limit:
            break
    return selected


def generate_summary(results):
    """Generate evidence-grounded findings and merge repeated information."""
    all_findings = []

    for result in results:
        content = result.get("content", "")
        if not content:
            result["summary_points"] = []
            continue

        source = result.get("source") or result.get("domain") or "Unknown source"
        title = result.get("title") or "Untitled article"

        try:
            candidates = _ollama_summary(title, source, content)
        except (
            requests.RequestException, ValueError, KeyError, TypeError
        ):
            candidates = []

        accepted = []

        for point in candidates:
            if not is_grounded_finding(point, content):
                continue

            if any(
                are_similar_findings(point, old, threshold=0.45)
                for old in accepted
            ):
                continue

            accepted.append(point)
            if len(accepted) == 2:
                break

        if not accepted:
            accepted = [
                sentence
                for sentence in _extractive_points(content, limit=2)
                if is_grounded_finding(sentence, content)
            ]

        result["summary_points"] = accepted

        for point in accepted:
            duplicate = next(
                (
                    item for item in all_findings
                    if are_similar_findings(
                        point, item["text"], threshold=0.38
                    )
                ),
                None
            )

            if duplicate:
                related = duplicate.setdefault("related_sources", [])
                if source not in related:
                    related.append(source)
                continue

            all_findings.append({
                "text": point,
                "source": source,
                "title": title,
                "url": result.get("url", ""),
                "related_sources": [source]
            })

    return all_findings[:10]

def conduct_research(query):
    """Search, extract publisher articles and produce attributed findings."""
    query = clean_text(query)
    if len(query) < 3:
        raise ValueError(
            "Please enter a research topic with at least 3 characters."
        )
    if len(query) > 300:
        raise ValueError(
            "Research query is too long. Maximum is 300 characters."
        )

    results = search_web(query)
    if not results:
        raise ValueError(
            "No search results were found. Please try another topic later."
        )

    results = enrich_results(results, max_articles=5)
    summary = generate_summary(results)

    extracted_count = sum(
        1 for item in results if item.get("content_extracted")
    )
    summarized_count = sum(
        1 for item in results if item.get("summary_points")
    )

    return {
        "query": query,
        "results": results,
        "summary": summary,
        "total_results": len(results),
        "articles_read": extracted_count,
        "articles_summarized": summarized_count,
        "searched_at": datetime.now().astimezone().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }

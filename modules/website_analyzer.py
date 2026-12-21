
import re
import socket
import ipaddress
from collections import Counter
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup


def validate_website_url(url):
    """Validate URL and prevent access to private/local IP addresses."""

    url = url.strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Please enter a valid website URL.")

    if parsed.username or parsed.password:
        raise ValueError("URLs containing login credentials are not supported.")

    try:
        addresses = socket.getaddrinfo(
            parsed.hostname, None, type=socket.SOCK_STREAM
        )

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                raise ValueError("Local and private addresses are not allowed.")

    except socket.gaierror:
        raise ValueError("Website address could not be found.")

    return url


def analyze_website(url):
    """Fetch and analyze a public website."""

    url = validate_website_url(url)

    headers = {
        "User-Agent": "InsightIQ-AI/1.0 Website Analyzer"
    }

    response = requests.get(
        url,
        headers=headers,
        timeout=15,
        allow_redirects=False
    )

    if response.is_redirect:
        raise ValueError(
            "This website redirected the request. Enter its final URL directly."
        )

    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "")

    if "text/html" not in content_type.lower():
        raise ValueError("The URL does not return an HTML webpage.")

    soup = BeautifulSoup(response.text, "html.parser")

    title = soup.title.get_text(strip=True) if soup.title else "No title found"

    description_tag = soup.find(
        "meta", attrs={"name": re.compile("^description$", re.I)}
    )

    description = (
        description_tag.get("content", "").strip()
        if description_tag else "No description found"
    )

    h1_tags = [
        tag.get_text(" ", strip=True)
        for tag in soup.find_all("h1")
    ]

    h2_tags = [
        tag.get_text(" ", strip=True)
        for tag in soup.find_all("h2")
    ]

    links_count = len(soup.find_all("a", href=True))
    images_count = len(soup.find_all("img"))

    for element in soup(["script", "style", "noscript", "svg"]):
        element.decompose()

    page_text = soup.get_text(" ", strip=True)

    words = re.findall(r"\b[a-zA-Z]{3,}\b", page_text.lower())
    common_words = Counter(words).most_common(10)

    return {
        "url": url,
        "status_code": response.status_code,
        "title": title,
        "description": description,
        "h1": h1_tags,
        "h2": h2_tags,
        "links_count": links_count,
        "images_count": images_count,
        "words_count": len(words),
        "common_words": common_words,
        "content_length": len(page_text)
       }

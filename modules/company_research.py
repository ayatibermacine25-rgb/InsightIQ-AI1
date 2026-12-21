
import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from modules.website_analyzer import validate_website_url


HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; InsightIQ-AI/1.0)"
}

SOCIAL_DOMAINS = {
    "linkedin": "linkedin.com",
    "facebook": "facebook.com",
    "instagram": "instagram.com",
    "youtube": "youtube.com",
    "twitter": "twitter.com",
    "x": "x.com"
}


def fetch_page(url):
    """Fetch a public HTML page and safely handle redirects."""

    current_url = validate_website_url(url)

    for _ in range(6):
        response = requests.get(
            current_url,
            headers=HEADERS,
            timeout=20,
            allow_redirects=False
        )

        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location")

            if not location:
                raise ValueError("Website returned an invalid redirect.")

            next_url = urljoin(current_url, location)

            # Validate every redirect destination
            current_url = validate_website_url(next_url)
            continue

        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "")

        if "text/html" not in content_type.lower():
            raise ValueError("The website did not return an HTML page.")

        return BeautifulSoup(response.text, "html.parser")

    raise ValueError("Too many website redirects.")


def analyze_company(company_name, website):
    """Build a basic company profile from its official website."""

    website = validate_website_url(website)

    parsed = urlparse(website)
    domain = parsed.netloc.lower()

    soup = fetch_page(website)

    if soup is None:
        raise ValueError("Could not read the company's website.")

    title = (
        soup.title.get_text(" ", strip=True)
        if soup.title else company_name
    )

    description_tag = soup.find(
        "meta",
        attrs={"name": re.compile("^description$", re.I)}
    )

    description = (
        description_tag.get("content", "").strip()
        if description_tag else "No company description found."
    )

    # Extract visible text
    for element in soup(["script", "style", "noscript", "svg"]):
        element.decompose()

    page_text = soup.get_text(" ", strip=True)

    # Extract public email addresses
    emails = sorted(set(re.findall(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        page_text
    )))

    # Extract public phone numbers
    phones = sorted(set(re.findall(
        r"\+?\d[\d\s().-]{7,}\d",
        page_text
    )))

    # Extract social media links
    social_links = {}

    for link in soup.find_all("a", href=True):
        href = link["href"].strip()
        parsed_social = urlparse(href)

        social_host = parsed_social.netloc.lower()

        for platform, social_domain in SOCIAL_DOMAINS.items():
            if (
                social_host == social_domain
                or social_host.endswith("." + social_domain)
            ):
                social_links[platform] = href

    # Find About and Contact pages on the same domain
    page_links = {}

    for link in soup.find_all("a", href=True):
        href = urljoin(website, link["href"])
        parsed_link = urlparse(href)

        if parsed_link.netloc.lower() != domain:
            continue

        label = (
            link.get_text(" ", strip=True)
            + " "
            + parsed_link.path
        ).lower()

        if "about" in label and "about" not in page_links:
            page_links["about"] = href

        if (
            any(word in label for word in ["contact", "contact-us"])
            and "contact" not in page_links
        ):
            page_links["contact"] = href

    # Fetch About and Contact pages
    additional_pages = {}

    for page_type, page_url in page_links.items():
        try:
            page_soup = fetch_page(page_url)

            if page_soup:
                for element in page_soup(
                    ["script", "style", "noscript", "svg"]
                ):
                    element.decompose()

                additional_pages[page_type] = page_soup.get_text(
                    " ", strip=True
                )[:2500]

        except (requests.RequestException, ValueError):
            continue

    # Collect headings
    headings = [
        heading.get_text(" ", strip=True)
        for heading in soup.find_all(["h1", "h2"])
    ]

    return {
        "company_name": company_name or title,
        "website": website,
        "domain": domain,
        "title": title,
        "description": description,
        "emails": emails,
        "phones": phones[:10],
        "social_links": social_links,
        "headings": headings[:15],
        "about_text": additional_pages.get("about", ""),
        "contact_text": additional_pages.get("contact", "")
    }
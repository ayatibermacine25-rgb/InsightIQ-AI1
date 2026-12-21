from urllib.parse import urlparse

from modules.company_research import fetch_page
from modules.website_analyzer import validate_website_url


def analyze_seo(url):

    url = validate_website_url(url)
    soup = fetch_page(url)

    if soup is None:
        raise ValueError("Could not read the website.")

    parsed_url = urlparse(url)

    # Page title
    title_tag = soup.find("title")
    title = title_tag.get_text(" ", strip=True) if title_tag else ""

    # Meta description
    description_tag = soup.find(
        "meta",
        attrs={"name": lambda value: value and value.lower() == "description"}
    )

    description = (
        description_tag.get("content", "").strip()
        if description_tag else ""
    )

    # Headings
    h1_tags = soup.find_all("h1")
    h2_tags = soup.find_all("h2")

    # Canonical URL
    canonical_tag = soup.find(
        "link",
        rel=lambda value: value and "canonical" in value
    )

    canonical = (
        canonical_tag.get("href", "").strip()
        if canonical_tag else ""
    )

    # Mobile viewport
    viewport_tag = soup.find(
        "meta",
        attrs={"name": lambda value: value and value.lower() == "viewport"}
    )

    # Robots
    robots_tag = soup.find(
        "meta",
        attrs={"name": lambda value: value and value.lower() == "robots"}
    )

    robots = (
        robots_tag.get("content", "").strip()
        if robots_tag else "Not specified"
    )

    # Images
    images = soup.find_all("img")

    images_with_alt = [
        image for image in images
        if image.get("alt", "").strip()
    ]

    # Visible text
    for element in soup(["script", "style", "noscript", "svg"]):
        element.decompose()

    page_text = soup.get_text(" ", strip=True)
    word_count = len(page_text.split())

    links_count = len(soup.find_all("a", href=True))

    # SEO score
    checks = []
    score = 0

    def add_check(name, passed, points, details):
        nonlocal score

        if passed:
            score += points

        checks.append({
            "name": name,
            "status": "Good" if passed else "Needs improvement",
            "passed": passed,
            "points": points if passed else 0,
            "max_points": points,
            "details": details
        })

    add_check(
        "Page Title",
        bool(title) and 30 <= len(title) <= 60,
        15,
        f"Title length: {len(title)} characters."
    )

    add_check(
        "Meta Description",
        bool(description) and 70 <= len(description) <= 160,
        15,
        f"Description length: {len(description)} characters."
    )

    add_check(
        "H1 Heading",
        len(h1_tags) == 1,
        10,
        f"Found {len(h1_tags)} H1 headings."
    )

    add_check(
        "Canonical URL",
        bool(canonical),
        10,
        "Canonical URL is present." if canonical else "Canonical URL is missing."
    )

    add_check(
        "Mobile Viewport",
        viewport_tag is not None,
        10,
        "Viewport is present." if viewport_tag else "Viewport is missing."
    )

    add_check(
        "HTTPS Security",
        parsed_url.scheme == "https",
        10,
        "HTTPS enabled." if parsed_url.scheme == "https" else "HTTPS is missing."
    )

    image_ratio = (
        len(images_with_alt) / len(images) if images else 1
    )

    add_check(
        "Image Alt Text",
        image_ratio >= 0.9,
        10,
        f"{len(images_with_alt)} of {len(images)} images have alt text."
    )

    add_check(
        "Heading Structure",
        len(h1_tags) >= 1 and len(h2_tags) >= 1,
        10,
        f"Found {len(h1_tags)} H1 and {len(h2_tags)} H2 headings."
    )

    add_check(
        "Content Length",
        word_count >= 300,
        10,
        f"Found {word_count} words."
    )

    # Recommendations
    recommendations = []

    if not title:
        recommendations.append("Add a descriptive page title.")
    elif len(title) < 30:
        recommendations.append("Make the page title more descriptive.")
    elif len(title) > 60:
        recommendations.append("Shorten the page title.")

    if not description:
        recommendations.append("Add a meta description.")
    elif len(description) < 70 or len(description) > 160:
        recommendations.append("Optimize the meta description length.")

    if len(h1_tags) == 0:
        recommendations.append("Add an H1 heading.")

    if len(h1_tags) > 1:
        recommendations.append("Use one main H1 heading.")

    if not canonical:
        recommendations.append("Add a canonical URL.")

    if viewport_tag is None:
        recommendations.append("Add a mobile viewport meta tag.")

    if parsed_url.scheme != "https":
        recommendations.append("Enable HTTPS.")

    if images and len(images_with_alt) < len(images):
        recommendations.append("Add alt text to images.")

    if len(h2_tags) == 0:
        recommendations.append("Organize content using H2 headings.")

    if word_count < 300:
        recommendations.append("Consider adding more useful page content.")

    if "noindex" in robots.lower():
        recommendations.append("Check whether the noindex directive is intentional.")

    return {
        "url": url,
        "domain": parsed_url.netloc,
        "score": score,
        "title": title or "Not found",
        "title_length": len(title),
        "description": description or "Not found",
        "description_length": len(description),
        "h1_count": len(h1_tags),
        "h2_count": len(h2_tags),
        "canonical": canonical or "Not found",
        "viewport": viewport_tag is not None,
        "robots": robots,
        "images_count": len(images),
        "images_with_alt": len(images_with_alt),
        "word_count": word_count,
        "links_count": links_count,
        "checks": checks,
        "recommendations": recommendations
    }

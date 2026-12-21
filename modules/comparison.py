from modules.website_analyzer import analyze_website


def compare_websites(url1, url2):
    """Analyze and compare two websites using extracted indicators."""

    site1 = analyze_website(url1)
    site2 = analyze_website(url2)

    # Compare the common words from both websites
    words1 = {word for word, count in site1["common_words"]}
    words2 = {word for word, count in site2["common_words"]}

    common_words = sorted(words1 & words2)
    unique_site1 = sorted(words1 - words2)
    unique_site2 = sorted(words2 - words1)

    # Compare measurable indicators
    metrics = {
        "words_count": {
            "site1": site1["words_count"],
            "site2": site2["words_count"],
        },
        "links_count": {
            "site1": site1["links_count"],
            "site2": site2["links_count"],
        },
        "images_count": {
            "site1": site1["images_count"],
            "site2": site2["images_count"],
        },
        "h1_count": {
            "site1": len(site1["h1"]),
            "site2": len(site2["h1"]),
        },
        "h2_count": {
            "site1": len(site1["h2"]),
            "site2": len(site2["h2"]),
        },
    }

    # Count which website has higher values
    site1_advantages = sum(
        values["site1"] > values["site2"]
        for values in metrics.values()
    )

    site2_advantages = sum(
        values["site2"] > values["site1"]
        for values in metrics.values()
    )

    if site1_advantages > site2_advantages:
        winner = site1["url"]
    elif site2_advantages > site1_advantages:
        winner = site2["url"]
    else:
        winner = "Tie"

    return {
        "site1": site1,
        "site2": site2,
        "common_words": common_words,
        "unique_site1": unique_site1,
        "unique_site2": unique_site2,
        "metrics": metrics,
        "site1_advantages": site1_advantages,
        "site2_advantages": site2_advantages,
        "winner": winner,
    }

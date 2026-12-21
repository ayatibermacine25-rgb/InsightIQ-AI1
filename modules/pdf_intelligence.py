
from pypdf import PdfReader
from io import BytesIO


def analyze_pdf(file):
    """
    Extract text and information from an uploaded PDF.
    """
    pdf_bytes = BytesIO(file.read())
    reader = PdfReader(pdf_bytes)

    pages = []
    full_text = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        pages.append({
            "page": page_number,
            "text": text
        })

        full_text.append(text)

    document_text = "\n".join(full_text)

    return {
        "pages_count": len(reader.pages),
        "text": document_text,
        "characters": len(document_text),
        "words": len(document_text.split()),
        "pages": pages
    }


def search_pdf(pages, keyword):
    """
    Search for a keyword inside extracted PDF pages.
    Returns matching pages with their actual page numbers.
    """
    if not keyword or not keyword.strip():
        return []

    keyword = keyword.casefold()
    results = []

    for page in pages:
        page_text = page.get("text", "")

        if keyword in page_text.casefold():
            results.append({
                "page": page.get("page"),
                "text": page_text[:1000]
            })

    return results

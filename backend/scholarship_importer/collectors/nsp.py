
import re
import requests
from datetime import datetime
from urllib.parse import urljoin
from bs4 import BeautifulSoup, Comment


NSP_SCHOLARSHIP_URL = "https://scholarships.gov.in/All-Scholarships"


def fetch_nsp_page():
    """
    Fetch the public NSP scholarship listing.
    This function only reads the page.
    It does not save anything to the database.
    """

    headers = {
        "User-Agent": "ScholarSpotResearchBot/1.0 (Scholarship information preview)"
    }

    response = requests.get(
        NSP_SCHOLARSHIP_URL,
        headers=headers,
        timeout=20
    )

    response.raise_for_status()

    return BeautifulSoup(response.text, "html.parser")


def preview_nsp_page():
    soup = fetch_nsp_page()

    page_title = (
        soup.title.get_text(strip=True)
        if soup.title else "No title found"
    )

    scholarship_headings = soup.find_all("h6")

    print("NSP page fetched successfully!")
    print("Page title:", page_title)
    print("Scholarship headings found:", len(scholarship_headings))

    for heading in scholarship_headings[:10]:
        print("-", heading.get_text(" ", strip=True))


def get_nsp_document_links(card):
    """
    Extract valid and unique document links from one scholarship card.
    """

    content = card.select_one("div.col-md-10")

    if not content:
        return []

    links = content.select("div.mb-4 a[href]")

    document_urls = []

    for link in links:
        href = link.get("href", "").strip()

        if not href or href.lower() in ("null", "javascript:void(0)"):
            continue

        full_url = urljoin(NSP_SCHOLARSHIP_URL, href)

        if full_url not in document_urls:
            document_urls.append(full_url)

    return document_urls


def debug_nsp_structure():
    soup = fetch_nsp_page()

    headings = soup.find_all("h6")

    for heading in headings[1:4]:
        print("\nSCHOLARSHIP:")
        print(heading.get_text(" ", strip=True))

        print("\nHTML STRUCTURE:")
        print(heading.parent.parent.prettify()[:2500])

        print("=" * 70)


def extract_application_deadline(card):
    """
    Extract only the Student Application closing date.
    Ignore institute and verification deadlines.
    """

    content = card.select_one("div.col-md-10")

    if not content:
        content = card

    for span in content.find_all("span"):
        text = span.get_text(" ", strip=True)

        if "Student Application" in text and (
            "Open till" in text or "Closed on" in text
        ):
            match = re.search(r"(\d{2}-\d{2}-\d{4})", text)

            if match:
                return match.group(1)

    return None


def parse_nsp_deadline(deadline_text):
    """
    Convert DD-MM-YYYY into a Python date.
    Return None when missing or invalid.
    """

    if not deadline_text:
        return None

    try:
        return datetime.strptime(
            deadline_text,
            "%d-%m-%Y"
        ).date()

    except ValueError:
        return None


def extract_nsp_provider(card):
    """
    Extract provider name from the commented HTML heading.
    """

    comments = card.find_all(
        string=lambda text: isinstance(text, Comment)
    )

    for comment in comments:
        match = re.search(
            r"<h6>\s*by\s+(.+?)\s*</h6>",
            str(comment),
            re.IGNORECASE
        )

        if match:
            return match.group(1).strip()

    return None


def has_valid_nsp_documents(card):
    """
    Check whether valid document links exist.
    """

    return len(get_nsp_document_links(card)) > 0


def extract_nsp_documents(card):
    """
    Extract Specifications and FAQ links separately.
    Ignore null and invalid links.
    """

    content = card.select_one("div.col-md-10")

    if not content:
        return {
            "specifications_url": None,
            "faq_url": None
        }

    result = {
        "specifications_url": None,
        "faq_url": None
    }

    for link in content.select("div.mb-4 a[href]"):
        label = link.get_text(" ", strip=True).lower()
        href = link.get("href", "").strip()

        if not href or href.lower() in ("null", "javascript:void(0)"):
            continue

        full_url = urljoin(NSP_SCHOLARSHIP_URL, href)

        if "specifications" in label:
            result["specifications_url"] = full_url

        elif "faq" in label:
            result["faq_url"] = full_url

    return result


def extract_nsp_scholarship(card):
    """
    Extract scholarship information from one NSP card.
    Does not save anything to the database.
    """

    content = card.select_one("div.col-md-10")

    if not content:
        content = card

    heading = content.find("h6")

    if not heading:
        return None

    scholarship_name = heading.get_text(" ", strip=True)

    # Extract document details only once
    documents = extract_nsp_documents(card)
    document_links = get_nsp_document_links(card)

    return {
        "scholarship_name": scholarship_name,
        "provider_name": extract_nsp_provider(card),
        "deadline": parse_nsp_deadline(
            extract_application_deadline(card)
        ),
        "document_links": document_links,
        "specifications_url": documents["specifications_url"],
        "faq_url": documents["faq_url"],
        "has_documents": len(document_links) > 0,
        "source_name": "National Scholarship Portal",
        "source_url": NSP_SCHOLARSHIP_URL
    }

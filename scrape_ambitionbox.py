import csv
import json
import re
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://www.ambitionbox.com"
LISTING_URL = f"{BASE_URL}/list-of-companies"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

TOTAL_LISTING_PAGES = 5
TARGET_ROWS = 50
REQUEST_DELAY_SECONDS = 1.0
REQUEST_TIMEOUT_SECONDS = 30


def clean_text(value: Optional[str]) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def normalize_text(value: str) -> str:
    text = clean_text(value)
    if not text:
        return ""
    try:
        repaired = text.encode("latin1").decode("utf-8")
        if repaired:
            text = repaired
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    return clean_text(text)


def get_soup(session: requests.Session, url: str) -> BeautifulSoup:
    response = session.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    response.encoding = response.apparent_encoding or response.encoding
    return BeautifulSoup(response.text, "html.parser")


def extract_listing_companies(session: requests.Session, page: int) -> List[Tuple[str, str]]:
    page_url = f"{LISTING_URL}?page={page}"
    soup = get_soup(session, page_url)
    cards = soup.select("div.companyCardWrapper")

    companies: List[Tuple[str, str]] = []
    for card in cards:
        name_meta = card.select_one("meta[itemprop='name']")
        url_meta = card.select_one("meta[itemprop='url']")

        company_name = clean_text(name_meta.get("content") if name_meta else "")
        profile_url = clean_text(url_meta.get("content") if url_meta else "")
        if not profile_url:
            anchor = card.select_one("a[href]")
            if anchor and anchor.get("href"):
                profile_url = urljoin(BASE_URL, anchor["href"])

        if company_name and profile_url:
            companies.append((company_name, profile_url))

    return companies


def parse_rating_count(value: str) -> str:
    match = re.search(r"\(([\d.,]+\s*[kKmM]?)\)", value or "")
    return clean_text(match.group(1)) if match else ""


def get_next_data_json(soup: BeautifulSoup) -> Dict:
    node = soup.find("script", id="__NEXT_DATA__")
    if not node or not node.string:
        return {}
    try:
        return json.loads(node.string)
    except json.JSONDecodeError:
        return {}


def extract_key_ratings(page_props: Dict) -> Dict[str, str]:
    ratings: Dict[str, str] = {}
    reviews = page_props.get("reviews") or []
    if reviews and isinstance(reviews, list):
        dist = reviews[0].get("ratingDistribution") or []
        for item in dist:
            key = clean_text(item.get("name"))
            val = item.get("rating")
            if key:
                ratings[key] = str(val) if val is not None else ""
    return ratings


def extract_company_details(
    session: requests.Session, listing_name: str, profile_url: str
) -> Dict[str, str]:
    soup = get_soup(session, profile_url)
    next_data = get_next_data_json(soup)
    page_props = (
        next_data.get("props", {})
        .get("pageProps", {})
        if isinstance(next_data, dict)
        else {}
    )

    header = page_props.get("companyHeaderData") or {}
    meta_info = page_props.get("companyMetaInformation") or {}
    compare_data = page_props.get("compareCompaniesData") or []

    company_name = (
        clean_text(header.get("companyName"))
        or clean_text(meta_info.get("companyName"))
        or listing_name
    )
    overall_rating = (
        str(header.get("rating"))
        if header.get("rating") is not None
        else str(meta_info.get("rating") or "")
    )

    total_reviews = ""
    for stat in page_props.get("companyStatsData") or []:
        label = clean_text(stat.get("name")).lower()
        count = stat.get("count")
        if "review" in label and count is not None:
            total_reviews = str(count)
            break
    if not total_reviews:
        rating_block = clean_text(
            soup.select_one(".companyCardWrapper__ratingWrapper, .rating_text")
            .get_text(" ", strip=True)
            if soup.select_one(".companyCardWrapper__ratingWrapper, .rating_text")
            else ""
        )
        total_reviews = parse_rating_count(rating_block)

    industries: List[str] = []
    primary = meta_info.get("primaryIndustry") or []
    secondary = meta_info.get("secondaryIndustry") or []
    for item in primary + secondary:
        name = clean_text(item.get("name")) if isinstance(item, dict) else ""
        if name and name not in industries:
            industries.append(name)
    industries_str = " | ".join(industries)

    description = ""
    if isinstance(compare_data, list) and compare_data:
        description = clean_text(compare_data[0].get("aboutUs"))
    if not description:
        description = clean_text(page_props.get("companyMetaInformation", {}).get("description"))
    if not description:
        description = clean_text(page_props.get("metaData", {}).get("description"))
    if description:
        description = BeautifulSoup(description, "html.parser").get_text(" ", strip=True)
    description = normalize_text(description)

    key_ratings = extract_key_ratings(page_props)

    return {
        "company_name": company_name,
        "profile_url": profile_url,
        "overall_rating": clean_text(overall_rating),
        "total_reviews": clean_text(total_reviews),
        "industries": industries_str,
        "description": description,
        "key_ratings_json": json.dumps(key_ratings, ensure_ascii=False),
    }


def write_csv(rows: List[Dict[str, str]], output_path: str) -> None:
    fieldnames = [
        "company_name",
        "profile_url",
        "overall_rating",
        "total_reviews",
        "industries",
        "description",
        "key_ratings_json",
    ]
    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    session = requests.Session()
    collected_listing_companies: List[Tuple[str, str]] = []

    for page in range(1, TOTAL_LISTING_PAGES + 1):
        companies = extract_listing_companies(session, page=page)
        collected_listing_companies.extend(companies)
        print(f"[listing] page={page} found={len(companies)} total={len(collected_listing_companies)}")
        time.sleep(REQUEST_DELAY_SECONDS)

    unique_companies: List[Tuple[str, str]] = []
    seen_urls = set()
    for name, url in collected_listing_companies:
        if url in seen_urls:
            continue
        seen_urls.add(url)
        unique_companies.append((name, url))
        if len(unique_companies) >= TARGET_ROWS:
            break

    rows: List[Dict[str, str]] = []
    for idx, (name, url) in enumerate(unique_companies, start=1):
        try:
            detail = extract_company_details(session, name, url)
            rows.append(detail)
            print(f"[detail] {idx}/{len(unique_companies)} ok {detail['company_name']}")
        except Exception as exc:
            print(f"[detail] {idx}/{len(unique_companies)} failed {name} ({url}) -> {exc}")
            rows.append(
                {
                    "company_name": name,
                    "profile_url": url,
                    "overall_rating": "",
                    "total_reviews": "",
                    "industries": "",
                    "description": "",
                    "key_ratings_json": "{}",
                }
            )
        time.sleep(REQUEST_DELAY_SECONDS)

    output_file = "ambitionbox_companies.csv"
    write_csv(rows, output_file)
    print(f"Done. Wrote {len(rows)} rows to {output_file}")


if __name__ == "__main__":
    main()

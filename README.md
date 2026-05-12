# AmbitionBox Data Scraping Assignment

## 1) Objective

Build a Python scraper that collects structured company data from AmbitionBox by:

1. Reading company listings from the first 5 pages.
2. Visiting each company profile page.
3. Extracting required company details.
4. Saving clean, consistent output to CSV.

Target website: `https://www.ambitionbox.com/list-of-companies`

---

## 2) Assignment Requirements -> Implementation Mapping

### Requirement: Use Python
- Implemented in: `scrape_ambitionbox.py`

### Requirement: Use `requests` + `BeautifulSoup` (preferred)
- HTTP requests use `requests.Session` for efficient connection reuse.
- HTML parsing uses `BeautifulSoup`.

### Requirement: Extract from first 5 listing pages
- Constant: `TOTAL_LISTING_PAGES = 5`
- Listing URL pattern used:  
  `https://www.ambitionbox.com/list-of-companies?page=<page_number>`

### Requirement: Extract listing data
- Extracted fields:
  - `company_name`
  - `profile_url`
- Source strategy:
  - `meta[itemprop="name"]` for name
  - `meta[itemprop="url"]` for profile URL
  - Fallback to anchor URL if needed

### Requirement: Visit each company page and extract details
- For each company profile URL, script extracts:
  - `company_name`
  - `overall_rating`
  - `total_reviews`
  - `industries`
  - `description`
  - `key_ratings_json`

### Requirement: 50 companies in CSV
- The script de-duplicates listing results by profile URL.
- Keeps first 50 unique companies via `TARGET_ROWS = 50`.
- Writes exactly 50 rows to CSV.

### Requirement: Handle missing/inconsistent data gracefully
- Uses defensive extraction with fallbacks and empty-string defaults.
- If detail-page extraction fails for a company, the script still writes a row with available listing data instead of crashing.

### Requirement: Avoid hardcoding values
- Configurable constants are defined at top of script:
  - `TOTAL_LISTING_PAGES`
  - `TARGET_ROWS`
  - `REQUEST_DELAY_SECONDS`
  - `REQUEST_TIMEOUT_SECONDS`
- Selectors are chosen for stable page semantics (metadata/structured data) rather than brittle visual positions.

### Requirement: Add delay between requests
- Uses `time.sleep(REQUEST_DELAY_SECONDS)` between listing and detail requests.

---

## 3) Scraping Strategy and Design Decisions

### A) Listing-page extraction strategy
Listing cards are parsed from:
- `div.companyCardWrapper`

Decision:
- Prefer semantic metadata (`meta[itemprop=...]`) because it is more stable across UI class/style changes.

### B) Detail-page extraction strategy
Primary source:
- Embedded Next.js payload (`<script id="__NEXT_DATA__">`) parsed as JSON.

Decision:
- Structured embedded JSON is generally more reliable than scraping many visual DOM fragments.
- Reduces failures when CSS class names or layout wrappers change.

Fallback behavior:
- If a field is missing in one location, script checks alternative paths.
- If a full detail page parse fails, outputs a safe partial row.

### C) Key ratings format decision
Key ratings are stored in:
- `key_ratings_json` (JSON string in one CSV column)

Reason:
- Different companies may expose rating categories with slight variation.
- JSON preserves label-value mapping cleanly without forcing unstable fixed columns.

### D) Data quality decision
- Description field is normalized and HTML-cleaned where possible.
- Whitespace normalization is applied across text fields.

---

## 4) Output Specification

Output file:
- `ambitionbox_companies.csv`

Columns:
1. `company_name`
2. `profile_url`
3. `overall_rating`
4. `total_reviews`
5. `industries`
6. `description`
7. `key_ratings_json`

Rows:
- 50 companies

Encoding:
- UTF-8 CSV

---

## 5) Project Files

- `scrape_ambitionbox.py` -> main scraper script
- `ambitionbox_companies.csv` -> generated output
- `APPROACH.md` -> concise approach summary
- `README.md` -> detailed documentation (this file)

---

## 6) How to Run

From the assignment folder:

```powershell
cd C:\Users\singa\Downloads\data-sraping-assignment
```

Run scraper:

```powershell
& "C:\Users\singa\AppData\Local\Programs\Python\Launcher\py.exe" -3 scrape_ambitionbox.py
```

Expected console behavior:
- Logs listing-page progress.
- Logs each detail-page extraction status.
- Final line confirms total rows written.

---

## 7) Error Handling and Edge Cases

Handled cases include:
- Missing fields on company pages.
- Selector mismatch for individual elements.
- Duplicate companies in listing results.
- Individual detail-page failures without terminating the full run.
- Variable key-rating category labels.

Result:
- Script completes with a usable CSV even when some records are partially missing.

---

## 8) Constraints and Practical Notes

- Website structures can change over time.
- Some fields may vary across company types or page templates.
- Network latency can affect run time.
- Respectful scraping practices are followed via delayed requests and moderate request volume.

---

## 9) Submission Checklist

- [x] Python script provided (`scrape_ambitionbox.py`)
- [x] CSV output provided (`ambitionbox_companies.csv`)
- [x] Short explanation provided (`APPROACH.md`)
- [x] Detailed documentation provided (`README.md`)

---

## 10) Summary

This solution fulfills the assignment by implementing a robust Python scraper using `requests` and `BeautifulSoup`, navigating listing-to-detail pages, handling variability gracefully, and producing a clean, structured 50-row CSV suitable for evaluation and further analysis.

## Approach Summary

1. Scrape the first 5 listing pages from:
   `https://www.ambitionbox.com/list-of-companies?page=<n>`
2. From each listing card (`div.companyCardWrapper`), extract:
   - `meta[itemprop="name"]` -> company name
   - `meta[itemprop="url"]` -> company profile URL
3. De-duplicate by profile URL and keep the first 50 companies.
4. Visit each company profile page and extract details mainly from embedded `__NEXT_DATA__` JSON (stable structured data), with graceful fallbacks.
5. Save results to `ambitionbox_companies.csv` with consistent columns.

## Output Columns

- `company_name`
- `profile_url`
- `overall_rating`
- `total_reviews`
- `industries`
- `description`
- `key_ratings_json`

## Edge Case Handling

- Missing fields produce empty strings instead of crashes.
- Failed company detail requests still produce a row with available listing data.
- A 1-second delay is applied between requests.

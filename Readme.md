# Weiterbildung Scraper

A [Scrapy](https://scrapy.org/) spider that crawls the German continuing education portal [mein-now.de](https://mein-now.de) via its REST API. It traverses a 4-level topic hierarchy — Themenfeld → Schwerpunkt → Spezialisierung → Bildungsangebote — and collects training providers, course dates, and contact details into an Excel file.

---

## Features

- Navigates 4 levels of topic classification automatically
- Scrapes all paginated course listings per topic
- Extracts one record per unique course date (Termin UUID dedup)
- Collects provider name, address, phone, email, website, and contact person
- Uses double URL-encoding for the `sw` parameter as required by the API
- AutoThrottle + retry logic for stable, polite crawling
- Outputs data to Excel via a custom pipeline (`XlsxExportPipeline`)

---

## Data Hierarchy

```
Themenfeld  (topic area)
 └── Schwerpunkt  (focus area)
      └── Spezialisierung  (specialisation)
           └── Bildungsangebote  (course listings, paginated)
                └── Termine  (individual course dates → one row each)
```

---

## Requirements

- Python 3.8+
- Scrapy
- openpyxl

Install dependencies:

```bash
pip install scrapy openpyxl
```

---

## Project Structure

```
Weiterbildung/
├── Weiterbildung/
│   ├── __init__.py
│   ├── items.py
│   ├── middlewares.py
│   ├── pipelines.py        ← XlsxExportPipeline defined here
│   ├── settings.py
│   └── spiders/
│       └── Weiterbildung_.py   ← Main spider
├── scrapy.cfg
└── README.md
```

---

## Usage

Run from the project root:

```bash
scrapy crawl weiterbildung
```

---

## Output Fields

| Field | Description |
|-------|-------------|
| `Weiterbildungsziel` | Fixed goal label |
| `Themenfeld` | Top-level topic area |
| `Schwerpunkt` | Focus area |
| `Spezialisierung` | Specialisation (empty if none) |
| `Search Word (sw)` | Keyword used in API query |
| `Termin ID` | Unique course date UUID (used for dedup) |
| `Name` | Training provider name |
| `Address` | Course location address (falls back to provider HQ) |
| `Phone Number` | Contact phone (termin contact preferred, then provider) |
| `Email` | Provider + contact emails (deduplicated) |
| `Website URL` | Provider homepage |
| `Contact Person` | Named contact from course listing |
| `Approval Date` | Left blank (for manual fill) |

---

## Spider Settings

| Setting | Value |
|---------|-------|
| Download delay | 0.3s |
| Concurrent requests | 8 |
| AutoThrottle | Enabled (target concurrency: 6) |
| Max delay | 10s |
| Retry attempts | 5 |
| Retry on HTTP codes | 429, 500, 502, 503, 504 |

---

## Notes

- The API (`rest.mein-now.de`) requires the `sw` parameter to be **double URL-encoded** — the spider handles this automatically.
- Deduplication is done at the **Termin UUID** level, not provider level, so the same provider can appear multiple times with different course dates.
- `ROBOTSTXT_OBEY` is set to `False` as the API endpoint does not serve a robots.txt.
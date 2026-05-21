# Python Scraper Checker

A small Streamlit-based website checker that inspects UTM/INT links, page headings, images, and links.

## Files

- `app.py` - Streamlit dashboard entry point.
- `utm_checker.py` - Finds links with UTM / INT parameter issues.
- `heading_checker.py` - Extracts and analyzes heading structure using Playwright.
- `image_checker.py` - Scans image assets for file name and size issues.
- `link_checker.py` - Checks page links and returns HTTP status results.
- `requirements.txt` - Python dependencies.

## Requirements

- Python 3.11+ (recommended)
- `pip install -r requirements.txt`
- `playwright install`

## Usage

Run the Streamlit UI:

```bash
streamlit run app.py
```

Then enter a page URL and select the checks to run.

## Notes

- `heading_checker.py` exposes `check_headings(url)` for imported use.
- `link_checker.py` returns structured results from `check_links_in_page(page_url)`.
- `.gitignore` is included for Python, editor, and temporary files.

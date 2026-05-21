import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs, urljoin
import sys

TARGET_DOMAINS = [
    "www.rakwireless.com",
    "store.rakwireless.com",
    "docs.rakwireless.com",
    "learn.rakwireless.com",
    "news.rakwireless.com"
]

UTM_PARAMS = ['utm_source', 'utm_medium', 'utm_campaign']
INT_PARAMS = ['intsource','intmedium','intcampaign','intcontent','intterm']

SUSPICIOUS_ENCODINGS = {
    '%3D': 'equals sign (=)',
    '%3F': 'question mark (?)',
    '%26': 'ampersand (&)',
    '%25': 'percent sign (%)',
    '%20': 'space'
}

def is_same_page_link(page_url, link_url):
    page = urlparse(page_url)
    link = urlparse(link_url)

    return (
        page.scheme == link.scheme and
        page.netloc == link.netloc and
        page.path.rstrip('/') == link.path.rstrip('/')
    )

def check_utm_issues(link, source_page_url=None):
    parsed = urlparse(link)
    raw_query = parsed.query
    query = parse_qs(raw_query)

    messages = []

    link_subdomain = parsed.netloc
    source_subdomain = urlparse(source_page_url).netloc if source_page_url else None

    has_any_utm = any(param in query for param in UTM_PARAMS)
    has_any_int = any(param in query for param in INT_PARAMS)

    # Same subdomain logic
    if source_subdomain == link_subdomain:

        # NEW: if already using UTM, ignore the link
        if has_any_utm:
            return []

        if not has_any_int:
            messages.append("⚠️ Missing ALL INT parameters")
            return messages

        return check_int_issues(link)

    # ---- ORIGINAL UTM LOGIC BELOW (UNCHANGED) ----

    has_any_utm = any(param in query for param in UTM_PARAMS)
    has_any_int = any(param in query for param in INT_PARAMS)
    if has_any_int:
        return check_int_issues(link)

    if not has_any_utm:
        messages.append("⚠️ Missing ALL UTM parameters")
        return messages

    for utm in UTM_PARAMS:
        if utm not in query:
            messages.append(f"⚠️ Missing `{utm}`")

    for encoding, desc in SUSPICIOUS_ENCODINGS.items():
        for fragment in raw_query.split('&'):
            if any(utm in fragment for utm in UTM_PARAMS) and encoding in fragment:
                messages.append(f"⚠️ Detected `{encoding}` ({desc}) in UTM string: `{fragment}`")

    for fragment in raw_query.split('&'):
        key_value = fragment.split("=", 1)
        if len(key_value) == 2:
            key = key_value[0]
            if '%20' in key and any(utm in key for utm in UTM_PARAMS):
                messages.append(f"⚠️ Space encoding (`%20`) found in UTM key: `{key}`")

    for utm in UTM_PARAMS:
        if utm in query:
            for value in query[utm]:
                if value != value.lower():
                    messages.append(f"⚠️ `{utm}` value is not lowercase: `{value}`")

    return messages

def check_int_issues(link):
    parsed = urlparse(link)
    raw_query = parsed.query
    query = parse_qs(raw_query)

    messages = []

    has_any_int = any(param in query for param in INT_PARAMS)

    if not has_any_int:
        messages.append("⚠️ Missing ALL INT parameters")
        return messages

    for utm in INT_PARAMS:
        if utm not in query:
            messages.append(f"⚠️ Missing `{utm}`")

    for encoding, desc in SUSPICIOUS_ENCODINGS.items():
        for fragment in raw_query.split('&'):
            if any(utm in fragment for utm in INT_PARAMS) and encoding in fragment:
                messages.append(f"⚠️ Detected `{encoding}` ({desc}) in INT string: `{fragment}`")

    for fragment in raw_query.split('&'):
        key_value = fragment.split("=", 1)
        if len(key_value) == 2:
            key = key_value[0]
            if '%20' in key and any(utm in key for utm in INT_PARAMS):
                messages.append(f"⚠️ Space encoding (`%20`) found in INT key: `{key}`")

    for utm in INT_PARAMS:
        if utm in query:
            for value in query[utm]:
                if value != value.lower():
                    messages.append(f"⚠️ `{utm}` value is not lowercase: `{value}`")

    return messages

async def get_links_with_utm_issues(page_url):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        try:
            await page.goto(page_url, timeout=30000)
            await page.wait_for_timeout(6000)
            content = await page.content()
        except Exception as e:
            print(f"❌ Failed to load {page_url}: {e}")
            await browser.close()
            return []

        await browser.close()

    soup = BeautifulSoup(content, 'html.parser')
    main = soup.find("main")
    a_tags = main.find_all('a', href=True) if main else soup.find_all('a', href=True)

    results = []
    for a in a_tags:
        if a.find('img') and not a.get_text(strip=True):
            continue

        raw_href = a['href']
        absolute_url = urljoin(page_url, raw_href)
        parsed = urlparse(absolute_url)

        if parsed.netloc not in TARGET_DOMAINS:
            continue

        # Exempt same-page links
        if is_same_page_link(page_url, absolute_url):
            continue

        issues = check_utm_issues(absolute_url, page_url)

        if issues:
            results.append({
                'text': a.get_text(strip=True) or '[no text]',
                'href': absolute_url,
                'utm_status': " | ".join(issues)
            })

    return results

def print_report(results, page_url):
    print(f"\n🔍 Scanned page: {page_url}")
    if not results:
        print("✅ All Rakwireless links in <main> have properly formatted UTM parameters.")
        return

    for r in results:
        print(f"\nLink Text: {r['text']}")
        print(f"URL: {r['href']}")
        print(f"Status: {r['utm_status']}")
        print("-" * 60)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        url_to_check = sys.argv[1].strip()
    else:
        url_to_check = input("Enter the URL of the page to check: ").strip()

    report = asyncio.run(get_links_with_utm_issues(url_to_check))
    print_report(report, url_to_check)
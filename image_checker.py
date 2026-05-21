import re
import asyncio
from urllib.parse import urlparse, urljoin
from playwright.async_api import async_playwright
import aiohttp
import sys

# Configuration
valid_filename_regex = r'^[a-z0-9\-]+(\.jpg|\.jpeg|\.png|\.webp|\.gif)$'
max_filesize_kb = 300  # Threshold

def is_valid_filename(filename):
    return re.match(valid_filename_regex, filename, re.IGNORECASE) is not None

async def get_image_size_kb(session, url):
    try:
        async with session.head(url, timeout=10) as response:
            size = response.headers.get('Content-Length')
            if size:
                return round(int(size) / 1024, 2)
    except Exception:
        return None
    return None

async def scan_images(url):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)

        images = await page.query_selector_all("img")

        results = []
        async with aiohttp.ClientSession() as session:
            for img in images:
                # Skip role="presentation"
                role = await img.get_attribute('role')
                if role == "presentation":
                    continue

                # Skip images inside .demo-gallery
                inside_demo_gallery = await img.evaluate(
                    "(el) => el.closest('.demo-gallery') !== null"
                )
                if inside_demo_gallery:
                    continue

                src = await img.get_attribute('src')
                alt = await img.get_attribute('alt') or ''
                if not src:
                    continue

                # Convert relative URLs to absolute
                src_full = urljoin(url, src)
                parsed = urlparse(src_full)
                filename = parsed.path.split('/')[-1]
                file_size_kb = await get_image_size_kb(session, src_full)

                results.append({
                    'filename': filename,
                    'alt': alt.strip(),
                    'valid_name': is_valid_filename(filename),
                    'file_size_kb': file_size_kb,
                    'too_large': file_size_kb and file_size_kb > max_filesize_kb,
                    'src': src_full
                })

        await browser.close()
        return results

# Run and display
async def main():
    if len(sys.argv) > 1:
        target_url = sys.argv[1].strip()
    else:
        target_url = input("Enter the URL of the page to check: ").strip()
    images = await scan_images(target_url)

    print(f"{'Filename':<60} | Issues")
    print('-' * 100)

    for img in images:
        # Skip SVG files
        if img['filename'].lower().endswith(".svg"):
            continue

        issues = []
        if not img['valid_name']:
            issues.append("❌ Invalid Filename")
        if img['too_large']:
            issues.append(f"⚠️ Too Large ({img['file_size_kb']} KB)")

        if issues:  # only print if there are issues
            print(f"{img['filename']:<60}")
            print(f"    Full URL: {img['src']}")
            print(f"    Alt: {img['alt'] or 'N/A'}")
            for issue in issues:
                print(f"    {issue}")
            print()

if __name__ == "__main__":
    asyncio.run(main())

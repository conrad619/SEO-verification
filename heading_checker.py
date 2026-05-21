import asyncio
from playwright.async_api import async_playwright
import sys


def clean_text(text: str) -> str:
    return " ".join(text.split())


def analyze_headings(headings):
    issues = []
    h1_count = sum(1 for h in headings if h["tag"] == "h1")

    if h1_count == 0:
        issues.append("Missing H1")
    elif h1_count > 1:
        issues.append(f"Multiple H1s found ({h1_count})")

    prev_level = None
    for i, heading in enumerate(headings, start=1):
        current_level = heading["level"]

        if prev_level is not None and current_level > prev_level + 1:
            issues.append(
                f"Skipped heading level before item {i}: H{prev_level} -> H{current_level}"
            )

        prev_level = current_level

    return issues


def print_report(url, headings, issues):
    print(f"\nHeading Report for: {url}")
    print("-" * 100)

    if not headings:
        print("No headings found.")
        return

    print("Headings found:\n")
    for i, heading in enumerate(headings, start=1):
        indent = "  " * (heading["level"] - 1)
        hidden = " [hidden]" if not heading["visible"] else ""
        print(f"{i:02d}. {indent}{heading['tag'].upper()}{hidden}: {heading['text']}")

    print("\n" + "-" * 100)
    print("Summary:")
    for level in range(1, 7):
        count = sum(1 for h in headings if h["level"] == level)
        print(f"H{level} count: {count}")
    print(f"Total headings: {len(headings)}")

    print("\nIssues:")
    if issues:
        for issue in issues:
            print(f"- {issue}")
    else:
        print("- No structural issues detected.")


async def extract_headings_from_dom(page):
    return await page.evaluate("""
        () => {
            function isVisible(el) {
                const style = window.getComputedStyle(el);
                const rect = el.getBoundingClientRect();
                return (
                    style.display !== 'none' &&
                    style.visibility !== 'hidden' &&
                    style.opacity !== '0' &&
                    rect.width > 0 &&
                    rect.height > 0
                );
            }

            return Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(el => ({
                tag: el.tagName.toLowerCase(),
                level: parseInt(el.tagName.substring(1), 10),
                text: (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim(),
                visible: isVisible(el)
            }));
        }
    """)


async def check_headings(url):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_load_state("networkidle", timeout=15000)

            headings = await extract_headings_from_dom(page)
            headings = [h for h in headings if clean_text(h["text"])]
            issues = analyze_headings(headings)

            return {
                "headings": headings,
                "issues": issues
            }

        finally:
            await browser.close()


async def get_headings_report(url):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_load_state("networkidle", timeout=15000)

            headings = await extract_headings_from_dom(page)
            headings = [h for h in headings if clean_text(h["text"])]
            issues = analyze_headings(headings)
            return {
                "url": url,
                "headings": headings,
                "issues": issues
            }

        finally:
            await browser.close()


async def main():
    if len(sys.argv) > 1:
        target_url = sys.argv[1].strip()
    else:
        target_url = input("Enter the URL of the page to check: ").strip()

    try:
        report = await get_headings_report(target_url)
        print_report(report["url"], report["headings"], report["issues"])
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
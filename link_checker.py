import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import sys

def check_links_in_page(page_url, follow_redirects=False):
    results = {
        "ok": [],
        "redirect": [],
        "not_found": [],
        "other": [],
        "error": []
    }

    try:
        page = requests.get(page_url, timeout=10)
        soup = BeautifulSoup(page.text, 'html.parser')

        links = None

        main_content = soup.find(class_="main-content")
        if main_content:
            links = main_content.find_all('a', href=True)
            print(f"\n🔗 Found {len(links)} links in .main-content\n")
        else:
            print("⚠️ No element with class 'main-content' found.")
            links = soup.find_all('a', href=True)
            print(f"\n🔗 Found {len(links)} links on the page.\n")

        for link in links:
            href = link['href']
            full_url = urljoin(page_url, href)

            try:
                response = requests.get(full_url, allow_redirects=follow_redirects, timeout=5)
                status_code = response.status_code

                if 300 <= status_code < 400:
                    print(f"[Redirect] {full_url} ({status_code})")
                    results["redirect"].append((full_url, status_code, response.headers.get('Location')))
                elif status_code == 404:
                    print(f"[404 Not Found] {full_url}")
                    results["not_found"].append(full_url)
                elif status_code == 200:
                    print(f"[OK] {full_url}")
                    results["ok"].append(full_url)
                else:
                    print(f"[Other] {full_url} ({status_code})")
                    results["other"].append((full_url, status_code))

            except requests.exceptions.RequestException as e:
                print(f"[Error] {full_url} - {e}")
                results["error"].append((full_url, str(e)))

    except Exception as e:
        print(f"[Failed to load page] {page_url} - {e}")

    return results


def print_report(results, page_url):
    print("\n📊 Summary of Statuses:")

    print(f"\n✅ OK (200): {len(results['ok'])}")
    for url in results["ok"]:
        print(f"  - {url}")

    print(f"\n🔀 Redirects (3xx): {len(results['redirect'])}")
    for url, status, location in results["redirect"]:
        print(f"  - {url} → {location} ({status})")

    print(f"\n❌ Not Found (404): {len(results['not_found'])}")
    for url in results["not_found"]:
        print(f"  - {url}")

    print(f"\n⚠️ Other: {len(results['other'])}")
    for url, status in results["other"]:
        print(f"  - {url} ({status})")

    print(f"\n🚫 Errors: {len(results['error'])}")
    for url, err in results["error"]:
        print(f"  - {url} - {err}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        url = sys.argv[1].strip()
    else:
        url = input("Enter the URL of the page to check: ").strip()

    results = check_links_in_page(url)
    print_report(results, url)

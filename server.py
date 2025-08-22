from http.server import BaseHTTPRequestHandler, HTTPServer
import urllib.request
import re
import html
import json
from urllib.parse import urljoin

BASE_URL = "https://time.com"

def fetch_html(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.read().decode("utf-8", errors="replace")

def strip_tags(text: str) -> str:
    no_tags = re.sub(r"<[^>]*>", "", text)
    return html.unescape(no_tags).strip()

def parse_latest_stories(html_text: str, max_items: int = 6):
    stories = []
    seen_links = set()

    anchor_pattern = re.compile(
        r'<a[^>]+href=["\'](?P<href>[^"\']+)["\'][^>]*>(?P<text>.*?)</a>',
        re.IGNORECASE | re.DOTALL,
    )
    article_id_pattern = re.compile(r"/\d{7,}/")

    for m in anchor_pattern.finditer(html_text):
        href = m.group("href")
        text = m.group("text")

        if href.startswith("//"):
            href = "https:" + href
        elif href.startswith("/"):
            href = urljoin(BASE_URL, href)

        if not href.startswith("https://time.com"):
            continue
        if not article_id_pattern.search(href):
            continue

        title = strip_tags(text)
        if not title:
            continue

        title = re.sub(r"\s+", " ", title).strip()

        if href not in seen_links:
            stories.append({"title": title, "link": href})
            seen_links.add(href)

        if len(stories) >= max_items:
            break

    return stories

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/getTimeStories":
            try:
                page_html = fetch_html(BASE_URL)
                items = parse_latest_stories(page_html)
                response = json.dumps(items, indent=2)

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(response.encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"Use /getTimeStories to fetch latest 6 stories.")

if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), Handler)
    print("Server running on http://127.0.0.1:8000")
    server.serve_forever()
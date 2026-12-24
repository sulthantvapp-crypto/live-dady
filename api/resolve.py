
import asyncio
import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

import httpx
from resolver import UA, extract_playable, resolve_chain


async def _run(target_url: str):
    async with httpx.AsyncClient(follow_redirects=True, timeout=15) as client:
        async def fetch_html(url: str, referer: str) -> str:
            r = await client.get(url, headers={"User-Agent": UA, "Referer": referer})
            return r.text if r.status_code == 200 else ""

        html = await fetch_html(target_url, target_url)
        final_html, final_url = await resolve_chain(html, target_url, fetch_html)
        return {"final_url": final_url, "result": extract_playable(final_html, final_url)}


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = (parse_qs(urlparse(self.path).query).get("url") or [""])[0].strip()
        if not url.startswith(("http://", "https://")):
            self.send_response(400)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(b'{"error":"invalid url"}')
            return

        data = asyncio.run(_run(url))
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

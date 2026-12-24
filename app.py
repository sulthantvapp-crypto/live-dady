import asyncio
import httpx
from flask import Flask, jsonify, request
from resolver import UA, extract_playable, resolve_chain

app = Flask(__name__)


@app.get("/")
def home():
    return jsonify({"status": "ok", "endpoints": ["/resolve", "/api/resolve"]})


async def _run(target_url: str):
    async with httpx.AsyncClient(follow_redirects=True, timeout=15) as client:
        async def fetch_html(url: str, referer: str) -> str:
            r = await client.get(url, headers={"User-Agent": UA, "Referer": referer})
            return r.text if r.status_code == 200 else ""

        html = await fetch_html(target_url, target_url)
        final_html, final_url = await resolve_chain(html, target_url, fetch_html)
        return {"final_url": final_url, "result": extract_playable(final_html, final_url)}


@app.get("/api/resolve")
@app.get("/resolve")
def resolve_endpoint():
    target_url = (request.args.get("url") or "").strip()
    if not target_url.startswith(("http://", "https://")):
        return jsonify({"error": "invalid url"}), 400
    data = asyncio.run(_run(target_url))
    resp = jsonify(data)
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


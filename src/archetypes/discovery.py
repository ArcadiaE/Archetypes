"""Query independent Hub task feeds and preserve each pagination cursor."""
import re
import socket
import ssl
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode

from model_metadata import API
from localize import CHINESE, tr

TASKS = {
    "text": ("text-generation", "image-text-to-text", "gguf"),
    "image": ("text-to-image", "image-to-image"),
    "video": ("text-to-video", "image-to-video"),
}
LABELS = {"text": "Text", "image": "Image", "video": "Video"}
PUBLISHERS = ("Qwen", "Wan-AI", "stabilityai", "black-forest-labs", "google",
              "mistralai", "deepseek-ai", "ggml-org", "bartowski", "unsloth")


def page_urls(query, kind="all", publisher=""):
    for alias, name in (("Tongyi Qianwen","Qwen"), ("Tongyi Wanxiang","Wan"), ("Qwen","Qwen"), ("Wan","Wan")):
        query = query.replace(CHINESE[alias], name)
    kinds = TASKS if kind == "all" else (kind,)
    requests = []
    for category in kinds:
        for task in TASKS[category]:
            params = {"sort": "downloads", "direction": "-1", "limit": 3,
                      "filter" if task == "gguf" else "pipeline_tag": task}
            if query:
                params["search"] = query
            if publisher:
                params["author"] = publisher
            requests.append((category, API + "?" + urlencode(params)))
    return requests


def catalog_problem(url, exc):
    reason = exc.reason if isinstance(exc, URLError) else exc
    if isinstance(exc, HTTPError):
        message = {
            401: "HTTP 401. Check access to this resource.",
            403: "HTTP 403. Check repository access or network policy.",
            429: "HTTP 429. Try again later.",
        }.get(exc.code, "HTTP {0}. See the response details.")
        summary = tr(message, exc.code)
    elif isinstance(reason, ssl.SSLCertVerificationError):
        summary = tr("Certificate verification failed. Check the clock and trusted certificates.")
    elif isinstance(reason, ssl.SSLError):
        summary = tr("TLS handshake failed. Check the HTTPS connection or proxy.")
    elif isinstance(reason, TimeoutError):
        summary = tr("Request timed out. Check the network or proxy.")
    elif isinstance(reason, socket.gaierror):
        summary = tr("DNS lookup failed. Check DNS or proxy settings.")
    elif isinstance(exc, (OSError, URLError)):
        summary = tr("Connection failed. Check the network, proxy or firewall.")
    else:
        summary = tr("Unexpected catalog response. See details.")
    return summary, f"{url}\n{type(exc).__name__}: {exc}"


def read_pages(cursors, remote, variants):
    import json
    from urllib.parse import quote

    def feed(cursor):
        kind, url = cursor
        try:
            with remote(url) as response:
                rows = json.load(response)
                link = response.headers.get("Link", "")
            if not isinstance(rows, list) or any(not isinstance(r, dict) or
                    not isinstance(r.get("id"), str) for r in rows):
                raise ValueError("Expected a list of repositories with string IDs")
            match = re.search(r'<([^>]+)>;\s*rel="?next\b', link)
            following = (kind, match[1]) if match and match[1].startswith(API + "?") else None
            return [(kind, row) for row in rows], following, ""
        except (OSError, ValueError, HTTPException) as exc:
            return [], cursor, catalog_problem(url, exc)

    def details(entry):
        kind, row = entry
        url = API + "/" + quote(row["id"]) + "?blobs=true"
        try:
            with remote(url) as response:
                metadata = {**row, **json.load(response)}
            return [v for v in variants(metadata) if v.kind == kind], ""
        except (OSError, ValueError, KeyError, TypeError, HTTPException) as exc:
            return [], catalog_problem(url, exc)

    models, errors, following, entries = [], [], [], {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for rows, cursor, error in pool.map(feed, cursors):
            if cursor:
                following.append(cursor)
            if error:
                errors.append(error)
            for kind, row in rows:
                entries[(kind, row["id"])] = (kind, row)
        for group, error in pool.map(details, entries.values()):
            models.extend(group)
            if error:
                errors.append(error)
    return models, errors, following, bool(entries)

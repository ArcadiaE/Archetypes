"""Query independent Hub task feeds and preserve each pagination cursor."""
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode

from model_metadata import API
from localize import CHINESE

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


def read_pages(cursors, remote, variants):
    import json
    from urllib.parse import quote

    def feed(cursor):
        kind, url = cursor
        try:
            with remote(url) as response:
                rows = json.load(response)
                link = response.headers.get("Link", "")
            match = re.search(r'<([^>]+)>;\s*rel="?next\b', link)
            following = (kind, match[1]) if match and match[1].startswith(API + "?") else None
            return [(kind, row) for row in rows], following, ""
        except (OSError, ValueError) as exc:
            return [], cursor, str(exc)

    def details(entry):
        kind, row = entry
        try:
            with remote(API + "/" + quote(row["id"]) + "?blobs=true") as response:
                metadata = {**row, **json.load(response)}
            return [v for v in variants(metadata) if v.kind == kind], ""
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return [], f"{row['id']} · {exc}"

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
    if not entries and errors:
        raise OSError(errors[0])
    return models, errors, following

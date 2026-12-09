from localize import tr
import re
from urllib.parse import urlencode, quote


API = "https://huggingface.co/api/models"
WEIGHTS = (".gguf", ".safetensors", ".bin", ".onnx", ".pt", ".pth", ".ckpt")
GIB = 2**30
SHARD = re.compile(r"(.+)-(\d{5})-of-(\d{5})\.gguf$", re.I)


def chat_candidate(row):
    info = row.get("gguf") or {}
    task = row.get("pipeline_tag")
    if task:
        return task in ("text-generation", "image-text-to-text", "conversational")
    return str(info.get("architecture", "")).startswith(
        ("qwen", "llama", "gemma", "mistral", "deepseek", "phi", "glm"))


def estimated_size(row):
    count = (row.get("gguf") or {}).get("total")
    if not isinstance(count, (int, float)) or count <= 0 or not chat_candidate(row):
        return None
    name = row["id"].split("/")[-1]
    if re.search(r"mmproj|adapter|lora|projector|mtp|draft|embed|rerank", name, re.I):
        return None
    stated = re.search(r"(?:^|[-_])(\d+(?:\.\d+)?)B\b", name, re.I)
    if stated and not .75 * count <= float(stated[1]) * 1e9 <= 1.25 * count:
        return None
    return count * .65


def capacity(size, resources):
    """Conservative storage and single-device memory estimate, in GiB."""
    ram, vram, disk = resources
    if not size or size <= 0 or disk is None or ram is None:
        return 2, tr('Needs review')
    weight = size / GIB
    if disk < 2 * weight + 1:
        return 4, tr('Low disk space')
    needed = weight * 1.15 + 2
    if ram >= 3 and vram is not None and vram >= needed:
        return 0, tr('GPU recommended')
    if ram >= needed:
        return 1, tr('Try on CPU')
    return 3, tr('Low memory')


def gguf_sizes(rows):
    """Map each part to the size of its complete variant, preserving file rows."""
    sizes, groups = {}, {}
    for row in rows:
        name = row["rfilename"]
        if not name.lower().endswith(".gguf") or re.search(
                r"mmproj|adapter|lora|projector|mtp|draft|embed|rerank", name, re.I):
            continue
        match = SHARD.fullmatch(name)
        if match:
            prefix, index, count = match.groups()
            groups.setdefault((prefix, int(count)), []).append((int(index), row))
        else:
            sizes[name] = row.get("size")
    for (_, count), parts in groups.items():
        numbers = {index for index, _ in parts}
        total = None
        if len(numbers) != count or min(numbers) != 1 or max(numbers) != count:
            total = -1
        elif all(row.get("size") for _, row in parts):
            total = sum(row["size"] for _, row in parts)
        for _, row in parts:
            sizes[row["rfilename"]] = total
    return sizes


def search_url(query, gguf, limit=30):
    params = {"search": query, "sort": "downloads", "limit": limit}
    if gguf:
        params["filter"] = "gguf"
    params["expand"] = ["gguf", "downloads", "pipeline_tag", "gated"]
    return API + "?" + urlencode(params, doseq=True)


def file_size(size):
    if size is None:
        return tr('Unknown')
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:.2f} {unit}"
        size /= 1024

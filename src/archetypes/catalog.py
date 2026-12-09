"""Local resource checks and revision-pinned Hugging Face GGUF downloads."""
import discovery
from localize import tr, shard_key
import csv
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import winreg
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import psutil
from model_metadata import API, GIB, SHARD, capacity, chat_candidate, file_size, gguf_sizes, search_url


def remote(url, timeout=15):
    try:
        return urlopen(url, timeout=timeout)
    except HTTPError:
        raise
    except (URLError, TimeoutError):
        return urlopen(url, timeout=timeout)


def hardware(folder):
    cpu = platform.processor()
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    except OSError:
        pass
    mem = psutil.virtual_memory()
    cards = []
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.free,memory.total",
             "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=4,
            check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        for name, driver, free, total in csv.reader(result.stdout.splitlines(), skipinitialspace=True):
            if free.isdigit() and total.isdigit():
                cards.append((name, driver, int(free)/1024, int(total)/1024))
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=folder):
            pass
        disk = shutil.disk_usage(folder).free / GIB
    except OSError:
        disk = None
    return cpu, mem, cards, disk


@dataclass
class Variant:
    repo: str
    revision: str
    name: str
    parts: list
    size: int | None
    issue: str
    kind: str = "text"
    files_only: bool = False

    @property
    def key(self):
        return self.repo, self.revision, self.name

    @property
    def quant(self):
        match = re.search(r"(?:^|[-._/])((?:I?Q\d|BF16|F16|F32)[A-Z0-9_]*)", self.name, re.I)
        return match[1].upper() if match else self.name.rsplit("/", 1)[-1]

    def assess(self, resources):
        if self.issue:
            return 2, tr('Needs review'), tr(self.issue)
        if self.files_only:
            return 2, tr("Files only"), tr("Download verified model files for use with a compatible runtime.")
        rank, label = capacity(self.size, resources)
        if rank == 2:
            return rank, label, tr('Check folder permissions or run the hardware check again.')
        ram, gpu, disk = resources
        need = self.size / GIB * 1.15 + 2
        space = 2 * self.size / GIB + 1
        if rank == 4:
            reason = tr('Allow {0:.1f} GiB of disk space. Currently free: {1:.1f} GiB.', space, disk)
        else:
            free = tr('Unknown') if gpu is None else f"{gpu:.1f} GiB"
            reason = tr('Estimated use: {0:.1f} GiB · Free VRAM: {1} · Free RAM: {2:.1f} GiB', need, free, ram)
        return rank, label, reason


ST_SHARD = re.compile(r".+-\d+-of-\d+\.safetensors$", re.I)
ST_ALTERNATIVE = re.compile(
    r"^(.+?)[._-](fp16|bf16|fp32|fp8|float16|float32|bfloat16|step[-_]?\d+|epoch[-_]?\d+)"
    r"\.safetensors$", re.I)
ST_COMPONENT = re.compile(
    r"(?:^|[._-])(vae|encoder|decoder|lora|adapter|projector|controlnet|unet|transformer)(?:[._-]|$)",
    re.I)


def independent_checkpoints(assets):
    weights = [f for f in assets if f["rfilename"].lower().endswith(".safetensors")]
    if len(weights) < 2:
        return None
    names = [f["rfilename"] for f in weights]
    if any("/" in name for name in names):
        return None
    if any(f["rfilename"].lower().endswith((".safetensors.index.json", "model_index.json"))
           for f in assets):
        return None
    if any(ST_SHARD.fullmatch(name) or ST_COMPONENT.search(name) for name in names):
        return None
    matches = [ST_ALTERNATIVE.fullmatch(name) for name in names]
    if not all(matches) or len({m[1].casefold() for m in matches}) != 1:
        return None
    shared = [f for f in assets if not f["rfilename"].lower().endswith(".safetensors")]
    return [(f["rfilename"], [*shared, f])
            for f in sorted(weights, key=lambda part: part["rfilename"])]


def variants(data):
    repo, revision = data["id"], data.get("sha", "")
    files = data.get("siblings", [])
    task = data.get("pipeline_tag")
    kind = next((key for key, tasks in discovery.TASKS.items() if task in tasks), "text")
    if kind == "text" and not chat_candidate(data):
        return
    weights = [f for f in files if f["rfilename"].lower().endswith(".safetensors")]
    if weights:
        assets = [f for f in files if f["rfilename"].lower().endswith(ASSET_SUFFIXES)
                  and not any(part.startswith(".") for part in f["rfilename"].split("/"))
                  and not f["rfilename"].lower().endswith(".gguf")]
        groups = independent_checkpoints(assets) or [("Safetensors", assets)]
        for name, parts in groups:
            issue = manifest_issue(parts, revision, data.get("gated"))
            size = sum(f.get("size") or 0 for f in parts)
            yield Variant(repo, revision, name, parts, size, issue, kind, True)
    sizes = gguf_sizes(files)
    groups = {}
    for file in files:
        name = file["rfilename"]
        if name in sizes:
            m = SHARD.fullmatch(name)
            key = shard_key(m[1], m[3]) if m else name
            groups.setdefault(key, []).append(file)
    for name, parts in groups.items():
        size = sizes[parts[0]["rfilename"]]
        issue = ""
        if size == -1:
            issue = 'Incomplete file set'
        elif not size or not revision:
            issue = 'Unknown size or version'
        elif data.get("gated"):
            issue = 'Publisher approval required'
        elif kind == "text" and not chat_candidate(data):
            issue = 'Chat model type unconfirmed'
        elif not all((p.get("lfs") or {}).get("sha256") for p in parts):
            issue = 'Missing SHA-256 checksum'
        yield Variant(repo, revision, name, parts, size, issue, kind, kind != "text")


ASSET_SUFFIXES = (".safetensors", ".gguf", ".json", ".txt", ".model", ".tiktoken",
                  ".vocab", ".merges", ".jinja", ".yaml", ".yml", ".md")


def manifest_issue(parts, revision, gated):
    if gated:
        return "Publisher approval required"
    if not revision or any(not isinstance(p.get("size"), int) or p["size"] < 0 for p in parts):
        return "Unknown size or version"
    if any(not valid_digest(p) for p in parts):
        return "Missing file checksum"
    return ""


def valid_digest(part):
    if part.get("lfs"):
        return re.fullmatch("[0-9a-f]{64}", part["lfs"].get("sha256", ""))
    return re.fullmatch("[0-9a-f]{40}", part.get("blobId", ""))


def file_digest(path, part):
    with path.open("rb") as stream:
        if part.get("lfs"):
            return hashlib.file_digest(stream, "sha256").hexdigest()
        digest = hashlib.sha1()
        digest.update(f"blob {part['size']}".encode() + bytes(1))
        return hashlib.file_digest(stream, lambda: digest).hexdigest()


def bundle_directory_name(key):
    return hashlib.sha256(repr(tuple(key)).encode()).hexdigest()[:20]


def destination(target, source):
    parts = source.split("/")
    if any(not p or p.startswith(".") or p.endswith((".", " ")) or os.path.isreserved(p)
           or chr(92) in p or ":" in p for p in parts):
        raise ValueError(tr("Invalid filename"))
    path = target.joinpath(*parts)
    if not path.resolve().is_relative_to(target.resolve()):
        raise ValueError(tr("Invalid filename"))
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def read_page(cursors):
    return discovery.read_pages(cursors, remote, variants)


def page_url(query, kind="all", publisher=""):
    return discovery.page_urls(query, kind, publisher)


def download(model, folder, progress, stop):
    if model.issue or not model.size:
        raise ValueError(tr('Check the model files first.'))
    target = folder / bundle_directory_name(model.key)
    target.mkdir(exist_ok=True)
    if target.resolve().parent != folder.resolve():
        raise ValueError(tr('The download path is outside the selected folder.'))
    completed = 0
    for part in model.parts:
        if stop.is_set():
            raise ValueError(tr('Download paused. Resume it in Unfinished downloads.'))
        source = part["rfilename"]
        name = source.rsplit("/", 1)[-1]
        allowed = ASSET_SUFFIXES if model.files_only else (".gguf",)
        if not name.lower().endswith(allowed):
            raise ValueError(tr('Invalid filename'))
        expected = (part.get("lfs") or {}).get("sha256") or part.get("blobId")
        if not valid_digest(part):
            raise ValueError(tr('The publisher did not provide a SHA-256 checksum.'))
        dest = destination(target, source if model.files_only else name)
        if dest.exists():
            if file_digest(dest, part) != expected:
                raise ValueError(tr('Existing file failed verification. Check {0}', dest))
            completed += part["size"]
            continue
        path = dest.with_suffix(dest.suffix + ".part")
        if path.is_symlink() or (path.exists() and path.stat().st_nlink != 1):
            raise ValueError(tr('Invalid temporary file path'))
        size = part["size"]
        offset = path.stat().st_size if path.exists() else 0
        if offset > size:
            offset = 0
        if shutil.disk_usage(target).free < size-offset:
            raise OSError(tr('Disk is full. Free up space to resume.'))
        url = f"https://huggingface.co/{quote(model.repo)}/resolve/{model.revision}/{quote(source)}"
        if offset < size:
            request = Request(url, headers={"Range": f"bytes={offset}-"} if offset else {})
            with remote(request, timeout=30) as reply:
                if reply.status == 206:
                    if reply.headers.get("Content-Range") != f"bytes {offset}-{size-1}/{size}":
                        raise ValueError(tr('The server returned a different byte range. Progress was saved.'))
                elif reply.status == 200:
                    offset = 0
                else:
                    raise ValueError(tr('The server returned an invalid file.'))
                progress(completed + offset)
                with path.open("ab" if offset else "wb") as f:
                    while chunk := reply.read(1024 * 1024):
                        if stop.is_set():
                            raise ValueError(tr('Download paused. Resume it in Unfinished downloads.'))
                        if f.tell() + len(chunk) > size:
                            raise ValueError(tr('File exceeds the expected size.'))
                        f.write(chunk)
                        progress(completed + f.tell())
        if size == 0 and not path.exists():
            path.touch(exist_ok=False)
        if path.stat().st_size != size:
            raise ValueError(tr('Download interrupted. Progress was saved.'))
        actual = file_digest(path, part)
        if actual != expected:
            path.unlink()
            raise ValueError(tr('Verification failed for {0}. Retry this file.', name))
        path.rename(dest)
        completed += part["size"]
    return target

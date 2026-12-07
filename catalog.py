"""Local resource checks and revision-pinned Hugging Face GGUF downloads."""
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

    @property
    def key(self):
        return self.repo, self.revision, self.name

    @property
    def quant(self):
        match = re.search(r"(?:^|[-._/])((?:I?Q\d|BF16|F16|F32)[A-Z0-9_]*)", self.name, re.I)
        return match[1].upper() if match else self.name.rsplit("/", 1)[-1]

    def assess(self, resources):
        if self.issue:
            return 2, "待核实", self.issue
        rank, label = capacity(self.size, resources)
        if rank == 2:
            return rank, label, "检查存储目录权限或重新检测配置"
        ram, gpu, disk = resources
        need = self.size / GIB * 1.15 + 2
        space = 2 * self.size / GIB + 1
        if rank == 4:
            reason = f"建议预留 {space:.1f} GiB 磁盘空间，当前可用 {disk:.1f} GiB"
        else:
            free = "未知" if gpu is None else f"{gpu:.1f} GiB"
            reason = f"预计运行需 {need:.1f} GiB · 可用显存 {free} · 可用内存 {ram:.1f} GiB"
        return rank, label, reason


def variants(data):
    repo, revision = data["id"], data.get("sha", "")
    files = data.get("siblings", [])
    sizes = gguf_sizes(files)
    groups = {}
    for file in files:
        name = file["rfilename"]
        if name in sizes:
            m = SHARD.fullmatch(name)
            key = f"{m[1]} ({m[3]} 片)" if m else name
            groups.setdefault(key, []).append(file)
    for name, parts in groups.items():
        size = sizes[parts[0]["rfilename"]]
        issue = ""
        if size == -1:
            issue = "分片不完整"
        elif not size or not revision:
            issue = "大小或版本未知"
        elif data.get("gated"):
            issue = "发布者要求下载授权"
        elif not chat_candidate(data):
            issue = "未确认是聊天权重"
        elif not all((p.get("lfs") or {}).get("sha256") for p in parts):
            issue = "缺少 SHA-256 校验值"
        yield Variant(repo, revision, name, parts, size, issue)


def read_page(url):
    with remote(url) as response:
        rows = json.load(response)
        link = response.headers.get("Link", "")
    match = re.search(r'<([^>]+)>;\s*rel="?next\b', link)
    next_url = match[1] if match and match[1].startswith(API + "?") else None

    def details(row):
        try:
            with remote(API + "/" + quote(row["id"]) + "?blobs=true") as response:
                return list(variants({**row, **json.load(response)})), ""
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return [], f"{row['id']} · {exc}"

    models, errors = [], []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for group, error in pool.map(details, rows):
            models.extend(group)
            if error:
                errors.append(error)
    return models, errors, next_url


def page_url(query):
    return search_url(query, True, limit=10)


def download(model, folder, progress, stop):
    if model.issue or not model.size:
        raise ValueError("请先核实模型文件")
    target = folder / hashlib.sha256(repr(model.key).encode()).hexdigest()[:20]
    target.mkdir(exist_ok=True)
    if target.resolve().parent != folder.resolve():
        raise ValueError("下载目录不在所选位置")
    completed = 0
    for part in model.parts:
        if stop.is_set():
            raise ValueError("下载已暂停，可在未完成任务中继续")
        source = part["rfilename"]
        name = source.rsplit("/", 1)[-1]
        if os.path.isreserved(name) or "\\" in name or not name.lower().endswith(".gguf"):
            raise ValueError("文件名无效")
        expected = (part.get("lfs") or {}).get("sha256")
        if not expected:
            raise ValueError("发布者未提供 SHA-256 校验值")
        dest = target / name
        if dest.exists():
            with dest.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                    raise ValueError(f"已有文件校验失败，请检查 {dest}")
            completed += part["size"]
            continue
        path = dest.with_suffix(dest.suffix + ".part")
        if path.is_symlink() or (path.exists() and path.stat().st_nlink != 1):
            raise ValueError("临时文件路径异常")
        size = part["size"]
        offset = path.stat().st_size if path.exists() else 0
        if offset > size:
            offset = 0
        if shutil.disk_usage(target).free < size-offset:
            raise OSError("磁盘空间不足，清理后可继续")
        url = f"https://huggingface.co/{quote(model.repo)}/resolve/{model.revision}/{quote(source)}"
        if offset < size:
            request = Request(url, headers={"Range": f"bytes={offset}-"} if offset else {})
            with remote(request, timeout=30) as reply:
                if reply.status == 206:
                    if reply.headers.get("Content-Range") != f"bytes {offset}-{size-1}/{size}":
                        raise ValueError("服务器返回的文件范围不匹配，已保留原进度")
                elif reply.status == 200:
                    offset = 0
                else:
                    raise ValueError("服务器未返回有效文件")
                progress(completed + offset)
                with path.open("ab" if offset else "wb") as f:
                    while chunk := reply.read(1024 * 1024):
                        if stop.is_set():
                            raise ValueError("下载已暂停，可在未完成任务中继续")
                        if f.tell() + len(chunk) > size:
                            raise ValueError("文件大小超过清单记录")
                        f.write(chunk)
                        progress(completed + f.tell())
        if path.stat().st_size != size:
            raise ValueError("下载中断，已保留进度")
        with path.open("rb") as f:
            actual = hashlib.file_digest(f, "sha256").hexdigest()
        if actual != expected:
            path.unlink()
            raise ValueError(f"{name} 校验失败，请重试该分片")
        path.rename(dest)
        completed += part["size"]
    return target

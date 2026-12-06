"""Browse Hugging Face model repositories and their file metadata."""
import json
import queue
import re
import shutil
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk
from urllib.parse import quote, urlencode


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
        return 2, "待核实"
    weight = size / GIB
    if disk < 2 * weight + 1:
        return 4, "磁盘紧张"
    needed = weight * 1.15 + 2
    if ram >= 3 and vram is not None and vram >= needed:
        return 0, "推荐 GPU"
    if ram >= needed:
        return 1, "CPU 可试"
    return 3, "内存紧张"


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
        return "未知"
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:.2f} {unit}"
        size /= 1024


class ModelLibrary(tk.Frame):
    def __init__(self, parent, remote, ui):
        super().__init__(parent, bg=ui["PANEL"], padx=10, pady=8)
        self.remote = remote
        self.events = queue.Queue()
        self.tickets = {}
        self.next_page = None
        self.seen = set()
        self.repositories = {}
        self.resources = (None, None, None)
        self.metrics = None
        self.data_path = ui["DATA"]
        self.file_data = None
        self.started = False
        self.timer = None
        self.bind("<Destroy>", self.cleanup)
        style = ttk.Style(self)
        style.configure("Models.Treeview", background=ui["FIELD"], fieldbackground=ui["FIELD"],
                        foreground=ui["INK"], rowheight=26, borderwidth=0)
        style.map("Models.Treeview", background=[("selected", "#464271")],
                  foreground=[("selected", "white")])
        style.configure("Models.Treeview.Heading", background=ui["EDGE"], foreground=ui["INK"])
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self.rowconfigure(4, weight=1)
        bar = tk.Frame(self, bg=ui["PANEL"])
        bar.grid(row=0, sticky="ew")
        self.more = ttk.Button(bar, text="更多", state="disabled", width=5, command=self.load_more)
        self.more.pack(side="right")
        ttk.Button(bar, text="搜索", command=self.search, width=5,
                   style="Accent.TButton").pack(side="right", padx=6)
        self.formats = ttk.Combobox(bar, values=("全部", "GGUF"), width=6, state="readonly")
        self.formats.current(1)
        self.formats.pack(side="right", padx=(6, 0))
        self.formats.bind("<<ComboboxSelected>>", self.search)
        self.query = tk.Entry(bar, bg=ui["FIELD"], fg=ui["INK"], insertbackground=ui["INK"],
                              relief="flat", width=12)
        self.query.pack(fill="x", expand=True, ipady=5)
        self.query.bind("<Return>", self.search)
        header = tk.Frame(self, bg=ui["PANEL"])
        header.grid(row=1, sticky="ew", pady=4)
        ttk.Button(header, text="配置与依据", command=self.explain).pack(side="right")
        self.hardware = ui["label"](header, "正在检测本机配置…", size=9)
        self.hardware.pack(fill="x")
        self.summary = ui["label"](header, "输入名称搜索，留空查看热门仓库", size=9)
        self.summary.pack(fill="x")
        self.results = self.table(2, (("仓库", 390), ("4 位预估", 87), ("发布者", 90), ("下载次数", 82)))
        self.results.bind("<<TreeviewSelect>>", self.details)
        self.details_label = ui["label"](self, "选择仓库查看文件版本", size=9)
        self.details_label.grid(row=3, sticky="ew", pady=5)
        self.files = self.table(4, (("文件名 / 量化 / 分片", 430), ("本机估算", 87),
                                    ("整组大小", 94), ("文件大小", 94)))
        self.value = tk.StringVar(self)
        footer = tk.Frame(self, bg=ui["PANEL"])
        footer.grid(row=5, sticky="ew", pady=(5, 0))
        self.download = ttk.Button(footer, text="打开下载页", state="disabled", command=self.open_file)
        self.download.pack(side="right", padx=(6, 0))
        tk.Entry(footer, textvariable=self.value, state="readonly", readonlybackground=ui["FIELD"],
                 fg=ui["MUTED"], relief="flat").pack(fill="both", expand=True)
        self.files.bind("<<TreeviewSelect>>", self.select_file)
        self.bind("<Map>", self.open_library)

    def open_library(self, event):
        if event.widget is self:
            if not self.started:
                self.search()
            else:
                self.refresh_hardware()

    def update_metrics(self, cpu, gpu, memory):
        first = self.metrics is None
        self.metrics = cpu, gpu, memory
        if first:
            self.refresh_hardware()

    def refresh_hardware(self):
        if self.metrics is None:
            return
        cpu, gpu, (_, used, total) = self.metrics
        ram = total - used if total is not None and used is not None else None
        vram = None
        if gpu.get("memory.total") and gpu.get("memory.used") is not None:
            vram = (gpu["memory.total"] - gpu["memory.used"]) / 1024
        try:
            disk = shutil.disk_usage(self.data_path).free / GIB
        except OSError:
            disk = None
        self.resources = ram, vram, disk
        def amount(x):
            return "未知" if x is None else f"{x:.1f}"
        summary = f"可用 GiB · 显存 {amount(vram)} · 内存 {amount(ram)} · 磁盘 {amount(disk)}"
        self.hardware.configure(text=summary)
        self.report = (f"{cpu}\n内存合计 {amount(total)} GiB\n"
                       f"{gpu.get('name', '未检测到 NVIDIA 显卡')} · "
                       f"显存合计 {amount(gpu['memory.total']/1024 if gpu.get('memory.total') else None)} GiB\n"
                       f"存储位置 {self.data_path}\n{summary}")
        self.rank_repos()
        if self.file_data:
            self.show_files(self.file_data)

    def explain(self):
        self.refresh_hardware()
        messagebox.showinfo("本机配置与推荐依据",
            getattr(self, "report", "暂未取得硬件数据") +
            "\n\n搜索或打开此窗口时更新可用容量。排序在本机完成。\n"
            "仓库按聊天 GGUF 的参数量估算 4 位版本，每参数约 0.65 字节。"
            "仓库未必提供该版本。下表按实际文件大小重新估算。\n\n"
            "运行预算为权重大小 × 1.15 + 2 GiB。磁盘预留两份权重加 1 GiB。"
            "推荐 GPU 要求首张 NVIDIA 显卡显存够用且可用内存至少 3 GiB。"
            "CPU 可试表示内存够用，速度待测。\n\n"
            "这里只估算短文本对话。引擎支持、长对话和图片依赖需另行验证。", parent=self)

    def rank_repos(self):
        order = []
        for item, row in self.repositories.values():
            rank, label = capacity(estimated_size(row), self.resources)
            if row.get("gated"):
                rank, label = 2, "需授权"
            self.results.set(item, "4 位预估", label)
            order.append((rank, item))
        for index, (_, item) in enumerate(sorted(order, key=lambda pair: pair[0])):
            self.results.move(item, "", index)

    def table(self, row, columns):
        panel = ttk.Frame(self)
        panel.grid(row=row, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(0, weight=1)
        table = ttk.Treeview(panel, columns=[name for name, _ in columns], show="headings",
                             height=2, style="Models.Treeview", selectmode="browse")
        for i, (name, width) in enumerate(columns):
            table.heading(name, text=name, anchor="w")
            table.column(name, width=width, minwidth=100 if i == 0 else 80, stretch=i == 0)
        scroll = ttk.Scrollbar(panel, command=table.yview, style="Dark.Vertical.TScrollbar")
        table.configure(yscrollcommand=scroll.set)
        table.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        return table

    def request(self, kind, url):
        ticket = self.tickets[kind] = object()

        def fetch():
            try:
                with self.remote(url, timeout=15) as response:
                    data = json.load(response)
                    links = response.headers.get("Link", "")
                self.events.put((kind, ticket, data, links, None))
            except Exception as exc:
                self.events.put((kind, ticket, None, "", str(exc)))

        threading.Thread(target=fetch, daemon=True).start()
        if self.timer is None:
            self.timer = self.after(80, self.receive)

    def cleanup(self, event):
        if event.widget is self and self.timer is not None:
            self.after_cancel(self.timer)

    def search(self, _event=None):
        self.started = True
        self.repositories.clear()
        self.file_data = None
        self.refresh_hardware()
        self.tickets.clear()
        self.seen.clear()
        self.results.delete(*self.results.get_children())
        self.files.delete(*self.files.get_children())
        self.details_label.configure(text="选择仓库查看文件版本")
        self.value.set("")
        self.next_page = search_url(self.query.get().strip(), self.formats.get() == "GGUF")
        self.load_more()

    def load_more(self):
        self.more.configure(state="disabled")
        self.summary.configure(text="正在查询 Hugging Face…")
        self.request("search", self.next_page)

    def details(self, _event=None):
        selected = self.results.selection()
        if not selected:
            return
        repo = self.results.set(selected[0], "仓库")
        self.file_data = None
        self.files.delete(*self.files.get_children())
        self.value.set(repo)
        self.details_label.configure(text="正在读取文件清单…")
        self.request("files", API + "/" + quote(repo) + "?blobs=true")

    def select_file(self, _event=None):
        selected = self.files.selection()
        self.download.configure(state="normal" if selected and self.file_data else "disabled")
        if selected:
            self.value.set(self.files.set(selected[0], "#1"))

    def open_file(self):
        selected = self.files.selection()
        if not selected or not self.file_data:
            return
        repo = self.file_data["id"]
        revision = self.file_data.get("sha") or "main"
        filename = self.files.set(selected[0], "#1")
        url = f"https://huggingface.co/{quote(repo)}/blob/{quote(revision)}/{quote(filename)}"
        if not webbrowser.open(url):
            messagebox.showerror("打开下载页", "请在浏览器中打开 " + url, parent=self)

    def receive(self):
        self.timer = None
        while not self.events.empty():
            kind, ticket, data, links, error = self.events.get_nowait()
            if self.tickets.get(kind) is not ticket:
                continue
            del self.tickets[kind]
            try:
                if error:
                    raise ValueError(error)
                if kind == "search":
                    self.show_results(data, links)
                else:
                    self.show_files(data)
            except (KeyError, ValueError, TypeError, AttributeError) as exc:
                if kind == "search":
                    self.summary.configure(text=f"查询失败，请重试 · {exc}")
                    self.more.configure(text="重试", state="normal")
                else:
                    self.details_label.configure(text=f"读取失败，请重新选择仓库 · {exc}")
        if self.tickets:
            self.timer = self.after(80, self.receive)

    def show_results(self, rows, links):
        for row in rows:
            repo = row["id"]
            if repo in self.seen:
                continue
            self.seen.add(repo)
            author = repo.split("/")[0] if "/" in repo else row.get("author", "未知")
            item = self.results.insert("", "end", values=(repo, "", author, row.get("downloads", "未知")))
            self.repositories[repo] = item, row
        self.rank_repos()
        match = re.search(r'<([^>]+)>;\s*rel="?next\b', links)
        self.next_page = match[1] if match and match[1].startswith(API + "?") else None
        self.more.configure(text="更多", state="normal" if self.next_page else "disabled")
        status = f"已列出 {len(self.seen)} 个仓库" if self.seen else "没有匹配的仓库"
        self.summary.configure(text=f"Hugging Face · {status}")

    def show_files(self, data):
        self.file_data = data
        rows = data["siblings"]
        _, metadata = self.repositories.get(data.get("id"), (None, {}))
        is_chat = chat_candidate({**metadata, **data})
        sizes = gguf_sizes(rows)
        selected = self.files.selection()
        old_file = self.files.set(selected[0], "#1") if selected else None
        self.files.delete(*self.files.get_children())
        ranked = []
        for row in rows:
            name = row["rfilename"]
            size = sizes.get(name)
            rank, label = 5, ""
            if size == -1:
                label = "缺片"
            elif name in sizes and data.get("gated"):
                label = "需授权"
            elif name in sizes and is_chat:
                rank, label = capacity(size, self.resources)
            group = file_size(size) if size and size > 0 else ""
            ranked.append((rank, not name.lower().endswith(WEIGHTS), name, label, group, file_size(row.get("size"))))
        for _, _, name, label, group, size in sorted(ranked):
            item = self.files.insert("", "end", values=(name, label, group, size))
            if name == old_file:
                self.files.selection_set(item)
                self.files.see(item)
        revision = (data.get("sha") or "未知")[:12]
        access = " · 下载需授权" if data.get("gated") else ""
        self.details_label.configure(text=f"版本 {revision} · {len(rows)} 个文件{access}")

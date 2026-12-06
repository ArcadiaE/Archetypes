"""Local Ollama service and per-folder deployment records."""
from contextlib import closing
from dataclasses import asdict
import msvcrt
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess
import tempfile
import time
import uuid
import zipfile

import psutil
import catalog


HERE = Path(__file__).resolve().parent


def database(folder):
    db = sqlite3.connect(folder / "LocalAI.sqlite3")
    db.execute("""CREATE TABLE IF NOT EXISTS models (
        repo TEXT, revision TEXT, variant TEXT, mode TEXT,
        name TEXT, digest TEXT, version TEXT, checked TEXT,
        PRIMARY KEY(repo, revision, variant, mode))""")
    db.execute("""CREATE TABLE IF NOT EXISTS turns (
        id INTEGER PRIMARY KEY, model TEXT, session TEXT, question TEXT, answer TEXT)""")
    db.execute("CREATE INDEX IF NOT EXISTS turn_session ON turns(session,id)")
    db.execute("CREATE TABLE IF NOT EXISTS titles (session TEXT PRIMARY KEY, title TEXT NOT NULL)")
    db.execute("""CREATE TABLE IF NOT EXISTS imported (
        session TEXT, original_id INTEGER, turn INTEGER UNIQUE, complete INTEGER,
        PRIMARY KEY(session,original_id))""")
    db.execute("""CREATE TABLE IF NOT EXISTS jobs (
        job TEXT, mode TEXT, manifest TEXT, PRIMARY KEY(job,mode))""")
    return db


def sessions(folder, model, query):
    with closing(database(folder)) as db:
        return db.execute("""
            SELECT s.session, COALESCE(t.title,substr(first.question,1,40))
            FROM (SELECT session,MIN(id) AS start,MAX(id) AS latest FROM turns
                  WHERE model=? OR session LIKE 'legacy-%' GROUP BY session) s
            JOIN turns first ON first.id=s.start
            LEFT JOIN titles t ON t.session=s.session
            WHERE ?='' OR instr(lower(t.title),lower(?)) OR EXISTS (
                SELECT 1 FROM turns m WHERE m.session=s.session AND
                (instr(lower(m.question),lower(?)) OR instr(lower(m.answer),lower(?))))
            ORDER BY s.latest DESC""",(model,query,query,query,query)).fetchall()


def rename_session(folder, session, title):
    title = title.strip()
    if not 1 <= len(title) <= 80:
        raise ValueError("请填写 1 至 80 个字符的名称")
    with closing(database(folder)) as db, db:
        db.execute("INSERT OR REPLACE INTO titles VALUES (?,?)",(session,title))


def delete_session(folder, session):
    with closing(database(folder)) as db, db:
        db.execute("DELETE FROM imported WHERE session=?",(session,))
        db.execute("DELETE FROM titles WHERE session=?",(session,))
        db.execute("DELETE FROM turns WHERE session=?",(session,))


def backup_chats(folder, key, name, path):
    with closing(database(folder)) as db:
        rows = db.execute("""SELECT t.session,h.title,t.model,t.question,t.answer,
            i.original_id,i.complete FROM turns t
            LEFT JOIN titles h ON h.session=t.session LEFT JOIN imported i ON i.turn=t.id
            WHERE t.model=? OR t.session LIKE 'legacy-%' ORDER BY t.id""",(name,)).fetchall()
    if not rows:
        raise ValueError("没有可备份的会话")
    data = json.dumps(dict(format="LocalAI-1",key=key,name=name,rows=rows),ensure_ascii=False)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp)/"backup.localai"
        staged.write_text(data,encoding="utf-8")
        staged.rename(path)  # Windows rejects an existing destination.
    return len({row[0] for row in rows})


def restore_chats(folder, key, name, path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data,dict) or data.get("format") != "LocalAI-1"
            or not isinstance(data.get("name"),str) or not isinstance(data.get("rows"),list)
            or not data["rows"]):
        raise ValueError("无效的聊天备份")
    if data.get("key") != list(key):
        raise ValueError("请在备份对应的模型版本中恢复")
    added, skipped = {}, set()
    with closing(database(folder)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        existing_sessions = {s for s, in db.execute("SELECT DISTINCT session FROM turns")}
        for row in data["rows"]:
            if not isinstance(row,list) or len(row)!=7:
                raise ValueError("记录格式不正确")
            session,title,model,question,answer,original,complete = row
            if (not all(isinstance(v,str) for v in (session,model,question,answer))
                    or not session or (title is not None and
                    (not isinstance(title,str) or not 1<=len(title.strip())<=80))):
                raise ValueError("会话内容不正确")
            legacy = session.startswith("legacy-")
            if original is not None:
                if (not legacy or type(original) is not int or not -(2**63)<=original<2**63
                        or type(complete) is not int or complete not in (0,1)):
                    raise ValueError("旧会话标记不正确")
            elif complete is not None or (not legacy and model!=data["name"]):
                raise ValueError("模型或会话标记不正确")
            if session in existing_sessions:
                skipped.add(session)
                continue
            if session not in added:
                added[session] = title
                if title is not None:
                    db.execute("INSERT INTO titles VALUES (?,?)",(session,title))
            elif added[session]!=title:
                raise ValueError("同一会话含不同标题")
            if original is None and model==data["name"]:
                model = name
            turn = db.execute("INSERT INTO turns(session,model,question,answer) VALUES (?,?,?,?)",
                              (session,model,question,answer)).lastrowid
            if original is not None:
                db.execute("INSERT INTO imported VALUES (?,?,?,?)",(session,original,turn,complete))
    return len(added),len(skipped)


def import_history(folder, source):
    uri = source.resolve().as_uri() + "?mode=ro"
    count = 0
    with closing(sqlite3.connect(uri, uri=True)) as old, closing(sqlite3.connect(":memory:")) as snapshot:
        old.backup(snapshot)
        rows = snapshot.execute(
            "SELECT id,conversation,model,prompt,answer,complete FROM turns ORDER BY id")
        with closing(database(folder)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            for original, conversation, model, prompt, answer, complete in rows:
                session = "legacy-" + conversation
                previous = db.execute("""SELECT t.model,t.question,t.answer,i.complete
                    FROM imported i JOIN turns t ON i.turn=t.id
                    WHERE i.session=? AND i.original_id=?""",(session,original)).fetchone()
                if previous:
                    if previous != (model,prompt,answer,complete):
                        raise ValueError("已导入的记录与原库不同，本次导入已撤销")
                    continue
                turn = db.execute("INSERT INTO turns(model,session,question,answer) VALUES (?,?,?,?)",
                                  (model,session,prompt,answer)).lastrowid
                db.execute("INSERT INTO imported VALUES (?,?,?,?)",(session,original,turn,complete))
                count += 1
    return count


def unfinished(folder, mode):
    if not (folder / "LocalAI.sqlite3").exists():
        return []
    with closing(database(folder)) as db:
        return [catalog.Variant(**json.loads(row[0])) for row in
                db.execute("SELECT manifest FROM jobs WHERE mode=? ORDER BY rowid DESC",(mode,))]


def installed(folder, mode):
    if not (folder / "LocalAI.sqlite3").exists():
        return {}
    with closing(database(folder)) as db:
        rows = db.execute("SELECT repo,revision,variant,name,digest,version,checked "
                          "FROM models WHERE mode=? ORDER BY checked DESC", (mode,))
        return {row[:3]: row[3:] for row in rows}


def api(port, route, body=None, timeout=600):
    with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)) as conn:
        if body is None:
            conn.request("GET", "/api/" + route)
        else:
            conn.request("POST", "/api/" + route, json.dumps(body),
                         {"Content-Type": "application/json"})
        response = conn.getresponse()
        result = json.load(response)
        if response.status >= 400 or result.get("error"):
            raise RuntimeError(result.get("error", response.reason))
        return result


def existing():
    try:
        return api(11434, "version", timeout=2)["version"]
    except (OSError, ValueError, KeyError, http.client.HTTPException, RuntimeError):
        return None


def executable(folder, report):
    runtime = folder / "OllamaRuntime"
    for path in (runtime / "ollama.exe", HERE.parent / "Programs/Ollama/ollama.exe",
                 Path(os.environ["LOCALAPPDATA"]) / "Programs/Ollama/ollama.exe"):
        if path.is_file():
            return path
    system = shutil.which("ollama.exe")
    if system:
        return Path(system)
    report("正在查询 Ollama 官方运行包")
    with catalog.remote("https://api.github.com/repos/ollama/ollama/releases/latest") as reply:
        release = json.load(reply)
    asset = next((a for a in release["assets"] if a["name"] == "ollama-windows-amd64.zip"), None)
    if not asset or not (asset.get("digest") or "").startswith("sha256:"):
        raise RuntimeError("官方运行包或校验值缺失")
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        archive = Path(temp) / "runtime.zip"
        digest = hashlib.sha256()
        with catalog.remote(asset["browser_download_url"], 60) as reply, archive.open("wb") as f:
            while chunk := reply.read(4*1024**2):
                f.write(chunk)
                digest.update(chunk)
                report(f"正在下载 Ollama · {f.tell()/asset['size']:.0%}")
        if archive.stat().st_size != asset["size"] or "sha256:"+digest.hexdigest() != asset["digest"]:
            raise RuntimeError("Ollama 运行包校验失败")
        with zipfile.ZipFile(archive) as z:
            if sum(i.file_size for i in z.infolist()) > shutil.disk_usage(folder).free:
                raise OSError("磁盘空间不足，无法解压运行包")
            z.extractall(Path(temp) / "runtime")
        bins = list((Path(temp) / "runtime").rglob("ollama.exe"))
        if len(bins) != 1:
            raise RuntimeError("运行包目录结构异常")
        bins[0].parent.rename(runtime)
    return runtime / "ollama.exe"


class Engine:
    def __init__(self):
        self.process = None
        self.folder = None
        self.port = None

    def close(self):
        if self.process and self.process.poll() is None:
            try:
                children = psutil.Process(self.process.pid).children(recursive=True)
                self.process.terminate()
                for child in children:
                    try:
                        child.terminate()
                    except psutil.NoSuchProcess:
                        pass
                self.process.wait(timeout=5)
            except psutil.NoSuchProcess:
                pass
        self.process = None

    def connect(self, folder, mode, report):
        if mode == "external":
            self.close()
            if not existing():
                raise RuntimeError("本机 11434 服务不可用，请启动它或选择独立服务")
            self.port = 11434
        elif not self.process or self.process.poll() is not None or self.folder != folder:
            self.close()
            exe = executable(folder, report)
            self.folder = folder
            with socket.socket() as sock:
                sock.bind(("127.0.0.1",0))
                self.port = sock.getsockname()[1]
            address = f"127.0.0.1:{self.port}"
            home = folder / "OllamaHome"
            home.mkdir(exist_ok=True)
            env = dict(os.environ, OLLAMA_HOST=address, OLLAMA_MODELS=str(folder/"OllamaModels"),
                       OLLAMA_NO_CLOUD="1", USERPROFILE=str(home))
            report("正在启动独立 Ollama 服务")
            with (folder / "Ollama.log").open("ab") as log:
                self.process = subprocess.Popen([str(exe),"serve"], env=env, cwd=exe.parent,
                    stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = time.monotonic()+45
            while time.monotonic()<deadline and self.process.poll() is None:
                sockets = psutil.Process(self.process.pid).net_connections(kind="tcp")
                if any(s.status == psutil.CONN_LISTEN and s.laddr.port == self.port for s in sockets):
                    break
                time.sleep(.25)
            else:
                self.close()
                raise RuntimeError(f"服务启动失败，请查看 {folder / 'Ollama.log'}")
        self.version = api(self.port,"version",timeout=60)["version"]
        report(f"Ollama {self.version} 已连接")

    def tags(self):
        return {m["name"]:m["digest"] for m in api(self.port,"tags")["models"]
                if not m.get("remote_host") and not m.get("remote_model")}

    def push(self,path,digest):
        route = "/api/blobs/"+digest
        with closing(http.client.HTTPConnection("127.0.0.1",self.port,timeout=600,
                                                 blocksize=1024**2)) as conn:
            conn.request("HEAD",route)
            response = conn.getresponse()
            response.read()
            if response.status == 200:
                return
            with path.open("rb") as f:
                conn.request("POST",route,f,{"Content-Length":str(path.stat().st_size)})
                response=conn.getresponse()
                if response.status >= 400:
                    raise RuntimeError(response.read(500).decode(errors="replace"))

    def deploy(self, model, folder, mode, progress, stop, report):
        job = json.dumps(model.key)
        with (folder / "deployment.lock").open("a+b") as lock:
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:
                raise RuntimeError("此目录正在部署其他模型，请稍后重试") from None
            with closing(database(folder)) as db, db:
                db.execute("INSERT OR REPLACE INTO jobs VALUES (?,?,?)",
                           (job,mode,json.dumps(asdict(model))))
            result = self._deploy(model,folder,mode,progress,stop,report)
            with closing(database(folder)) as db, db:
                db.execute("DELETE FROM jobs WHERE job=? AND mode=?",(job,mode))
            return result

    def _deploy(self, model, folder, mode, progress, stop, report):
        directory = catalog.download(model,folder,progress,stop)
        if stop.is_set():
            raise RuntimeError("已暂停，已校验文件可复用")
        report("校验完成，准备本地服务")
        self.connect(folder,mode,report)
        tags = self.tags()
        record = installed(folder,mode).get(model.key)
        if record and tags.get(record[0]) == record[1]:
            name,digest = record[:2]
        else:
            name = "localai-" + directory.name + "-" + uuid.uuid4().hex[:8] + ":latest"
            files = {}
            for part in model.parts:
                filename = Path(part["rfilename"]).name
                report("导入 " + filename)
                files[filename] = "sha256:" + part["lfs"]["sha256"]
                self.push(directory/filename,files[filename])
            result = api(self.port,"create",dict(model=name,files=files,stream=False))
            if result.get("status") != "success":
                raise RuntimeError("Ollama 未确认导入完成")
            digest = self.tags()[name]
        with closing(database(folder)) as db, db:
            db.execute("INSERT OR REPLACE INTO models VALUES (?,?,?,?,?,?,?,NULL)",
                       (*model.key,mode,name,digest,self.version))
        report("已导入，正在验证首次回复")
        self.reply(name,digest,[{"role":"user","content":"请只回复一个数字。二加三等于几？"}])
        with closing(database(folder)) as db, db:
            db.execute("UPDATE models SET checked=datetime('now','localtime') WHERE name=? AND mode=?",
                       (name,mode))
        return directory

    def reply(self,name,digest,messages):
        if self.tags().get(name) != digest:
            raise RuntimeError("模型已移除或变更，请在下载页重新部署")
        result = api(self.port,"chat",dict(model=name,messages=messages,stream=False,
            options=dict(num_ctx=4096,num_predict=1024,temperature=0),keep_alive="2m"))
        answer = result.get("message",{}).get("content","").strip()
        if not answer or not result.get("done") or result.get("done_reason")=="length":
            raise RuntimeError("模型没有返回完整正文")
        return answer

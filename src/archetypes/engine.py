"""Local Ollama service and per-folder deployment records."""
from localize import tr
from contextlib import closing, contextmanager
from dataclasses import asdict
import msvcrt
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import select
import socket
import sqlite3
import stat
import subprocess
import tempfile
import threading
import time
import uuid
import zipfile

import psutil
import catalog


from localize import ROOT

HERE = ROOT

OLLAMA_TAG = "v0.40.21"
OLLAMA_ASSET = "ollama-windows-amd64.zip"
OLLAMA_SHA256 = "fa72024c5efea1161a595d09838e045f2a100feb8ab0c01f4d5b3c9d92c64130"
OLLAMA_RELEASE = "https://api.github.com/repos/ollama/ollama/releases/tags/" + OLLAMA_TAG


class ReplyCancelled(Exception):
    pass


class ReplyRequest:
    def __init__(self):
        self.cancelled = threading.Event()
        self.lock = threading.Lock()
        self.sock = None

    def check(self):
        if self.cancelled.is_set():
            raise ReplyCancelled()

    def attach(self, sock):
        with self.lock:
            self.check()
            self.sock = sock

    def detach(self):
        with self.lock:
            self.sock = None

    def cancel(self):
        with self.lock:
            self.cancelled.set()
            sock = self.sock
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass


def database_path(folder):
    legacy = folder / "LocalAI.sqlite3"
    return legacy if legacy.is_file() else folder / "ModIsle.sqlite3"


def database(folder):
    db = sqlite3.connect(database_path(folder))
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
    db.execute("CREATE TABLE IF NOT EXISTS bundles (repo TEXT, revision TEXT, name TEXT, kind TEXT, directory TEXT, PRIMARY KEY(repo,revision,name))")
    db.execute("CREATE TABLE IF NOT EXISTS manifests (repo TEXT, revision TEXT, name TEXT, manifest TEXT, PRIMARY KEY(repo,revision,name))")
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
        raise ValueError(tr('Enter a name with 1 to 80 characters.'))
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
        raise ValueError(tr('No chats to back up.'))
    data = json.dumps(dict(format="ModIsle-1",key=key,name=name,rows=rows),ensure_ascii=False)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp)/"backup.modisle"
        staged.write_text(data,encoding="utf-8")
        staged.rename(path)  # Windows rejects an existing destination.
    return len({row[0] for row in rows})


def restore_chats(folder, key, name, path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data,dict) or data.get("format") not in ("ModIsle-1", "LocalAI-1")
            or not isinstance(data.get("name"),str) or not isinstance(data.get("rows"),list)
            or not data["rows"]):
        raise ValueError(tr('Invalid chat backup.'))
    if data.get("key") != list(key):
        raise ValueError(tr('Open the matching model version to restore this backup.'))
    added, skipped = {}, set()
    with closing(database(folder)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        existing_sessions = {s for s, in db.execute("SELECT DISTINCT session FROM turns")}
        for row in data["rows"]:
            if not isinstance(row,list) or len(row)!=7:
                raise ValueError(tr('Invalid record format.'))
            session,title,model,question,answer,original,complete = row
            if (not all(isinstance(v,str) for v in (session,model,question,answer))
                    or not session or (title is not None and
                    (not isinstance(title,str) or not 1<=len(title.strip())<=80))):
                raise ValueError(tr('Invalid chat contents.'))
            legacy = session.startswith("legacy-")
            if original is not None:
                if (not legacy or type(original) is not int or not -(2**63)<=original<2**63
                        or type(complete) is not int or complete not in (0,1)):
                    raise ValueError(tr('Invalid imported chat marker.'))
            elif complete is not None or (not legacy and model!=data["name"]):
                raise ValueError(tr('Invalid model or chat marker.'))
            if session in existing_sessions:
                skipped.add(session)
                continue
            if session not in added:
                added[session] = title
                if title is not None:
                    db.execute("INSERT INTO titles VALUES (?,?)",(session,title))
            elif added[session]!=title:
                raise ValueError(tr('Conflicting titles in one chat.'))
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
                        raise ValueError(tr('Imported records conflict with the source. Import rolled back.'))
                    continue
                turn = db.execute("INSERT INTO turns(model,session,question,answer) VALUES (?,?,?,?)",
                                  (model,session,prompt,answer)).lastrowid
                db.execute("INSERT INTO imported VALUES (?,?,?,?)",(session,original,turn,complete))
                count += 1
    return count


def unfinished(folder, mode):
    if not database_path(folder).exists():
        return []
    with closing(database(folder)) as db:
        return [catalog.Variant(**json.loads(row[0])) for row in
                db.execute("SELECT manifest FROM jobs WHERE mode=? ORDER BY rowid DESC",(mode,))]


def downloaded(folder):
    if not database_path(folder).is_file():
        return {}
    with closing(database(folder)) as db:
        rows = db.execute("SELECT repo,revision,name,directory FROM bundles").fetchall()
    return {row[:3]: folder / row[3] for row in rows if Path(row[3]).name == row[3]
            and (folder / row[3]).is_dir()}


def saved_variants(folder, mode=None):
    if not database_path(folder).is_file():
        return {}
    paths = downloaded(folder)
    visible = set(paths)
    if mode:
        visible.update(key for key, record in installed(folder, mode).items() if record[1])
    with closing(database(folder)) as db:
        rows = db.execute("SELECT manifest FROM manifests").fetchall()
        bundles = db.execute("SELECT repo,revision,name,kind FROM bundles").fetchall()
    variants = [catalog.Variant(**json.loads(row[0])) for row in rows]
    result = {v.key:v for v in variants if v.key in visible}
    for repo,revision,name,kind in bundles:
        key = repo,revision,name
        if key in paths and key not in result:
            result[key] = catalog.Variant(repo,revision,name,[],None,"",kind,True)
    return result


@contextmanager
def model_lock(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "deployment.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            raise RuntimeError(tr("Another model is being set up in this folder. Try again later.")) from None
        yield


def installed(folder, mode):
    if not database_path(folder).exists():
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


def delete_ollama_model(port, name):
    payload = json.dumps({"model": name}).encode()
    with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=30)) as conn:
        conn.request("DELETE", "/api/delete", payload, {"Content-Type": "application/json"})
        response = conn.getresponse()
        raw = response.read()
    if response.status in (200, 204):
        if raw.strip():
            result = json.loads(raw)
            if isinstance(result, dict) and result.get("error"):
                raise RuntimeError(result["error"])
        return
    if response.status == 404:
        return
    raise RuntimeError(raw[:1000].decode(errors="replace") or response.reason)


def existing():
    try:
        return api(11434, "version", timeout=2)["version"]
    except (OSError, ValueError, KeyError, http.client.HTTPException, RuntimeError):
        return None


def executable(folder, report, allow_download=True):
    runtime = folder / "OllamaRuntime"
    for path in (runtime / "ollama.exe", HERE.parent / "Programs/Ollama/ollama.exe",
                 Path(os.environ["LOCALAPPDATA"]) / "Programs/Ollama/ollama.exe"):
        if path.is_file():
            return path
    system = shutil.which("ollama.exe")
    if system:
        return Path(system)
    if not allow_download:
        raise RuntimeError(tr("A local Ollama runtime is required."))
    report(tr('Finding the official Ollama runtime…'))
    with catalog.remote(OLLAMA_RELEASE) as reply:
        release = json.load(reply)
    if release.get("tag_name") != OLLAMA_TAG or release.get("draft") or release.get("prerelease"):
        raise RuntimeError(tr("Unexpected Ollama release."))
    asset = next((a for a in release.get("assets", []) if a.get("name") == OLLAMA_ASSET), None)
    if not asset or asset.get("digest") != "sha256:" + OLLAMA_SHA256:
        raise RuntimeError(tr("The Ollama release checksum has changed."))
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        archive = Path(temp) / "runtime.zip"
        digest = hashlib.sha256()
        with catalog.remote(asset["browser_download_url"], 60) as reply, archive.open("wb") as f:
            while chunk := reply.read(4*1024**2):
                f.write(chunk)
                digest.update(chunk)
                report(tr('Downloading Ollama · {0:.0%}', f.tell() / asset['size']))
        if archive.stat().st_size != asset["size"] or digest.hexdigest() != OLLAMA_SHA256:
            raise RuntimeError(tr('Ollama runtime verification failed.'))
        with zipfile.ZipFile(archive) as z:
            if sum(i.file_size for i in z.infolist()) > shutil.disk_usage(folder).free:
                raise OSError(tr('Not enough disk space to extract the runtime.'))
            z.extractall(Path(temp) / "runtime")
        bins = list((Path(temp) / "runtime").rglob("ollama.exe"))
        if len(bins) != 1:
            raise RuntimeError(tr('Unexpected runtime archive layout.'))
        bins[0].parent.rename(runtime)
    return runtime / "ollama.exe"


def clear_download_records(folder, key):
    with closing(database(folder)) as db, db:
        db.execute("DELETE FROM bundles WHERE repo=? AND revision=? AND name=?", key)
        db.execute("DELETE FROM jobs WHERE job=?", (json.dumps(key),))
        active = db.execute("""SELECT 1 FROM models
            WHERE repo=? AND revision=? AND variant=? AND digest<>'' LIMIT 1""", key).fetchone()
        if not active:
            db.execute("DELETE FROM manifests WHERE repo=? AND revision=? AND name=?", key)


def check_bundle_tree(target, model):
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    root_info = target.lstat()
    if (not stat.S_ISDIR(root_info.st_mode)
            or getattr(root_info, "st_file_attributes", 0) & reparse):
        raise ValueError(tr("Unsafe model folder."))
    allowed_files = set()
    for part in model.parts:
        source = part["rfilename"]
        relative = source if model.files_only else source.rsplit("/", 1)[-1]
        pieces = relative.split("/")
        if (any(not p or p in (".", "..") or p.startswith(".") or p.endswith((".", " "))
                or os.path.isreserved(p) or "\\" in p or ":" in p for p in pieces)):
            raise ValueError(tr("Unsafe model folder."))
        allowed_files.add("/".join(pieces))
        allowed_files.add("/".join(pieces) + ".part")
    allowed_dirs = set()
    for name in allowed_files:
        parent = Path(name).parent
        while parent != Path("."):
            allowed_dirs.add(parent.as_posix())
            parent = parent.parent

    def walk(directory, prefix=""):
        with os.scandir(directory) as entries:
            for entry in entries:
                relative = prefix + entry.name
                info = entry.stat(follow_symlinks=False)
                if entry.is_symlink() or getattr(info, "st_file_attributes", 0) & reparse:
                    raise ValueError(tr("Unsafe model folder."))
                if entry.is_dir(follow_symlinks=False):
                    if relative not in allowed_dirs:
                        raise ValueError(tr("Unexpected files were found in the model folder."))
                    walk(entry.path, relative + "/")
                elif not entry.is_file(follow_symlinks=False) or relative not in allowed_files:
                    raise ValueError(tr("Unexpected files were found in the model folder."))
    walk(target)


class Engine:
    def __init__(self):
        self.process = None
        self.folder = None
        self.port = None
        self.version = None
        self._children = {}

    def track_children(self):
        if not self.process or self.process.poll() is not None:
            return
        try:
            children = psutil.Process(self.process.pid).children(recursive=True)
            self._children.update((child.pid, child) for child in children)
        except psutil.NoSuchProcess:
            pass

    def close(self):
        proc = self.process
        children = dict(self._children)
        if proc and proc.poll() is None:
            try:
                current = psutil.Process(proc.pid).children(recursive=True)
                children.update((child.pid, child) for child in current)
            except psutil.NoSuchProcess:
                pass
        errors = []
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except (ProcessLookupError, OSError) as exc:
                if not isinstance(exc, ProcessLookupError):
                    errors.append(str(exc))
        for child in children.values():
            try:
                child.terminate()
            except psutil.NoSuchProcess:
                pass
            except psutil.Error as exc:
                errors.append(str(exc))
        if proc:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                    proc.wait(timeout=3)
                except ProcessLookupError:
                    pass
                except (OSError, subprocess.TimeoutExpired) as exc:
                    errors.append(str(exc))
        _, alive = psutil.wait_procs(list(children.values()), timeout=5)
        for child in alive:
            try:
                child.kill()
            except psutil.NoSuchProcess:
                pass
            except psutil.Error as exc:
                errors.append(str(exc))
        _, alive = psutil.wait_procs(alive, timeout=3)
        self._children = {child.pid: child for child in alive}
        if proc and proc.poll() is None:
            errors.append(tr("Ollama is still running."))
        else:
            self.process = None
        if alive:
            errors.append(tr("Some Ollama child processes are still running."))
        if errors:
            raise RuntimeError("\n".join(errors))
        self.folder = None
        self.port = None
        self.version = None

    def connect(self, folder, mode, report, allow_download=True):
        if mode == "external":
            self.close()
            if not existing():
                raise RuntimeError(tr('Local service on port 11434 is unavailable. Start it or select the app-managed service.'))
            self.port = 11434
        elif not self.process or self.process.poll() is not None or self.folder != folder:
            self.close()
            exe = executable(folder, report, allow_download)
            self.folder = folder
            with socket.socket() as sock:
                sock.bind(("127.0.0.1",0))
                self.port = sock.getsockname()[1]
            address = f"127.0.0.1:{self.port}"
            home = folder / "OllamaHome"
            home.mkdir(exist_ok=True)
            env = dict(os.environ, OLLAMA_HOST=address, OLLAMA_MODELS=str(folder/"OllamaModels"),
                       OLLAMA_NO_CLOUD="1", USERPROFILE=str(home))
            report(tr('Starting the local Ollama service…'))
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
                raise RuntimeError(tr('Service failed to start. See {0}', folder / 'Ollama.log'))
        self.version = api(self.port,"version",timeout=60)["version"]
        self.track_children()
        report(tr('Connected to Ollama {0}', self.version))

    def tags(self, local_only=True):
        return {m["name"]:m["digest"] for m in api(self.port,"tags")["models"]
                if not local_only or not m.get("remote_host") and not m.get("remote_model")}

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

    def download(self, model, folder, mode, progress, stop):
        job = json.dumps(model.key)
        manifest = json.dumps(asdict(model))
        with model_lock(folder):
            with closing(database(folder)) as db, db:
                db.execute("INSERT OR REPLACE INTO jobs VALUES (?,?,?)",(job,mode,manifest))
            directory = catalog.download(model,folder,progress,stop)
            with closing(database(folder)) as db, db:
                db.execute("INSERT OR REPLACE INTO bundles VALUES (?,?,?,?,?)",
                           (*model.key,model.kind,directory.name))
                db.execute("INSERT OR REPLACE INTO manifests VALUES (?,?,?,?)",(*model.key,manifest))
                db.execute("DELETE FROM jobs WHERE job=? AND mode=?",(job,mode))
            return directory

    def remove_download(self, model, folder):
        with model_lock(folder):
            key = model.key
            with closing(database(folder)) as db:
                row = db.execute("SELECT directory FROM bundles WHERE repo=? AND revision=? AND name=?",
                                 key).fetchone()
            if not row:
                return
            expected = catalog.bundle_directory_name(key)
            if row[0] != expected:
                raise ValueError(tr("Unsafe model folder."))
            target = folder / expected
            try:
                target.lstat()
            except FileNotFoundError:
                clear_download_records(folder, key)
                return
            root = folder.resolve(strict=True)
            if target.resolve(strict=True).parent != root:
                raise ValueError(tr("Unsafe model folder."))
            check_bundle_tree(target, model)
            staged = folder / (".removing-" + uuid.uuid4().hex)
            target.rename(staged)
            try:
                shutil.rmtree(staged)
            except Exception:
                try:
                    staged.rename(target)
                except OSError as restore_error:
                    raise RuntimeError(tr("Files could not be restored. Check {0} and {1}",
                                          staged, target)) from restore_error
                raise
            clear_download_records(folder, key)

    def deploy(self, model, folder, mode, report):
        with model_lock(folder):
            directory = downloaded(folder).get(model.key)
            if not directory or model.files_only or not model.parts:
                raise ValueError(tr("Download this GGUF version before deploying it."))
            for part in model.parts:
                path = directory / Path(part["rfilename"]).name
                if not path.is_file() or catalog.file_digest(path,part) != part["lfs"]["sha256"]:
                    raise ValueError(tr("Model files have changed. Download this version again."))
            return self._import_model(model,directory,folder,mode,report)

    def _import_model(self, model, directory, folder, mode, report):
        self.connect(folder,mode,report)
        tags = self.tags()
        record = installed(folder,mode).get(model.key)
        if record and record[1] and tags.get(record[0]) == record[1]:
            name,digest = record[:2]
        else:
            name = record[0] if record else "modisle-" + directory.name + "-" + uuid.uuid4().hex[:8] + ":latest"
            files = {}
            for part in model.parts:
                filename = Path(part["rfilename"]).name
                report(tr('Importing ') + filename)
                files[filename] = "sha256:" + part["lfs"]["sha256"]
                self.push(directory/filename,files[filename])
            result = api(self.port,"create",dict(model=name,files=files,stream=False))
            if result.get("status") != "success":
                raise RuntimeError(tr('Ollama did not confirm the import.'))
            digest = self.tags()[name]
        with closing(database(folder)) as db, db:
            db.execute("INSERT OR REPLACE INTO models VALUES (?,?,?,?,?,?,?,datetime('now','localtime'))",
                       (*model.key,mode,name,digest,self.version))
        return directory

    def remove_deployment(self, folder, mode, key, report):
        with model_lock(folder):
            record = installed(folder, mode).get(key)
            if not record or not record[1]:
                return
            name, digest = record[:2]
            self.connect(folder, mode, report, allow_download=False)
            tags = self.tags(local_only=False)
            current = tags.get(name)
            if current is not None and current != digest:
                raise RuntimeError(tr("The installed model has changed."))
            if current is not None:
                delete_ollama_model(self.port, name)
            if name in self.tags(local_only=False):
                raise RuntimeError(tr("Ollama did not confirm deletion."))
            with closing(database(folder)) as db, db:
                db.execute("""UPDATE models SET digest='',version=?,checked=datetime('now','localtime')
                    WHERE repo=? AND revision=? AND variant=? AND mode=? AND name=? AND digest=?""",
                           (self.version, *key, mode, name, digest))

    def reply(self, name, digest, messages, request=None, num_ctx=4096):
        request = request or ReplyRequest()
        request.check()
        self.track_children()
        if self.tags().get(name) != digest:
            raise RuntimeError(tr('The installed model changed. Set it up again in the library.'))
        request.check()
        body = dict(model=name, messages=messages, stream=False,
                    options=dict(num_ctx=num_ctx, num_predict=1024, temperature=0), keep_alive="2m")
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=600)
        try:
            conn.connect()
            request.attach(conn.sock)
            request.check()
            conn.request("POST", "/api/chat", json.dumps(body), {"Content-Type": "application/json"})
            while not select.select([conn.sock], [], [], .25)[0]:
                request.check()
            conn.sock.settimeout(30)
            response = conn.getresponse()
            raw = response.read()
            request.check()
            result = json.loads(raw)
            if response.status >= 400 or result.get("error"):
                raise RuntimeError(result.get("error", response.reason))
            answer = result.get("message", {}).get("content", "").strip()
            if not answer or not result.get("done") or result.get("done_reason") == "length":
                raise RuntimeError(tr('The model did not return a complete reply.'))
            request.check()
            return answer
        except (OSError, http.client.HTTPException, ValueError):
            request.check()
            raise
        finally:
            request.detach()
            conn.close()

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
import socket
import sqlite3
import subprocess
import tempfile
import time
import uuid
import zipfile

import psutil
import catalog


from localize import ROOT

HERE = ROOT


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


def saved_variants(folder):
    if not database_path(folder).is_file():
        return {}
    paths = downloaded(folder)
    with closing(database(folder)) as db:
        rows = db.execute("SELECT manifest FROM manifests").fetchall()
        bundles = db.execute("SELECT repo,revision,name,kind FROM bundles").fetchall()
    variants = [catalog.Variant(**json.loads(row[0])) for row in rows]
    result = {v.key:v for v in variants if v.key in paths}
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
    report(tr('Finding the official Ollama runtime…'))
    with catalog.remote("https://api.github.com/repos/ollama/ollama/releases/latest") as reply:
        release = json.load(reply)
    asset = next((a for a in release["assets"] if a["name"] == "ollama-windows-amd64.zip"), None)
    if not asset or not (asset.get("digest") or "").startswith("sha256:"):
        raise RuntimeError(tr('Missing official runtime or checksum.'))
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        archive = Path(temp) / "runtime.zip"
        digest = hashlib.sha256()
        with catalog.remote(asset["browser_download_url"], 60) as reply, archive.open("wb") as f:
            while chunk := reply.read(4*1024**2):
                f.write(chunk)
                digest.update(chunk)
                report(tr('Downloading Ollama · {0:.0%}', f.tell() / asset['size']))
        if archive.stat().st_size != asset["size"] or "sha256:"+digest.hexdigest() != asset["digest"]:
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
                raise RuntimeError(tr('Local service on port 11434 is unavailable. Start it or select the app-managed service.'))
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
        report(tr('Connected to Ollama {0}', self.version))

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
        if record and tags.get(record[0]) == record[1]:
            name,digest = record[:2]
        else:
            name = "modisle-" + directory.name + "-" + uuid.uuid4().hex[:8] + ":latest"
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

    def reply(self,name,digest,messages):
        if self.tags().get(name) != digest:
            raise RuntimeError(tr('The installed model changed. Set it up again in the library.'))
        result = api(self.port,"chat",dict(model=name,messages=messages,stream=False,
            options=dict(num_ctx=4096,num_predict=1024,temperature=0),keep_alive="2m"))
        answer = result.get("message",{}).get("content","").strip()
        if not answer or not result.get("done") or result.get("done_reason")=="length":
            raise RuntimeError(tr('The model did not return a complete reply.'))
        return answer

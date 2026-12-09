"""Opt-in installed-build integration test. Never opens the normal data folder."""
from localize import tr
import os
from pathlib import Path
import sys
import threading
import traceback

from PySide6.QtWidgets import QApplication, QWidget
import catalog
import engine


def loopback_only(event, args):
    if event == "socket.connect" and args[1][0] != "127.0.0.1":
        raise OSError("Offline test")


def run(Chat, offline):
    folder = Path(os.environ["LOCALAPPDATA"]) / "Archetypes-Acceptance"
    folder.mkdir(exist_ok=True)
    os.environ["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    os.environ["LOCALAPPDATA"] = str(folder)
    engine.HERE = folder / "isolated"
    if offline:
        sys.addaudithook(loopback_only)
        os.environ.update(HTTP_PROXY="http://127.0.0.1:1", HTTPS_PROXY="http://127.0.0.1:1",
                          NO_PROXY="127.0.0.1,localhost")
    name = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
    size = 491400032
    digest = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
    model = catalog.Variant("Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        "9217f5db79a29953eb74d5343926648285ec7e67",name,
        [dict(rfilename=name,size=size,lfs=dict(sha256=digest))],size,"")
    app = QApplication([])
    owner = QWidget()
    owner.folder, owner.mode, owner.engine = folder,"managed",engine.Engine()
    owner.pending = {}
    with (folder/("offline.log" if offline else "deploy.log")).open("w",encoding="utf8") as log:
        owner.report = lambda line: print(line,file=log,flush=True)
        try:
            if not offline:
                owner.engine.download(model,folder,"managed",lambda _:None,threading.Event())
                owner.engine.deploy(model,folder,"managed",owner.report)
            owner.records = engine.installed(folder,"managed")
            chat = Chat(owner,model.key)
            owner.work = lambda kind,generate: chat.finish(generate(),None)
            if offline:
                if len(chat.messages)<2:
                    raise RuntimeError("Missing saved conversation")
                prompt = tr('What was the code word? Reply with just the code word.')
            else:
                chat.new_session()
                prompt = tr('Remember the code word dolphin. Repeat the code word.')
            before = len(chat.messages)
            chat.input.setText(prompt)
            chat.submit()
            if len(chat.messages)!=before+2 or tr('dolphin') not in chat.messages[-1]["content"]:
                raise RuntimeError("Unexpected reply")
            owner.report("PASS "+owner.engine.version+" "+chat.messages[-1]["content"])
            return 0
        except Exception:
            traceback.print_exc(file=log)
            return 1
        finally:
            owner.engine.close()

import hashlib
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/archetypes"))
import catalog
import engine


class ModelActionsTest(unittest.TestCase):
    def test_download_restart_deploy_without_generation(self):
        content = b"model fixture"
        sha = hashlib.sha256(content).hexdigest()
        part = dict(rfilename="chat.gguf", size=len(content), lfs=dict(sha256=sha))
        model = catalog.Variant("test/repo","revision","chat.gguf",[part],len(content),"")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            runtime = engine.Engine()
            with self.assertRaises(ValueError), patch.object(catalog,"remote",side_effect=AssertionError):
                runtime.deploy(model,folder,"managed",lambda _:None)
            directory = folder / hashlib.sha256(repr(model.key).encode()).hexdigest()[:20]
            directory.mkdir()
            (directory/"chat.gguf").write_bytes(content)
            with patch.object(runtime,"connect",side_effect=AssertionError), patch.object(runtime,"reply",side_effect=AssertionError):
                runtime.download(model,folder,"managed",lambda n:None,threading.Event())
            self.assertEqual(engine.installed(folder,"managed"),{})
            saved = engine.saved_variants(folder)[model.key]
            runtime = engine.Engine()
            with patch.object(catalog,"download",side_effect=AssertionError), patch.object(runtime,"connect"), patch.object(runtime,"reply",side_effect=AssertionError), patch.object(runtime,"push"), patch.object(engine,"api",return_value={"status":"success"}), patch.object(engine.uuid,"uuid4") as uuid:
                runtime.version = "test"
                uuid.return_value.hex = "12345678"
                name = "modisle-"+directory.name+"-12345678:latest"
                with patch.object(runtime,"tags",side_effect=[{},{name:"digest"}]):
                    runtime.deploy(saved,folder,"managed",lambda _:None)
            self.assertEqual(engine.installed(folder,"managed")[model.key][:2],(name,"digest"))
            (directory/"chat.gguf").write_bytes(b"changed")
            with self.assertRaises(ValueError), patch.object(runtime,"connect",side_effect=AssertionError):
                runtime.deploy(saved,folder,"managed",lambda _:None)

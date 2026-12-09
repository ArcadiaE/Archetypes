import json
import os
import runpy
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

import sys
SOURCE = Path(__file__).resolve().parents[1] / "src/archetypes"
sys.path.insert(0, str(SOURCE))
import engine
from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox, QWidget


class HistoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])
        cls.Chat = runpy.run_path(str(SOURCE / "desktop.py"))["Chat"]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.owner = o = QWidget()
        self.key = ("repo", "revision", "file")
        o.folder = Path(tmp.name)
        o.records = {self.key: ("one", "digest")}
        o.pending = {}
        o.engine = Mock()
        o.engine.reply.return_value = "Test reply"
        o.mode, o.report = "managed", Mock()
        with closing(engine.database(o.folder)) as db, db:
            db.executemany("INSERT INTO turns VALUES (?,?,?,?,?)", [
                (1,"two","legacy-x","Old story","Incomplete"),
                (2,"two","private","Another model","whale"),
                (3,"one","a","First question","Blue whale"),
                (4,"one","a","Follow-up question","50%")])
            db.execute("INSERT INTO imported VALUES ('legacy-x',1,1,0)")
        self.chat = self.Chat(o,self.key)

    def test_search_and_rename(self):
        w = self.chat
        w.input.setText("Draft")
        for query, count in [("whale",1),("Follow-up",1),("%",1),("_",0),("Old story",1)]:
            w.filter.setText(query)
            QTest.qWait(250)
            self.assertEqual(w.history.topLevelItemCount(),count)
            self.assertEqual(w.session,"a")
        w.history.setCurrentItem(w.history.topLevelItem(0))
        self.assertEqual(w.messages,[])
        w.filter.clear()
        w.refresh_history()
        w.history.setCurrentItem(w.history.topLevelItem(0))
        self.assertEqual(w.input.text(),"Draft")
        with patch.object(QInputDialog,"getText",return_value=("  Travel  ",True)):
            w.rename.click()
        self.assertEqual(self.Chat(self.owner,self.key).title,"Travel")
        self.assertEqual(engine.sessions(self.owner.folder,"one","Travel"),[("a","Travel")])
        with self.assertRaises(ValueError):
            engine.rename_session(self.owner.folder,"a"," ")

    def test_delete(self):
        w = self.chat
        def confirm(remove):
            box = QApplication.activeModalWidget()
            action = next(b for b in box.buttons() if box.buttonRole(b)==QMessageBox.DestructiveRole)
            (action if remove else box.defaultButton()).click()
        for remove, count in [(False,2),(True,1),(True,0)]:
            QTimer.singleShot(0,lambda: confirm(remove))
            w.delete.click()
            self.assertEqual(w.history.topLevelItemCount(),count)
        self.assertFalse(self.Chat(self.owner,self.key).delete.isEnabled())
        with closing(engine.database(self.owner.folder)) as db:
            self.assertEqual(db.execute("SELECT session FROM turns").fetchall(),[("private",)])
            self.assertEqual(db.execute("SELECT * FROM imported").fetchall(),[])

    def test_backup(self):
        folder = self.owner.folder
        path = folder/"backup.modisle"
        engine.rename_session(folder,"a","Travel")
        self.assertEqual(engine.backup_chats(folder,self.key,"one",path),2)
        with self.assertRaises(FileExistsError):
            engine.backup_chats(folder,self.key,"one",path)
        self.assertNotIn("Another model",path.read_text(encoding="utf-8"))
        engine.rename_session(folder,"a","New title")
        engine.delete_session(folder,"legacy-x")
        self.assertEqual(engine.restore_chats(folder,self.key,"one",path),(1,1))
        self.assertEqual(engine.restore_chats(folder,self.key,"one",path),(0,2))
        self.assertIn(("a","New title"),engine.sessions(folder,"one",""))
        restored = folder/"other"
        restored.mkdir()
        self.assertEqual(engine.restore_chats(restored,self.key,"reinstalled",path),(2,0))
        self.assertEqual(engine.sessions(restored,"reinstalled","")[0],("a","Travel"))
        with closing(engine.database(restored)) as db:
            self.assertEqual(db.execute("SELECT original_id,complete FROM imported").fetchall(),[(1,0)])

    def test_previous_brand_data(self):
        folder = self.owner.folder
        engine.database_path(folder).rename(folder / "LocalAI.sqlite3")
        self.assertIn(("a","First question"),engine.sessions(folder,"one",""))
        path = folder/"saved.localai"
        engine.backup_chats(folder,self.key,"one",path)
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["format"],"ModIsle-1")
        data["format"] = "LocalAI-1"
        path.write_text(json.dumps(data),encoding="utf-8")
        restored = folder/"restored"
        restored.mkdir()
        self.assertEqual(engine.restore_chats(restored,self.key,"one",path),(2,0))
        self.assertTrue((restored/"ModIsle.sqlite3").is_file())

    def test_invalid_backup(self):
        folder = self.owner.folder
        path = folder/"backup.modisle"
        engine.backup_chats(folder,self.key,"one",path)
        with self.assertRaises(ValueError):
            engine.restore_chats(folder,("other",),"one",path)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["rows"][-1].pop()
        path.write_text(json.dumps(data),encoding="utf-8")
        engine.delete_session(folder,"legacy-x")
        with self.assertRaises(ValueError):
            engine.restore_chats(folder,self.key,"one",path)
        self.assertEqual(engine.sessions(folder,"one",""),[("a","First question")])

    def test_send(self):
        w = self.chat
        self.owner.work = lambda name, generate: w.finish(generate(),None)
        w.new.click()
        w.input.setText("New question")
        w.submit()
        self.assertEqual(w.title,"New question")
        self.assertTrue(w.rename.isEnabled())
        w.input.setText("Next question")
        w.submit()
        self.assertEqual(len(w.messages),4)
        self.assertEqual(self.Chat(self.owner,self.key).messages,w.messages)

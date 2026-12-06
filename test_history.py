import json
import os
import runpy
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

import engine
from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox, QWidget


class HistoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])
        cls.Chat = runpy.run_path(str(Path(__file__).with_name("app.pyw")))["Chat"]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.owner = o = QWidget()
        self.key = ("repo", "revision", "file")
        o.folder = Path(tmp.name)
        o.records = {self.key: ("one", "digest")}
        o.pending = {}
        o.engine = Mock()
        o.engine.reply.return_value = "测试回复"
        o.mode, o.report = "managed", Mock()
        with closing(engine.database(o.folder)) as db, db:
            db.executemany("INSERT INTO turns VALUES (?,?,?,?,?)", [
                (1,"two","legacy-x","往事","未完成"),
                (2,"two","private","另一模型","鲸"),
                (3,"one","a","第一问","蓝鲸"),
                (4,"one","a","后续问题","50%")])
            db.execute("INSERT INTO imported VALUES ('legacy-x',1,1,0)")
        self.chat = self.Chat(o,self.key)

    def test_search_and_rename(self):
        w = self.chat
        w.input.setText("草稿")
        for query, count in [("鲸",1),("后续",1),("%",1),("_",0),("往事",1)]:
            w.filter.setText(query)
            QTest.qWait(250)
            self.assertEqual(w.history.topLevelItemCount(),count)
            self.assertEqual(w.session,"a")
        w.history.setCurrentItem(w.history.topLevelItem(0))
        self.assertEqual(w.messages,[])
        w.filter.clear()
        w.refresh_history()
        w.history.setCurrentItem(w.history.topLevelItem(0))
        self.assertEqual(w.input.text(),"草稿")
        with patch.object(QInputDialog,"getText",return_value=("  旅行  ",True)):
            w.rename.click()
        self.assertEqual(self.Chat(self.owner,self.key).title,"旅行")
        self.assertEqual(engine.sessions(self.owner.folder,"one","旅行"),[("a","旅行")])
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
        path = folder/"backup.localai"
        engine.rename_session(folder,"a","旅行")
        self.assertEqual(engine.backup_chats(folder,self.key,"one",path),2)
        with self.assertRaises(FileExistsError):
            engine.backup_chats(folder,self.key,"one",path)
        self.assertNotIn("另一模型",path.read_text(encoding="utf-8"))
        engine.rename_session(folder,"a","新标题")
        engine.delete_session(folder,"legacy-x")
        self.assertEqual(engine.restore_chats(folder,self.key,"one",path),(1,1))
        self.assertEqual(engine.restore_chats(folder,self.key,"one",path),(0,2))
        self.assertIn(("a","新标题"),engine.sessions(folder,"one",""))
        restored = folder/"other"
        restored.mkdir()
        self.assertEqual(engine.restore_chats(restored,self.key,"reinstalled",path),(2,0))
        self.assertEqual(engine.sessions(restored,"reinstalled","")[0],("a","旅行"))
        with closing(engine.database(restored)) as db:
            self.assertEqual(db.execute("SELECT original_id,complete FROM imported").fetchall(),[(1,0)])

    def test_invalid_backup(self):
        folder = self.owner.folder
        path = folder/"backup.localai"
        engine.backup_chats(folder,self.key,"one",path)
        with self.assertRaises(ValueError):
            engine.restore_chats(folder,("other",),"one",path)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["rows"][-1].pop()
        path.write_text(json.dumps(data),encoding="utf-8")
        engine.delete_session(folder,"legacy-x")
        with self.assertRaises(ValueError):
            engine.restore_chats(folder,self.key,"one",path)
        self.assertEqual(engine.sessions(folder,"one",""),[("a","第一问")])

    def test_send(self):
        w = self.chat
        self.owner.work = lambda name, generate: w.finish(generate(),None)
        w.new.click()
        w.input.setText("新问题")
        w.submit()
        self.assertEqual(w.title,"新问题")
        self.assertTrue(w.rename.isEnabled())
        w.input.setText("追问")
        w.submit()
        self.assertEqual(len(w.messages),4)
        self.assertEqual(self.Chat(self.owner,self.key).messages,w.messages)

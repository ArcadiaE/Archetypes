import discovery
import updates
import time
import localize
from html import escape
from localize import tr
import os
import platform
import queue
import sys
import threading
import uuid
from contextlib import closing
from pathlib import Path

from PySide6.QtCore import Qt, QSettings, QTimer, QUrl
from PySide6.QtGui import QColor, QIcon, QIntValidator, QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QTextEdit,
    QInputDialog, QLabel, QLineEdit, QMenu, QMessageBox, QProgressBar, QPushButton, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget, QTabBar,
)
import catalog
import engine

STYLE = """
QWidget {font:14px 'Microsoft YaHei UI'; color:#173c40;}
#window,QDialog,QMessageBox,QInputDialog {background:#f1f5f2;}
#side {background:#153d41; border-radius:18px;}
#side QLabel {color:#d8e8e2;}
#side QLabel#sub {color:#b9d1c9;}
#side QLabel#metric {color:#b5f1ce;font-weight:600;}
#side QLabel#title {color:white;}
QLabel#title {font-size:29px;font-weight:700;}
QLabel#sub {font-size:13px;color:#496668;}
QLabel#metric {font-size:17px;color:#146c59;font-weight:600;}
#detail,#filters {background:#ffffff;border:1px solid #cdded5;border-radius:14px;}
QPushButton,QLineEdit,QComboBox {border:1px solid #bed2c9;background:white;border-radius:8px;padding:7px 10px;}
QComboBox QAbstractItemView {background:white;color:#163d3c;selection-background-color:#cae9da;}
QPushButton:hover {background:#e2f1e6;border-color:#77aa97;}
QPushButton#primary {background:#116354;color:white;border:1px solid #116354;font-weight:600;}
QPushButton#primary:hover {background:#0b5248;}
QPushButton:disabled,QPushButton#primary:disabled {background:#edf1ee;color:#7c928c;border-color:#d6e0da;}
#side QPushButton,#side QLineEdit,#side QComboBox {background:#255056;color:#fff;border-color:#48706d;}
#side QPushButton:hover {background:#32665e;}
QTabBar::tab {background:transparent;color:#577473;border-bottom:3px solid transparent;padding:8px 19px;}
QTabBar::tab:selected {color:#0d634f;border-bottom-color:#13836d;font-weight:600;}
QTreeWidget,QTextEdit {background:white;alternate-background-color:#f5faf6;border:1px solid #cdded5;border-radius:12px;outline:none;}
QTreeWidget::item {height:41px;border-bottom:1px solid #e5ede7;padding-left:6px;}
QTreeWidget::item:selected {background:#d3ebdf;color:#143e33;}
QHeaderView::section {background:#e5eee7;color:#3f605a;font-size:12px;border:none;padding:9px;}
QTextEdit {font-size:16px;padding:14px;selection-background-color:#b7deca;}
QProgressBar {background:#d9e6df;border:none;border-radius:4px;text-align:center;}
QProgressBar::chunk {background:#59b297;border-radius:4px;}
QToolTip {background:#153d41;color:white;border:0;padding:4px;}
"""



MODEL_TASKS = {"download", "deploy", "reply", "remove_files", "remove_deployment"}


def label(layout, text="", kind="sub"):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setObjectName(kind)
    widget.setWordWrap(True)
    layout.addWidget(widget)
    return widget


def button(layout, title, action, primary=False):
    widget = QPushButton(title)
    if primary:
        widget.setObjectName("primary")
    widget.clicked.connect(action)
    layout.addWidget(widget)
    return widget


class Chat(QDialog):
    def __init__(self, owner, key):
        super().__init__(owner)
        self.owner = owner
        self.key = key
        self.name, self.digest = owner.records[key][:2]
        self.setWindowTitle(tr('Archetypes · Chat'))
        self.resize(1040,680)
        root = QHBoxLayout(self)
        panel = QFrame()
        panel.setObjectName("side")
        panel.setFixedWidth(260)
        root.addWidget(panel)
        side = QVBoxLayout(panel)
        self.new = button(side,tr('New chat'),self.new_session,True)
        label(side,tr('History for this model and imported chats'))
        self.filter = QLineEdit()
        self.filter.setPlaceholderText(tr('Search titles and messages'))
        self.filter.setClearButtonEnabled(True)
        side.addWidget(self.filter)
        self.count = label(side)
        self.history = QTreeWidget()
        self.history.setHeaderHidden(True)
        self.history.setRootIsDecorated(False)
        side.addWidget(self.history,1)
        self.migrate = button(side,tr('Import old chats'),self.import_sessions)
        tools = QHBoxLayout()
        side.addLayout(tools)
        button(tools,tr('Back up'),self.backup)
        button(tools,tr('Restore'),self.recover)
        layout = QVBoxLayout()
        root.addLayout(layout,1)
        layout.setContentsMargins(22,20,22,20)
        label(layout,key[0],"metric")
        label(layout,localize.display_version(key[2]))
        row = QHBoxLayout()
        layout.addLayout(row)
        self.heading = label(row,tr('New chat'),"")
        self.heading.setMinimumWidth(120)
        row.setStretch(0,1)
        self.rename = button(row,tr('Rename'),self.rename_current)
        self.delete = button(row,tr('Delete'),self.delete_current)
        self.log = QTextEdit()
        self.log.document().setDocumentMargin(16)
        self.log.setReadOnly(True)
        layout.addWidget(self.log,1)
        details = QHBoxLayout()
        self.info = label(details,"")
        details.setStretch(0,1)
        self.context = QComboBox()
        self.context.setEditable(True)
        self.context.setInsertPolicy(QComboBox.NoInsert)
        self.context.lineEdit().setValidator(QIntValidator(1024,262144,self.context))
        self.context.setMinimumWidth(110)
        saved_context = int(owner.settings.value("contextTokens",4096))
        self.context_options = self.recommend_contexts(saved_context)
        for value in self.context_options:
            self.context.addItem(str(value))
        self.context.setCurrentText(str(saved_context))
        self.context.setAccessibleName(tr("Context length"))
        self.context.setToolTip(tr("Suggested context lengths use the model size and available memory. You can also enter a custom value."))
        self.context.currentTextChanged.connect(self.change_context)
        details.addWidget(self.context)
        layout.addLayout(details)
        self.context_info()
        bar = QHBoxLayout()
        layout.addLayout(bar)
        self.input = QLineEdit()
        self.input.setPlaceholderText(tr('Type a message and press Enter'))
        self.input.returnPressed.connect(self.submit)
        bar.addWidget(self.input,1)
        self.send = button(bar,tr('Send'),self.submit,True)
        self.stop_button = button(bar,tr('Stop generating'),self.stop_generation)
        self.stop_button.hide()
        self.request = None
        self.pending_turn = None
        self.close_after_reply = False
        self.controls = (self.send,self.input,panel,self.rename,self.delete,self.context)
        for action in self.findChildren(QPushButton):
            action.setAutoDefault(False)
        self.drafts = {}
        self.blank = uuid.uuid4().hex
        self.session = None
        self.history.currentItemChanged.connect(self.select_session)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.refresh_history)
        self.filter.textChanged.connect(lambda: self.timer.start(180))
        self.load_sessions()

    def recommend_contexts(self,saved):
        model = self.owner.shelf.get(self.key) or self.owner.models.get(self.key)
        weight = model.size/catalog.GIB if model and model.size else None
        ram,vram,_ = self.owner.resources
        memory = vram if vram is not None else ram
        candidates = [1024,2048,4096,8192,16384,32768,65536,131072,262144]
        if not memory or not weight:
            suggested = [2048,4096,8192]
        else:
            budget = memory-weight*1.15-2
            block = max(.25,weight*.125)
            fitting = [value for value in candidates if block*value/4096 <= budget]
            suggested = fitting[-3:]
        self.suggested_text = " / ".join(f"{value:,}" for value in suggested) if suggested else tr("Custom")
        return list(dict.fromkeys([*suggested,saved,1024,2048,4096]))

    def context_value(self):
        try:
            value = int(self.context.currentText())
            return value if 1024 <= value <= 262144 else None
        except ValueError:
            return None

    def context_info(self,prefix=""):
        value = self.context_value() or 4096
        self.info.setText(prefix+tr('Local inference · {0}-token context · Suggested: {1} · Custom values allowed',
                                    f"{value:,}",self.suggested_text))

    def change_context(self):
        value = self.context_value()
        if value is None:
            return
        self.owner.settings.setValue("contextTokens",value)
        if not self.request:
            self.context_info()

    def backup(self):
        path,_ = QFileDialog.getSaveFileName(self,
            tr('Back up these chats to a new, unencrypted file'),
            tr('Chat-')+uuid.uuid4().hex[:8]+".archetypes",tr('Chat backups (*.archetypes)'),
            options=QFileDialog.DontConfirmOverwrite)
        if not path:
            return
        if not path.lower().endswith(".archetypes"):
            path += ".archetypes"
        try:
            count = engine.backup_chats(self.owner.folder,self.key,self.name,Path(path))
        except FileExistsError:
            QMessageBox.warning(self,tr('Backup not saved'),tr('That file exists. Choose a new name.'))
        except (OSError,ValueError,engine.sqlite3.Error) as exc:
            QMessageBox.warning(self,tr('Backup failed'),str(exc))
        else:
            self.info.setText(tr('Backed up {0} chats. Store the unencrypted file safely.', count))

    def recover(self):
        path,_ = QFileDialog.getOpenFileName(self,tr('Restore missing chats and skip existing ones'),
                                             "",tr('Chat backups (*.archetypes *.modisle *.localai)'))
        if not path:
            return
        try:
            added,skipped = engine.restore_chats(self.owner.folder,self.key,self.name,Path(path))
        except (OSError,ValueError,RecursionError,engine.sqlite3.Error) as exc:
            QMessageBox.warning(self,tr('Restore failed'),str(exc))
            return
        if added:
            self.load_sessions()
        self.info.setText(tr('Restored {0} chats. Skipped {1} existing chats.', added, skipped))

    def import_sessions(self):
        default = engine.HERE.parent / "Data" / "ChatHistory.sqlite3"
        path,_ = QFileDialog.getOpenFileName(self,tr('Select the previous chat database'),str(default),"SQLite (*.sqlite3 *.db)")
        if not path:
            return
        try:
            count = engine.import_history(self.owner.folder,Path(path))
        except (OSError,engine.sqlite3.Error,ValueError) as exc:
            QMessageBox.warning(self,tr('Import failed'),str(exc))
            return
        if count:
            self.load_sessions()
        self.info.setText(tr('Added {0} turns. The original is read-only. Replies use the model shown above.', count))

    def refresh_history(self):
        self.timer.stop()
        query = self.filter.text().strip()
        rows = engine.sessions(self.owner.folder,self.name,query)
        self.history.blockSignals(True)
        self.history.clear()
        for session,title in rows:
            prefix = tr('Imported · ') if session.startswith("legacy-") else ""
            item = QTreeWidgetItem(self.history,[prefix+title])
            item.setData(0,Qt.UserRole,(session,title))
            if session == self.session:
                self.history.setCurrentItem(item)
        self.history.blockSignals(False)
        self.count.setText(tr('{0} chats', len(rows)) if rows else
                           (tr('No chats match your search') if query else tr('No chat history yet')))

    def load_sessions(self):
        self.filter.clear()
        self.refresh_history()
        item = self.history.currentItem() or self.history.topLevelItem(0)
        if item:
            self.history.blockSignals(True)
            self.history.setCurrentItem(item)
            self.history.blockSignals(False)
            self.select_session(item)
        else:
            self.new_session()

    def new_session(self):
        self.history.blockSignals(True)
        self.history.setCurrentItem(None)
        self.history.blockSignals(False)
        self.select_session(None)

    def select_session(self,item):
        if self.session:
            self.drafts[self.session] = self.input.text()
        self.session,self.title = item.data(0,Qt.UserRole) if item else (self.blank,tr('New chat'))
        self.heading.setText(item.text(0) if item else self.title)
        self.input.setText(self.drafts.get(self.session,""))
        self.rename.setEnabled(bool(item))
        self.delete.setEnabled(bool(item))
        self.context_info()
        self.restore()

    def rename_current(self):
        title,ok = QInputDialog.getText(self,tr('Rename chat'),tr('Chat name'),text=self.title)
        if ok:
            try:
                engine.rename_session(self.owner.folder,self.session,title)
            except (ValueError,engine.sqlite3.Error) as exc:
                QMessageBox.warning(self,tr('Could not rename chat'),str(exc))
                return
            self.load_sessions()

    def delete_current(self):
        box = QMessageBox(self)
        box.setWindowTitle(tr('Delete chat'))
        box.setTextFormat(Qt.PlainText)
        box.setText(tr('Delete "{0}" and all its messages? This cannot be undone.', self.title))
        if self.session.startswith("legacy-"):
            box.setInformativeText(tr('This shared chat will disappear for every model. You can import the original records again.'))
        remove = box.addButton(tr('Delete'),QMessageBox.DestructiveRole)
        cancel = box.addButton(tr('Cancel'),QMessageBox.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        if box.clickedButton() != remove:
            return
        try:
            engine.delete_session(self.owner.folder,self.session)
        except engine.sqlite3.Error as exc:
            QMessageBox.warning(self,tr('Could not delete chat'),str(exc))
            return
        self.drafts.pop(self.session,None)
        self.session = None
        self.load_sessions()

    def append_message(self, role, text, user=False):
        color = "#eaf6ef" if user else "#f0f3f8"
        sender = escape(role)
        body = escape(text).replace("\n","<br>")
        self.log.append(f'<table width="100%" cellpadding="11" cellspacing="0"><tr><td bgcolor="{color}">'
                        f'<b style="color:#35635d">{sender}</b><br>{body}</td></tr></table><br>')

    def restore(self):
        self.messages = []
        self.log.clear()
        with closing(engine.database(self.owner.folder)) as db:
            for question,answer,model,complete in db.execute(
                    """SELECT t.question,t.answer,t.model,COALESCE(i.complete,1)
                    FROM turns t LEFT JOIN imported i ON i.turn=t.id
                    WHERE t.session=? ORDER BY t.id""",(self.session,)):
                if complete:
                    self.messages.extend([dict(role="user",content=question),dict(role="assistant",content=answer)])
                title = tr('Model') if model==self.name else model
                note = "" if complete else tr(' [Incomplete reply, excluded from context]')
                self.append_message(tr('You'),question,True)
                self.append_message(title,answer+note)
        self.input.setFocus()

    def submit(self):
        prompt = self.input.text().strip()
        if not prompt or "reply" in self.owner.pending:
            return
        num_ctx = self.context_value()
        if num_ctx is None:
            self.info.setText(tr("Enter a context length from 1,024 to 262,144 tokens."))
            return
        request = self.request = engine.ReplyRequest()
        self.pending_turn = (self.owner.folder,self.session,self.name,prompt)
        for widget in self.controls:
            widget.setEnabled(False)
        self.stop_button.show()
        self.stop_button.setEnabled(True)
        self.info.setText(tr('Writing a reply…'))
        self.append_message(tr('You'),prompt,True)
        messages = [*self.messages,dict(role="user",content=prompt)]
        def generate():
            request.check()
            self.owner.engine.connect(self.owner.folder,self.owner.mode,self.owner.report)
            request.check()
            return self.owner.engine.reply(self.name,self.digest,messages,request,num_ctx=num_ctx)
        self.owner.work("reply",generate)

    def stop_generation(self):
        if self.request is None:
            return
        self.stop_button.setEnabled(False)
        self.info.setText(tr("Stopping generation…"))
        self.request.cancel()

    def finish(self,answer,error):
        cancelled = bool(self.request and self.request.cancelled.is_set())
        if cancelled:
            error = tr("Generation stopped. Your message was kept.")
        elif not error and self.pending_turn:
            folder,session,model,prompt = self.pending_turn
            try:
                with closing(engine.database(folder)) as db, db:
                    db.execute("INSERT INTO turns(model,session,question,answer) VALUES (?,?,?,?)",
                               (model,session,prompt,answer))
            except (OSError,engine.sqlite3.Error) as exc:
                error = str(exc)
        self.stop_button.hide()
        self.request = None
        self.pending_turn = None
        for widget in self.controls:
            widget.setEnabled(True)
        if not error:
            if self.session == self.blank:
                self.blank = uuid.uuid4().hex
            self.input.clear()
            self.load_sessions()
        else:
            self.rename.setEnabled(self.session != self.blank)
            self.delete.setEnabled(self.session != self.blank)
            self.restore()
        if error:
            self.info.setText(error)
        else:
            self.context_info(tr("Saved · "))
        if self.close_after_reply:
            self.close_after_reply = False
            self.reject()

    def reject(self):
        if "reply" in self.owner.pending:
            self.close_after_reply = True
            self.stop_generation()
        else:
            super().reject()


class Window(QWidget):
    def __init__(self, query=""):
        super().__init__()
        self.setObjectName("window")
        self.resize(1240, 830)
        self.setMinimumSize(930, 665)
        if getattr(sys,"frozen",False):
            base = Path(os.environ["LOCALAPPDATA"])
            home = base / "Archetypes"
            legacy = next((base / name for name in ("ModIsle", "LocalAI-App")
                           if (base / name / "settings.ini").is_file() or (base / name / "Data").is_dir()), base / "LocalAI-App")
            self.settings = QSettings(str(home / "settings.ini"), QSettings.IniFormat)
            if not self.settings.contains("brandVersion"):
                previous = QSettings(str(legacy / "settings.ini"), QSettings.IniFormat)
                for key in previous.allKeys():
                    if not self.settings.contains(key):
                        self.settings.setValue(key,previous.value(key))
                if not self.settings.contains("folder") and (legacy / "Data").is_dir():
                    self.settings.setValue("folder",str(legacy / "Data"))
                self.settings.setValue("brandVersion",1)
                self.settings.sync()
            default = home / "Data"
        else:
            self.settings = QSettings("Archetypes", "Desktop")
            if not self.settings.contains("brandVersion"):
                previous = QSettings("ModIsle", "Desktop")
                if not previous.allKeys():
                    previous = QSettings("LocalAI", "Desktop")
                for key in previous.allKeys():
                    if not self.settings.contains(key):
                        self.settings.setValue(key,previous.value(key))
                self.settings.setValue("brandVersion",1)
            default = localize.ROOT / "Downloads"
        default_language = "zh-CN" if localize.QLocale.system().name().startswith("zh") else "en"
        localize.set_language(self.settings.value("language", default_language))
        QApplication.instance().setApplicationDisplayName(tr("Archetypes"))
        self.setWindowTitle(tr("Archetypes · Model library"))
        self.folder = Path(self.settings.value("folder", str(default)))
        self.events = queue.Queue()
        self.pending = {}
        self.models = {}
        self.resources = (None, None, None)
        self.selected = None
        self.next_url = None
        self.requested_page = ()
        self.retry_page = ()
        self.saw_repos = False
        self.page_loaded = False
        self.errors = []
        self.saved = None
        self.engine = engine.Engine()
        self.records = {}
        self.shelf = {}
        self.bundles = {}
        self.mode = self.settings.value("mode","managed")
        root = QHBoxLayout(self)
        root.setContentsMargins(18, 18, 22, 18)
        root.setSpacing(24)
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(244)
        root.addWidget(side)
        left = QVBoxLayout(side)
        left.setContentsMargins(18,20,18,20)
        brand = QHBoxLayout()
        left.addLayout(brand)
        mark = QLabel()
        mark.setPixmap(QIcon(str(localize.ROOT/"resources/app.ico")).pixmap(44,44))
        brand.addWidget(mark)
        label(brand,tr("Archetypes"),"title")
        brand.addStretch()
        label(left,tr("This computer"))
        self.language_box = QComboBox()
        self.language_box.addItem("English", "en")
        self.language_box.addItem(localize.CHINESE["Simplified Chinese"], "zh-CN")
        self.language_box.setAccessibleName(tr("Language"))
        self.language_box.setCurrentIndex(int(localize.language == "zh-CN"))
        self.language_box.currentIndexChanged.connect(self.change_language)
        left.addWidget(self.language_box)
        left.addSpacing(6)
        label(left,tr('Processor'))
        self.cpu = label(left,tr('Checking…'),"")
        label(left,tr('Available / total memory'))
        self.ram = label(left,"","metric")
        left.addSpacing(10)
        label(left,tr('Graphics card'))
        self.gpu = QComboBox()
        left.addWidget(self.gpu)
        self.gpu.currentIndexChanged.connect(self.update_gpu)
        self.driver = label(left)
        self.vram = label(left,"","metric")
        label(left,tr('Ollama service'))
        self.service = QComboBox()
        self.service.addItem(tr('App-managed service'),"managed")
        self.service.addItem(tr('Existing service · 11434'),"external")
        self.service.setCurrentIndex(int(self.mode=="external"))
        self.service.currentIndexChanged.connect(self.switch_service)
        left.addWidget(self.service)
        self.service_info = label(left)
        self.local = button(left,tr('Installed models and chats'),self.open_local)
        self.bundle_button = button(left,tr("Downloaded model files"),self.open_bundle)
        left.addStretch()
        label(left,tr('Model storage'))
        self.path = QLineEdit()
        self.path.setReadOnly(True)
        left.addWidget(self.path)
        self.disk = label(left,"","metric")
        self.change = button(left,tr('Choose folder'),self.choose_folder)
        button(left,tr('Check again'),self.detect)
        right = QVBoxLayout()
        root.addLayout(right,1)
        right.setSpacing(12)
        label(right,tr('Model library'),"title")
        self.update_box = QWidget()
        update_row = QHBoxLayout(self.update_box)
        update_row.setContentsMargins(0, 0, 0, 0)
        self.update_label = label(update_row)
        button(update_row, tr("Open download page"), self.open_update)
        button(update_row, tr("Remind me later"), self.update_box.hide)
        button(update_row, tr("Skip this version"), self.skip_update)
        right.addWidget(self.update_box)
        self.update_box.hide()
        self.update_tag = None
        self.tabs = QTabBar()
        self.tabs.setDrawBase(False)
        self.tabs.addTab(tr("Explore models"))
        self.tabs.addTab(tr("My downloads"))
        right.addWidget(self.tabs)
        self.filter_card = QFrame()
        self.filter_card.setObjectName("filters")
        right.addWidget(self.filter_card)
        filter_layout = QVBoxLayout(self.filter_card)
        filter_layout.setContentsMargins(15,12,15,12)
        filters = QHBoxLayout()
        filter_layout.addLayout(filters)
        label(filters,tr("Type"))
        self.kind = QComboBox()
        self.kind.addItem(tr("All types"), "all")
        for key, text in discovery.LABELS.items():
            self.kind.addItem(tr(text), key)
        self.kind.setCurrentIndex(max(0,self.kind.findData(self.settings.value("catalogKind","all"))))
        filters.addWidget(self.kind,1)
        label(filters,tr("Publisher"))
        self.publisher = QComboBox()
        self.publisher.setEditable(True)
        self.publisher.setInsertPolicy(QComboBox.NoInsert)
        self.publisher.addItem(tr("All publishers"), "")
        for publisher in discovery.PUBLISHERS:
            self.publisher.addItem(tr("Qwen (Alibaba)") if publisher == "Qwen" else publisher,publisher)
        previous = self.settings.value("catalogPublisher","")
        index = self.publisher.findData(previous)
        if index >= 0:
            self.publisher.setCurrentIndex(index)
        else:
            self.publisher.setEditText(previous)
        filters.addWidget(self.publisher,2)
        self.kind.activated.connect(self.search)
        self.publisher.activated.connect(self.search)
        self.publisher.lineEdit().returnPressed.connect(self.search)
        search = QHBoxLayout()
        filter_layout.addLayout(search)
        self.input = QLineEdit()
        self.input.setPlaceholderText(tr('Search models or publishers'))
        self.input.setText(query)
        self.input.setClearButtonEnabled(True)
        self.input.returnPressed.connect(self.search)
        search.addWidget(self.input,1)
        button(search,tr('Search'),self.search,True)
        self.more = button(search,tr('Load more'),self.load)
        self.info = label(right)
        self.details_button = button(right, tr("View error details"), self.catalog_details)
        self.details_button.hide()
        self.list = QTreeWidget()
        self.list.setRootIsDecorated(False)
        self.list.setUniformRowHeights(True)
        self.list.setAlternatingRowColors(True)
        self.list.setHeaderLabels([tr('Publisher / model'),tr('Type'),tr('Variant'),tr('File size'),tr('Device fit')])
        self.list.header().setStretchLastSection(False)
        self.list.header().setSectionResizeMode(0,QHeaderView.Stretch)
        for i,w in enumerate((70,105,90,138),1):
            self.list.setColumnWidth(i,w)
        self.list.currentItemChanged.connect(self.show_detail)
        right.addWidget(self.list,1)
        frame = QFrame()
        frame.setObjectName("detail")
        right.addWidget(frame)
        panel = QVBoxLayout(frame)
        panel.setContentsMargins(16,14,16,14)
        self.name = label(panel,tr('Select a version for details'),"metric")
        self.reason = label(panel)
        actions = QHBoxLayout()
        panel.addLayout(actions)
        self.files = button(actions,tr('Files and requirements'),self.show_files)
        self.manage = QPushButton(tr("Manage"))
        self.manage_menu = QMenu(self.manage)
        self.remove_files_action = self.manage_menu.addAction(
            tr("Delete downloaded files"),lambda:self.remove_selected("remove_files"))
        self.remove_deploy_action = self.manage_menu.addAction(
            tr("Delete deployed model"),lambda:self.remove_selected("remove_deployment"))
        self.manage.setMenu(self.manage_menu)
        actions.addWidget(self.manage)
        actions.addStretch()
        self.chat_button = button(actions,tr('Start chat'),lambda:self.open_chat(self.selected.key),True)
        self.get = button(actions,tr('Download files'),self.start_download,True)
        self.setup = button(actions,tr('Deploy model'),self.start_deploy,True)
        self.progress = QProgressBar()
        self.progress.hide()
        right.addWidget(self.progress)
        row = QHBoxLayout()
        right.addLayout(row)
        self.status = label(row)
        row.setStretch(0,1)
        self.resume = button(row,tr('Unfinished downloads'),self.resume_job)
        self.cancel = button(row,tr('Pause download'),lambda:self.stop.set())
        self.cancel.hide()
        self.open = button(row,tr('Open folder'),lambda:os.startfile(self.saved))
        self.open.hide()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(100)
        self.tabs.currentChanged.connect(self.render)
        self.detect()
        self.search()
        QTimer.singleShot(0, self.check_update)

    def check_update(self):
        now = int(time.time())
        last = self.settings.value("updates/lastAttempt", 0, type=int)
        if "update" in self.pending or (last and now < last + 86400):
            return
        self.settings.setValue("updates/lastAttempt", now)
        self.settings.sync()
        self.work("update", updates.newer_release)

    def open_update(self):
        if self.update_tag:
            QDesktopServices.openUrl(QUrl(updates.RELEASE_PAGE + self.update_tag))

    def skip_update(self):
        self.settings.setValue("updates/skippedTag", self.update_tag)
        self.update_box.hide()

    def change_language(self):
        code = self.language_box.currentData()
        if code == localize.language:
            return
        if self.model_busy():
            self.language_box.blockSignals(True)
            self.language_box.setCurrentIndex(int(localize.language == "zh-CN"))
            self.language_box.blockSignals(False)
            QMessageBox.information(self,tr("Language change"),tr("Change the language after the current task finishes."))
            return
        if not self.close_engine():
            self.language_box.blockSignals(True)
            self.language_box.setCurrentIndex(int(localize.language == "zh-CN"))
            self.language_box.blockSignals(False)
            return
        self.settings.setValue("language",code)
        self.settings.sync()
        window = Window(query=self.input.text())
        window.setGeometry(self.geometry())
        QApplication.instance().main_window = window
        window.show()
        self.timer.stop()
        self.close()

    def work(self,kind,func,*args):
        token = self.pending[kind] = object()
        def run():
            try:
                self.events.put((kind,token,func(*args),None))
            except Exception as exc:
                self.events.put((kind,token,None,str(exc) or exc.__class__.__name__))
        threading.Thread(target=run,daemon=True).start()

    def model_busy(self):
        return bool(MODEL_TASKS.intersection(self.pending))

    def close_engine(self):
        try:
            self.engine.close()
            return True
        except RuntimeError as exc:
            QMessageBox.warning(self,tr("Ollama service"),str(exc))
            return False

    def poll(self):
        while not self.events.empty():
            kind,token,result,error = self.events.get()
            if kind == "progress":
                self.progress.setValue(result)
                continue
            if kind == "stage":
                self.cancel.hide()
                self.progress.hide()
                if "reply" in self.pending:
                    self.chat.info.setText(result+tr(' · Writing a reply…'))
                else:
                    self.status.setText(result)
                continue
            if self.pending.get(kind) is not token:
                continue
            del self.pending[kind]
            if kind == "page":
                if error:
                    self.errors = [(tr("Catalog request failed. See details."), error)]
                else:
                    models, self.errors, self.next_url, saw_repos = result
                    self.saw_repos |= saw_repos
                    self.models.update((m.key, m) for m in models)
                self.page_loaded = True
                self.retry_page = self.requested_page if self.errors else ()
                self.more.setText(tr("Retry") if self.retry_page else tr("Load more"))
                self.more.setEnabled(bool(self.retry_page or self.next_url))
                self.render()
            elif kind == "update":
                if not error and result and result != self.settings.value("updates/skippedTag", ""):
                    self.update_tag = result
                    self.update_label.setText(tr("Archetypes {0} is available.", result))
                    self.update_box.show()
            elif kind == "device":
                if error:
                    self.disk.setText(tr('Check failed · ')+error)
                else:
                    self.show_device(*result)
            elif kind == "probe":
                proc = self.engine.process
                running = proc and proc.poll() is None
                version = self.engine.version
                self.service_info.setText(
                    tr('Ollama {0} is running',version) if running and version else
                    tr('Local service running') if running else
                    tr('Found existing service {0}', result) if result else tr('No existing service found'))
            elif kind == "reply":
                self.chat.finish(result,error)
                self.work("probe",engine.existing)
            elif kind in ("download","deploy","remove_files","remove_deployment"):
                self.progress.hide()
                self.cancel.hide()
                self.change.setEnabled(True)
                self.service.setEnabled(True)
                self.saved = result if kind in ("download","deploy") else None
                self.open.setVisible(bool(self.saved))
                prefix = (tr('Files downloaded · ') if kind == 'download' else
                          tr('Deployed · ') if kind == 'deploy' else "")
                message = (tr("Downloaded files deleted.") if kind == "remove_files" else
                           tr("Deployed model removed.") if kind == "remove_deployment" else
                           prefix+localize.display_version(self.deploying.name))
                self.status.setText(error or message)
                if not error:
                    self.selected = self.deploying
                self.detect()

    def report(self,text):
        self.events.put(("stage",None,text,None))

    def switch_service(self):
        if self.model_busy() or not self.close_engine():
            self.service.blockSignals(True)
            self.service.setCurrentIndex(int(self.mode == "external"))
            self.service.blockSignals(False)
            return
        self.mode = self.service.currentData()
        self.settings.setValue("mode",self.mode)
        self.status.clear()
        self.detect()

    def open_bundle(self):
        choices = {f"{k[0]} · {localize.display_version(k[2])} · {k[1][:10]}": path for k,path in self.bundles.items()}
        if choices:
            title,ok = QInputDialog.getItem(self,tr("Downloaded model files"),tr("Choose a folder to open"),list(choices),0,False)
            if ok:
                os.startfile(choices[title])

    def open_local(self):
        from PySide6.QtWidgets import QInputDialog
        choices = {f"{k[0]} · {localize.display_version(k[2])} · {k[1][:10]}":k
                   for k,v in self.records.items() if v[1]}
        if choices:
            item,ok = QInputDialog.getItem(self,tr('Local chat'),tr('Select an installed model'),list(choices),0,False)
            if ok:
                self.open_chat(choices[item])

    def open_chat(self,key):
        if self.model_busy():
            return
        self.chat = Chat(self,key)
        self.chat.exec()
        self.chat.deleteLater()
        self.detect()

    def choose_folder(self):
        if self.model_busy():
            return
        path = QFileDialog.getExistingDirectory(self,tr('Select model storage folder'),str(self.folder))
        if path:
            if getattr(sys,"frozen",False) and Path(path).resolve().is_relative_to(Path(sys.executable).resolve().parent):
                QMessageBox.warning(self,tr('Choose another folder'),tr('Choose a data folder outside the application directory.'))
                return
            if not self.close_engine():
                return
            self.status.clear()
            self.open.hide()
            self.folder = Path(path)
            self.settings.setValue("folder",path)
            self.detect()

    def detect(self):
        self.jobs = []
        try:
            self.records = engine.installed(self.folder,self.mode)
            self.bundles = engine.downloaded(self.folder)
            self.shelf = engine.saved_variants(self.folder,self.mode)
            self.jobs = engine.unfinished(self.folder,self.mode)
        except (OSError,engine.sqlite3.Error) as exc:
            self.records = {}
            self.bundles = {}
            self.shelf = {}
            self.status.setText(tr('Could not read installed models · ')+str(exc))
        self.local.setEnabled(any(r[1] for r in self.records.values()) and not self.model_busy())
        self.bundle_button.setEnabled(bool(self.bundles))
        self.resume.setVisible(bool(self.jobs) and "download" not in self.pending)
        self.resume.setText(tr('Unfinished downloads ({0})', len(self.jobs)))
        self.work("probe",engine.existing)
        self.path.setText(str(self.folder))
        self.path.setToolTip(str(self.folder))
        self.disk.setText(tr('Checking…'))
        self.resources = (None,None,None)
        self.work("device",catalog.hardware,self.folder)
        self.render()

    def show_device(self,cpu,mem,cards,disk):
        self.cpu.setText(cpu)
        ram = mem.available/catalog.GIB
        self.ram.setText(f"{ram:.1f} / {mem.total/catalog.GIB:.1f} GiB")
        self.disk.setText(tr('Folder is read-only') if disk is None else tr('{0:.1f} GiB free', disk))
        self.resources = (ram,None,disk)
        last = self.gpu.currentText()
        self.gpu.blockSignals(True)
        self.gpu.clear()
        for card in cards:
            self.gpu.addItem(card[0].removeprefix("NVIDIA GeForce "),card)
        if not cards:
            self.gpu.addItem(tr('No NVIDIA GPU detected'))
        self.gpu.setCurrentIndex(max(0,self.gpu.findText(last)))
        self.gpu.blockSignals(False)
        self.update_gpu()

    def update_gpu(self):
        card = self.gpu.currentData()
        self.driver.setText(tr('Driver {0} · Available / total VRAM', card[1]) if card else tr('Using system memory to estimate fit'))
        self.vram.setText(f"{card[2]:.1f} / {card[3]:.1f} GiB" if card else tr('VRAM unknown'))
        self.resources = self.resources[0],card[2] if card else None,self.resources[2]
        self.render()

    def search(self):
        self.models.clear()
        self.errors.clear()
        self.requested_page = self.retry_page = ()
        self.saw_repos = self.page_loaded = False
        index = self.publisher.findText(self.publisher.currentText())
        publisher = self.publisher.itemData(index) if index >= 0 else self.publisher.currentText().strip()
        kind = self.kind.currentData()
        self.settings.setValue("catalogKind",kind)
        self.settings.setValue("catalogPublisher",publisher)
        self.next_url = catalog.page_url(self.input.text().strip(),kind,publisher)
        self.render()
        self.load()

    def load(self):
        self.more.setEnabled(False)
        self.info.setText(tr('Reading model versions and file lists…'))
        self.requested_page = tuple(self.retry_page or self.next_url or ())
        self.work("page", catalog.read_page, self.requested_page)

    def render(self):
        chosen = self.selected.key if self.selected else None
        self.list.blockSignals(True)
        self.list.clear()
        target = None
        local = self.tabs.currentIndex() == 1
        self.filter_card.setVisible(not local)
        entries = self.shelf if local else self.models
        ranked = [(v.assess(self.resources),v) for v in entries.values()]
        ranked.sort(key=lambda pair:(not self.passed(pair[1]),pair[0][0],pair[1].quant!="Q4_K_M",-(pair[1].size or 0)))
        for (rank,name,reason),model in ranked:
            size = catalog.file_size(model.size) if model.size and model.size>0 else tr('Unknown')
            state = tr('Deployed') if self.passed(model) else tr('Downloaded') if model.key in self.bundles else name
            version = localize.display_version(model.name if model.files_only else model.quant)
            item = QTreeWidgetItem(self.list,[model.repo,tr(discovery.LABELS[model.kind]),version,size,state])
            item.setData(0,Qt.UserRole,model)
            item.setToolTip(0,model.repo)
            item.setToolTip(2,localize.display_version(model.name))
            item.setToolTip(4,reason)
            item.setForeground(4,QColor(("#107053","#4d5992","#536c70","#94541b","#94541b")[rank]))
            if model.key==chosen:
                target=item
        self.list.blockSignals(False)
        if ranked:
            self.list.setCurrentItem(target or self.list.topLevelItem(0))
        else:
            self.show_detail(None)
        self.details_button.setVisible(not local and bool(self.errors))
        if local:
            self.info.setText(tr("{0} saved versions",len(ranked)) if ranked else tr("Downloaded files will appear here."))
        elif "page" in self.pending or not self.page_loaded:
            self.info.setText(tr("Reading model versions and file lists…"))
        else:
            lines = []
            if ranked:
                available = sum(a[0] == 0 for a, _ in ranked)
                lines.append(tr('{0} versions · {1} estimated to fit your GPU', len(ranked), available))
            if self.errors:
                lines.append(self.errors[0][0])
            elif not ranked:
                lines.append(tr("No supported versions on this page.") if self.saw_repos
                             else tr("No matching versions"))
            self.info.setText("\n".join(lines))

    def catalog_details(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("View error details"))
        layout = QVBoxLayout(dialog)
        view = QTextEdit()
        view.setReadOnly(True)
        text = "\n\n".join(summary + "\n" + raw for summary, raw in self.errors)
        view.setPlainText(text)
        layout.addWidget(view)
        row = QHBoxLayout()
        layout.addLayout(row)
        button(row, tr("Copy details"), lambda: QApplication.clipboard().setText(text))
        button(row, tr("Close"), dialog.accept)
        dialog.resize(560, 300)
        dialog.exec()

    def passed(self,model):
        return model.key in self.records and bool(self.records[model.key][3])

    def show_detail(self,item,*_):
        model = self.selected = item.data(0,Qt.UserRole) if item else None
        self.name.setText(localize.display_version(model.name) if model else tr('Select a version for details'))
        self.files.setEnabled(bool(model))
        self.get.setEnabled(False)
        passed = bool(model and self.passed(model))
        busy = self.model_busy()
        saved = bool(model and model.key in self.bundles)
        self.manage.setVisible(bool(model and (saved or passed)))
        self.manage.setEnabled(not busy)
        self.remove_files_action.setEnabled(saved and not busy)
        self.remove_deploy_action.setEnabled(passed and not busy)
        self.chat_button.setVisible(passed)
        self.chat_button.setEnabled(not busy)
        self.setup.setVisible(bool(model and not model.files_only))
        self.setup.setEnabled(saved and not busy and not passed)
        self.get.setText(tr("Download again") if saved else tr("Download files"))
        self.reason.clear()
        if model:
            _,_,reason = model.assess(self.resources)
            self.get.setEnabled(bool(model.size and model.parts and not model.issue) and not busy)
            if passed:
                reason = tr("Deployed · ")+self.records[model.key][3]+"\n"+reason
            self.reason.setText(reason)

    def show_files(self):
        v = self.selected
        box = QMessageBox(self)
        box.setWindowTitle(tr('Model files and device fit'))
        box.setTextFormat(Qt.PlainText)
        box.setText(tr('{0}\nRevision {1}\n{2} files\n\nShort-chat estimate: weights × 1.15 + 2 GiB. GPU recommendations also need 3 GiB of free system memory. Disk budget: two copies of the weights + 1 GiB.\nWithin each group, Q4_K_M comes first, then larger files. A test run verifies compatibility.', v.repo, v.revision, len(v.parts)))
        if v.files_only:
            box.setText(tr("Download verified model files for use with a compatible runtime.")+"\n"+v.repo+"\n"+v.revision)
        box.setDetailedText("\n".join(p["rfilename"]+"  "+catalog.file_size(p.get("size")) for p in v.parts))
        box.exec()

    def resume_job(self):
        from PySide6.QtWidgets import QInputDialog
        options = {f"{v.repo} · {localize.display_version(v.name)} · {v.revision[:10]}":v for v in self.jobs}
        title,ok = QInputDialog.getItem(self,tr('Resume setup'),tr('Select a task to resume'),list(options),0,False)
        if ok:
            model = options[title]
            self.models[model.key] = self.selected = model
            self.render()
            self.begin_task(model,"download")

    def start_download(self):
        model = self.selected
        if not self.get.isEnabled() or not model:
            return
        self.begin_task(model,"download")

    def start_deploy(self):
        if self.selected and self.setup.isEnabled():
            self.begin_task(self.selected,"deploy")

    def remove_selected(self,kind):
        model = self.selected
        if not model or self.model_busy():
            return
        files = kind == "remove_files"
        title = tr("Delete downloaded files") if files else tr("Delete deployed model")
        detail = (tr("The deployed model and chat history will be kept.") if files else
                  tr("Downloaded files and chat history will be kept."))
        extra = tr("You can download this version again.") if files else tr("Shared model data may still use disk space.")
        if not files and self.mode == "external":
            extra += "\n" + tr("Other applications using this service may be affected.")
        question = (tr("Delete downloaded files for {0}?",model.repo) if files else
                    tr("Remove {0} from the selected Ollama service?",model.repo))
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setTextFormat(Qt.PlainText)
        box.setText(question+"\n"+localize.display_version(model.name)+"\n\n"+detail+"\n"+extra)
        remove = box.addButton(tr('Delete'),QMessageBox.DestructiveRole)
        cancel = box.addButton(tr('Cancel'),QMessageBox.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        if box.clickedButton() != remove:
            return
        self.deploying = model
        self.local.setEnabled(False)
        self.service.setEnabled(False)
        self.chat_button.setEnabled(False)
        self.change.setEnabled(False)
        self.get.setEnabled(False)
        self.open.hide()
        self.setup.setEnabled(False)
        self.manage.setEnabled(False)
        self.status.setText(title+" · "+localize.display_version(model.name))
        if files:
            self.work(kind,self.engine.remove_download,model,self.folder)
        else:
            self.work(kind,self.engine.remove_deployment,self.folder,self.mode,model.key,self.report)

    def begin_task(self,model,task):
        if self.model_busy():
            return
        self.resume.hide()
        self.stop = threading.Event()
        self.deploying = model
        self.local.setEnabled(False)
        self.service.setEnabled(False)
        self.chat_button.setEnabled(False)
        self.change.setEnabled(False)
        self.get.setEnabled(False)
        self.open.hide()
        self.setup.setEnabled(False)
        self.manage.setEnabled(False)
        if task == "deploy":
            self.status.setText(tr("Deploying · ")+localize.display_version(model.name))
            self.work("deploy",self.engine.deploy,model,self.folder,self.mode,self.report)
            return
        self.cancel.show()
        self.progress.setValue(0)
        self.progress.show()
        self.status.setText(tr('Downloading and verifying · ')+localize.display_version(model.name))
        def progress(done):
            self.events.put(("progress",None,int(100*done/model.size),None))
        self.work("download",self.engine.download,model,self.folder,self.mode,progress,self.stop)

    def closeEvent(self,event):
        if self.model_busy():
            self.status.setText(tr('Pause the download or wait for setup and replies to finish.'))
            event.ignore()
        elif self.close_engine():
            event.accept()
        else:
            event.ignore()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(localize.ROOT / "resources/app.ico")))
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = Window()
    window.show()
    sys.exit(app.exec())

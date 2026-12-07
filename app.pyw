import os
import platform
import queue
import sys
import threading
import uuid
from contextlib import closing
from pathlib import Path

from PySide6.QtCore import Qt, QSettings, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QPlainTextEdit,
    QInputDialog, QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget,
)
import catalog
import engine

STYLE = """
QWidget {color:#e7ebf6; font:14px 'Microsoft YaHei UI';}
#window, QDialog, QMessageBox {background:#141925;}
QPlainTextEdit {background:#202738; border-radius:10px; padding:12px;font-size:16px;}
#side, #detail {background:#202738;border-radius:14px;}
QLabel#title {font-size:26px;font-weight:600;}
QLabel#sub {font-size:13px;color:#acbad3;}
QLabel#metric {font-size:18px;color:#99e4d4;}
QPushButton, QComboBox, QLineEdit {background:#2c364c;border:1px solid #394761;
 border-radius:8px;padding:8px 12px;}
QLineEdit {background:#202738;}
QPushButton:hover {background:#415071;}
QPushButton#primary {background:#b8aeff;color:#181b32;font-weight:600;}
QPushButton#primary:hover {background:#d0c9ff;}
QPushButton:disabled, QPushButton#primary:disabled {color:#8e99b0;background:#293246;}
QTreeWidget, QComboBox QAbstractItemView {background:#1b2231;border:none;outline:none;}
QTreeWidget::item {height:39px;border-bottom:1px solid #293449;padding-left:6px;}
QTreeWidget::item:selected {background:#403e68;color:white;}
QHeaderView::section {background:#2a3448;color:#c6d3ea;border:none;padding:9px;}
QProgressBar {background:#222c41;border:none;border-radius:5px;text-align:center;}
QProgressBar::chunk {background:#6556b2;border-radius:5px;}
QToolTip {background:#28334a;color:white;}
"""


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
        self.setWindowTitle("LocalAI · 本地对话")
        self.resize(1040,680)
        root = QHBoxLayout(self)
        panel = QFrame()
        panel.setObjectName("side")
        panel.setFixedWidth(260)
        root.addWidget(panel)
        side = QVBoxLayout(panel)
        self.new = button(side,"新对话",self.new_session,True)
        label(side,"历史记录 · 当前模型及导入的会话")
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("搜索标题、提问或回复")
        self.filter.setClearButtonEnabled(True)
        side.addWidget(self.filter)
        self.count = label(side)
        self.history = QTreeWidget()
        self.history.setHeaderHidden(True)
        self.history.setRootIsDecorated(False)
        side.addWidget(self.history,1)
        self.migrate = button(side,"导入旧会话",self.import_sessions)
        tools = QHBoxLayout()
        side.addLayout(tools)
        button(tools,"备份聊天",self.backup)
        button(tools,"恢复聊天",self.recover)
        layout = QVBoxLayout()
        root.addLayout(layout,1)
        layout.setContentsMargins(22,20,22,20)
        label(layout,key[0],"metric")
        label(layout,key[2])
        row = QHBoxLayout()
        layout.addLayout(row)
        self.heading = label(row,"新对话","")
        self.heading.setMinimumWidth(120)
        row.setStretch(0,1)
        self.rename = button(row,"重命名",self.rename_current)
        self.delete = button(row,"删除",self.delete_current)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        layout.addWidget(self.log,1)
        self.info = label(layout,"本机推理 · 上下文 4096 词元 · 长对话可能省略较早的消息")
        bar = QHBoxLayout()
        layout.addLayout(bar)
        self.input = QLineEdit()
        self.input.setPlaceholderText("输入消息，按 Enter 发送")
        self.input.returnPressed.connect(self.submit)
        bar.addWidget(self.input,1)
        self.send = button(bar,"发送",self.submit,True)
        self.controls = (self.send,self.input,panel,self.rename,self.delete)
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

    def backup(self):
        path,_ = QFileDialog.getSaveFileName(self,
            "备份当前模型及全部旧会话（明文，请选新文件）",
            "聊天-"+uuid.uuid4().hex[:8]+".localai","聊天备份 (*.localai)",
            options=QFileDialog.DontConfirmOverwrite)
        if not path:
            return
        if not path.lower().endswith(".localai"):
            path += ".localai"
        try:
            count = engine.backup_chats(self.owner.folder,self.key,self.name,Path(path))
        except FileExistsError:
            QMessageBox.warning(self,"备份未保存","文件已存在，请使用新名称")
        except (OSError,ValueError,engine.sqlite3.Error) as exc:
            QMessageBox.warning(self,"备份失败",str(exc))
        else:
            self.info.setText(f"已备份 {count} 个会话 · 文件未加密，请妥善保存")

    def recover(self):
        path,_ = QFileDialog.getOpenFileName(self,"恢复缺失的会话（跳过已有会话）",
                                             "","聊天备份 (*.localai)")
        if not path:
            return
        try:
            added,skipped = engine.restore_chats(self.owner.folder,self.key,self.name,Path(path))
        except (OSError,ValueError,RecursionError,engine.sqlite3.Error) as exc:
            QMessageBox.warning(self,"恢复失败",str(exc))
            return
        if added:
            self.load_sessions()
        self.info.setText(f"恢复 {added} 个会话 · 跳过 {skipped} 个已有会话")

    def import_sessions(self):
        default = engine.HERE.parent / "Data" / "ChatHistory.sqlite3"
        path,_ = QFileDialog.getOpenFileName(self,"选择旧控制台聊天库",str(default),"SQLite (*.sqlite3 *.db)")
        if not path:
            return
        try:
            count = engine.import_history(self.owner.folder,Path(path))
        except (OSError,engine.sqlite3.Error,ValueError) as exc:
            QMessageBox.warning(self,"导入失败",str(exc))
            return
        if count:
            self.load_sessions()
        self.info.setText(f"新增 {count} 轮记录 · 原库只读 · 续聊使用窗口顶部所示模型")

    def refresh_history(self):
        self.timer.stop()
        query = self.filter.text().strip()
        rows = engine.sessions(self.owner.folder,self.name,query)
        self.history.blockSignals(True)
        self.history.clear()
        for session,title in rows:
            prefix = "旧会话 · " if session.startswith("legacy-") else ""
            item = QTreeWidgetItem(self.history,[prefix+title])
            item.setData(0,Qt.UserRole,(session,title))
            if session == self.session:
                self.history.setCurrentItem(item)
        self.history.blockSignals(False)
        self.count.setText(f"{len(rows)} 个会话" if rows else
                           ("没有匹配的会话" if query else "暂无历史记录"))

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
        self.session,self.title = item.data(0,Qt.UserRole) if item else (self.blank,"新对话")
        self.heading.setText(item.text(0) if item else self.title)
        self.input.setText(self.drafts.get(self.session,""))
        self.rename.setEnabled(bool(item))
        self.delete.setEnabled(bool(item))
        self.info.setText("本机推理 · 上下文 4096 词元 · 长对话可能省略较早的消息")
        self.restore()

    def rename_current(self):
        title,ok = QInputDialog.getText(self,"重命名会话","会话名称",text=self.title)
        if ok:
            try:
                engine.rename_session(self.owner.folder,self.session,title)
            except (ValueError,engine.sqlite3.Error) as exc:
                QMessageBox.warning(self,"未能重命名",str(exc))
                return
            self.load_sessions()

    def delete_current(self):
        box = QMessageBox(self)
        box.setWindowTitle("删除会话")
        box.setTextFormat(Qt.PlainText)
        box.setText(f"删除“{self.title}”及全部聊天记录？此操作无法撤销。")
        if self.session.startswith("legacy-"):
            box.setInformativeText("各模型下的这条共享会话都会移除。旧库不受影响，重新导入可恢复旧库中的记录。")
        remove = box.addButton("删除",QMessageBox.DestructiveRole)
        cancel = box.addButton("取消",QMessageBox.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        if box.clickedButton() != remove:
            return
        try:
            engine.delete_session(self.owner.folder,self.session)
        except engine.sqlite3.Error as exc:
            QMessageBox.warning(self,"删除失败",str(exc))
            return
        self.drafts.pop(self.session,None)
        self.session = None
        self.load_sessions()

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
                title = "模型" if model==self.name else model
                note = "" if complete else "〔未完成，本轮不参与续聊〕"
                self.log.appendPlainText(f"你\n{question}\n\n{title}\n{answer}{note}\n")
        self.input.setFocus()

    def submit(self):
        prompt = self.input.text().strip()
        if not prompt or "reply" in self.owner.pending:
            return
        for widget in self.controls:
            widget.setEnabled(False)
        self.info.setText("正在生成回复…")
        self.log.appendPlainText("你\n"+prompt)
        messages = [*self.messages,dict(role="user",content=prompt)]
        def generate():
            self.owner.engine.connect(self.owner.folder,self.owner.mode,self.owner.report)
            answer = self.owner.engine.reply(self.name,self.digest,messages)
            with closing(engine.database(self.owner.folder)) as db, db:
                db.execute("INSERT INTO turns(model,session,question,answer) VALUES (?,?,?,?)",
                           (self.name,self.session,prompt,answer))
            return answer
        self.owner.work("reply",generate)

    def finish(self,answer,error):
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
        self.info.setText(error or "已保存 · 本机推理 · 上下文 4096 词元")

    def reject(self):
        if "reply" not in self.owner.pending:
            super().reject()


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("window")
        self.setWindowTitle("LocalAI · 模型下载")
        self.resize(1200, 770)
        self.setMinimumSize(930, 665)
        if getattr(sys,"frozen",False):
            home = Path(os.environ["LOCALAPPDATA"]) / "LocalAI-App"
            self.settings = QSettings(str(home / "settings.ini"), QSettings.IniFormat)
            default = home / "Data"
        else:
            self.settings = QSettings("LocalAI", "Desktop")
            default = Path(__file__).resolve().parent / "Downloads"
        self.folder = Path(self.settings.value("folder", str(default)))
        self.events = queue.Queue()
        self.pending = {}
        self.models = {}
        self.resources = (None, None, None)
        self.selected = None
        self.next_url = None
        self.errors = []
        self.saved = None
        self.engine = engine.Engine()
        self.records = {}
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
        label(left,"LocalAI","title")
        label(left,platform.platform().split("-SP")[0])
        left.addSpacing(16)
        label(left,"处理器")
        self.cpu = label(left,"检测中…","")
        label(left,"可用内存 / 总量")
        self.ram = label(left,"","metric")
        left.addSpacing(10)
        label(left,"显卡")
        self.gpu = QComboBox()
        left.addWidget(self.gpu)
        self.gpu.currentIndexChanged.connect(self.update_gpu)
        self.driver = label(left)
        self.vram = label(left,"","metric")
        label(left,"Ollama 服务")
        self.service = QComboBox()
        self.service.addItem("App 独立服务","managed")
        self.service.addItem("已有服务 · 11434","external")
        self.service.setCurrentIndex(int(self.mode=="external"))
        self.service.currentIndexChanged.connect(self.switch_service)
        left.addWidget(self.service)
        self.service_info = label(left)
        self.local = button(left,"已部署模型与会话",self.open_local)
        left.addStretch()
        label(left,"模型存储位置")
        self.path = QLineEdit()
        self.path.setReadOnly(True)
        left.addWidget(self.path)
        self.disk = label(left,"","metric")
        self.change = button(left,"选择目录",self.choose_folder)
        button(left,"重新检测",self.detect)
        right = QVBoxLayout()
        root.addLayout(right,1)
        right.setSpacing(12)
        label(right,"模型下载","title")
        label(right,"Hugging Face  /  GGUF 聊天模型     ·     部署完成后自动验证首次回复")
        search = QHBoxLayout()
        right.addLayout(search)
        self.input = QLineEdit()
        self.input.setPlaceholderText("搜索模型或发布者，留空浏览热门模型")
        self.input.setClearButtonEnabled(True)
        self.input.returnPressed.connect(self.search)
        search.addWidget(self.input,1)
        button(search,"搜索",self.search,True)
        self.more = button(search,"加载更多",self.load)
        self.info = label(right)
        self.list = QTreeWidget()
        self.list.setRootIsDecorated(False)
        self.list.setUniformRowHeights(True)
        self.list.setHeaderLabels(["发布者 / 模型","版本","下载量","本机估算"])
        self.list.header().setStretchLastSection(False)
        self.list.header().setSectionResizeMode(0,QHeaderView.Stretch)
        for i,w in enumerate((117,104,108),1):
            self.list.setColumnWidth(i,w)
        self.list.currentItemChanged.connect(self.show_detail)
        right.addWidget(self.list,1)
        frame = QFrame()
        frame.setObjectName("detail")
        right.addWidget(frame)
        panel = QVBoxLayout(frame)
        panel.setContentsMargins(16,14,16,14)
        self.name = label(panel,"选择版本查看详情","")
        self.reason = label(panel)
        actions = QHBoxLayout()
        panel.addLayout(actions)
        self.files = button(actions,"文件与依据",self.show_files)
        actions.addStretch()
        self.chat_button = button(actions,"开始聊天",lambda:self.open_chat(self.selected.key),True)
        self.get = button(actions,"下载并部署",self.start_download,True)
        self.progress = QProgressBar()
        self.progress.hide()
        right.addWidget(self.progress)
        row = QHBoxLayout()
        right.addLayout(row)
        self.status = label(row)
        row.setStretch(0,1)
        self.resume = button(row,"未完成任务",self.resume_job)
        self.cancel = button(row,"暂停下载",lambda:self.stop.set())
        self.cancel.hide()
        self.open = button(row,"打开目录",lambda:os.startfile(self.saved))
        self.open.hide()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(100)
        self.detect()
        self.search()

    def work(self,kind,func,*args):
        token = self.pending[kind] = object()
        def run():
            try:
                self.events.put((kind,token,func(*args),None))
            except Exception as exc:
                self.events.put((kind,token,None,str(exc)))
        threading.Thread(target=run,daemon=True).start()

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
                    self.chat.info.setText(result+" · 正在生成…")
                else:
                    self.status.setText(result)
                continue
            if self.pending.get(kind) is not token:
                continue
            del self.pending[kind]
            if kind == "page":
                if error:
                    self.info.setText("在线目录不可用 · 可通过左侧“已部署模型与会话”聊天")
                    self.info.setToolTip(error)
                else:
                    self.info.setToolTip("")
                    models,errors,self.next_url = result
                    self.errors.extend(errors)
                    self.models.update((m.key,m) for m in models)
                    self.render()
                self.more.setText("重试" if error else "加载更多")
                self.more.setEnabled(bool(self.next_url))
            elif kind == "device":
                if error:
                    self.disk.setText("检测失败 · "+error)
                else:
                    self.show_device(*result)
            elif kind == "probe":
                proc = self.engine.process
                self.service_info.setText("独立服务运行中" if proc and proc.poll() is None else
                    f"检测到已有服务 {result}" if result else "未检测到已有服务")
            elif kind == "reply":
                self.chat.finish(result,error)
                self.work("probe",engine.existing)
            elif kind == "download":
                self.progress.hide()
                self.cancel.hide()
                self.change.setEnabled(True)
                self.service.setEnabled(True)
                self.saved = result
                self.open.setVisible(bool(result))
                self.status.setText(error or "本机试跑通过 · "+self.deploying.name)
                if not error:
                    self.selected = self.deploying
                self.detect()

    def report(self,text):
        self.events.put(("stage",None,text,None))

    def switch_service(self):
        self.engine.close()
        self.mode = self.service.currentData()
        self.settings.setValue("mode",self.mode)
        self.status.clear()
        self.detect()

    def open_local(self):
        from PySide6.QtWidgets import QInputDialog
        choices = {f"{k[0]} · {k[2]} · {k[1][:10]}":k for k,v in self.records.items() if v[3]}
        if choices:
            item,ok = QInputDialog.getItem(self,"本地对话","选择已试跑的模型",list(choices),0,False)
            if ok:
                self.open_chat(choices[item])

    def open_chat(self,key):
        self.chat = Chat(self,key)
        self.chat.exec()
        self.chat.deleteLater()
        self.detect()

    def choose_folder(self):
        path = QFileDialog.getExistingDirectory(self,"选择模型存储目录",str(self.folder))
        if path:
            if getattr(sys,"frozen",False) and Path(path).resolve().is_relative_to(Path(sys.executable).resolve().parent):
                QMessageBox.warning(self,"请选择其他目录","请将模型和聊天记录保存在安装目录之外")
                return
            self.engine.close()
            self.status.clear()
            self.open.hide()
            self.folder = Path(path)
            self.settings.setValue("folder",path)
            self.detect()

    def detect(self):
        self.jobs = []
        try:
            self.records = engine.installed(self.folder,self.mode)
            self.jobs = engine.unfinished(self.folder,self.mode)
        except (OSError,engine.sqlite3.Error) as exc:
            self.records = {}
            self.status.setText("无法读取部署记录 · "+str(exc))
        self.local.setEnabled(any(r[3] for r in self.records.values()) and "download" not in self.pending)
        self.resume.setVisible(bool(self.jobs) and "download" not in self.pending)
        self.resume.setText(f"未完成任务 ({len(self.jobs)})")
        self.work("probe",engine.existing)
        self.path.setText(str(self.folder))
        self.path.setToolTip(str(self.folder))
        self.disk.setText("检测中…")
        self.resources = (None,None,None)
        self.work("device",catalog.hardware,self.folder)
        self.render()

    def show_device(self,cpu,mem,cards,disk):
        self.cpu.setText(cpu)
        ram = mem.available/catalog.GIB
        self.ram.setText(f"{ram:.1f} / {mem.total/catalog.GIB:.1f} GiB")
        self.disk.setText("目录不可写" if disk is None else f"可用 {disk:.1f} GiB")
        self.resources = (ram,None,disk)
        last = self.gpu.currentText()
        self.gpu.blockSignals(True)
        self.gpu.clear()
        for card in cards:
            self.gpu.addItem(card[0].removeprefix("NVIDIA GeForce "),card)
        if not cards:
            self.gpu.addItem("未读取 NVIDIA 显卡")
        self.gpu.setCurrentIndex(max(0,self.gpu.findText(last)))
        self.gpu.blockSignals(False)
        self.update_gpu()

    def update_gpu(self):
        card = self.gpu.currentData()
        self.driver.setText(f"驱动 {card[1]} · 可用显存 / 总量" if card else "按系统内存估算")
        self.vram.setText(f"{card[2]:.1f} / {card[3]:.1f} GiB" if card else "显存未知")
        self.resources = self.resources[0],card[2] if card else None,self.resources[2]
        self.render()

    def search(self):
        self.models.clear()
        self.errors.clear()
        self.next_url = catalog.page_url(self.input.text().strip())
        self.render()
        self.load()

    def load(self):
        self.more.setEnabled(False)
        self.info.setText("正在读取在线仓库和各版本的文件清单…")
        self.work("page",catalog.read_page,self.next_url)

    def render(self):
        chosen = self.selected.key if self.selected else None
        self.list.blockSignals(True)
        self.list.clear()
        target = None
        ranked = [(v.assess(self.resources),v) for v in self.models.values()]
        ranked.sort(key=lambda pair:(not self.passed(pair[1]),pair[0][0],pair[1].quant!="Q4_K_M",-(pair[1].size or 0)))
        for (rank,name,reason),model in ranked:
            size = catalog.file_size(model.size) if model.size and model.size>0 else "未知"
            item = QTreeWidgetItem(self.list,[model.repo,model.quant,size,"已试跑" if self.passed(model) else name])
            item.setData(0,Qt.UserRole,model)
            item.setToolTip(0,model.repo)
            item.setToolTip(1,model.name)
            item.setToolTip(3,reason)
            item.setForeground(3,QColor(("#85e2c4","#c7baff","#b6c1d4","#ffc48e","#ffc48e")[rank]))
            if model.key==chosen:
                target=item
        self.list.blockSignals(False)
        if ranked:
            self.list.setCurrentItem(target or self.list.topLevelItem(0))
        else:
            self.show_detail(None)
        if "page" not in self.pending:
            available=sum(a[0]==0 for a,_ in ranked)
            summary=f"{len(ranked)} 个版本 · {available} 个预计适合显卡运行" if ranked else "暂无匹配版本"
            if self.errors:
                summary+=f" · {len(self.errors)} 个仓库读取失败，可重新搜索"
            self.info.setText(summary)
            self.info.setToolTip("\n".join(self.errors))

    def passed(self,model):
        return model.key in self.records and bool(self.records[model.key][3])

    def show_detail(self,item,*_):
        model = self.selected = item.data(0,Qt.UserRole) if item else None
        self.name.setText(model.name if model else "选择版本查看详情")
        self.files.setEnabled(bool(model))
        self.get.setEnabled(False)
        passed = bool(model and self.passed(model))
        self.chat_button.setVisible(passed)
        self.chat_button.setEnabled("download" not in self.pending)
        self.get.setText("重新部署" if passed else "下载并部署")
        self.reason.clear()
        if model:
            rank,label,reason = model.assess(self.resources)
            self.get.setEnabled(rank in (0,1,3) and "download" not in self.pending)
            if passed:
                reason = "本机试跑通过 · "+self.records[model.key][3]+"\n"+reason
            self.reason.setText(reason)

    def show_files(self):
        v = self.selected
        box = QMessageBox(self)
        box.setWindowTitle("版本与推荐依据")
        box.setTextFormat(Qt.PlainText)
        box.setText(f"{v.repo}\n修订号 {v.revision}\n{len(v.parts)} 个文件\n\n"
                    "按短文本对话估算。运行预留权重大小 × 1.15 + 2 GiB。"
                    "显卡推荐还需至少 3 GiB 可用内存。磁盘预留两份权重加 1 GiB。\n"
                    "同档优先显示 Q4_K_M，再按大小降序。引擎兼容性与实际速度需试运行。")
        box.setDetailedText("\n".join(p["rfilename"]+"  "+catalog.file_size(p.get("size")) for p in v.parts))
        box.exec()

    def resume_job(self):
        from PySide6.QtWidgets import QInputDialog
        options = {f"{v.repo} · {v.name} · {v.revision[:10]}":v for v in self.jobs}
        title,ok = QInputDialog.getItem(self,"继续部署","选择要恢复的任务",list(options),0,False)
        if ok:
            model = options[title]
            self.models[model.key] = self.selected = model
            self.render()
            self.deploy(model)

    def start_download(self):
        model = self.selected
        if not self.get.isEnabled() or not model:
            return
        self.deploy(model)

    def deploy(self,model):
        if "download" in self.pending:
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
        self.cancel.show()
        self.progress.setValue(0)
        self.progress.show()
        self.status.setText("下载并校验 · "+model.name)
        def progress(done):
            self.events.put(("progress",None,int(100*done/model.size),None))
        self.work("download",self.engine.deploy,model,self.folder,self.mode,progress,self.stop,self.report)

    def closeEvent(self,event):
        if "download" in self.pending or "reply" in self.pending:
            self.status.setText("请先暂停下载，或等待当前部署与回复完成")
            event.ignore()
        else:
            self.engine.close()
            event.accept()


if __name__ == "__main__":
    if sys.argv[1:] in (["--test-deploy"], ["--test-offline"]):
        from acceptance import run
        sys.exit(run(Chat, sys.argv[1] == "--test-offline"))
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = Window()
    window.show()
    sys.exit(app.exec())

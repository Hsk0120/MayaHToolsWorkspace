"""AnimStash の窓(workspaceControl)。上にライブラリと検索、中に一覧、右にプレビューを置く。

workspaceControl・フォルダーを選ぶ画面は、mlibが持たない画面側の操作なので ``maya.cmds`` とQtを使う。
"""

import functools

import maya.cmds as cmds
import maya.OpenMayaUI as omui

from ..core import settings
from ..core.library import Library
from .browser import Browser
from .preview import PreviewPanel
from .qt import QtCore, QtWidgets, wrapInstance
from .saveDialog import SaveDialog

#: workspaceControlの名前。
CONTROL = "AnimStashWorkspaceControl"

#: 種類の絞り込みの選択肢(表示, 種類)。
KINDS = (("All", None), ("Poses", "pose"), ("Animations", "anim"), ("Selection Sets", "set"), ("Mirror Tables", "mirror"))

#: 作った窓の部品。
_window = {"widget": None}


class AnimStashWindow(QtWidgets.QWidget):
    """ライブラリの切り替え・検索・保存と、一覧・プレビューをまとめた部品。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._library = None

        self.libraries = QtWidgets.QComboBox()
        self.libraries.setMinimumWidth(140)
        self.libraries.setToolTip("Library (a folder you choose; local or shared).")
        self.libraries.activated.connect(self._choose_library)
        add = QtWidgets.QToolButton()
        add.setText("+")
        add.setToolTip("Add a library folder.")
        add.clicked.connect(self.addLibrary)
        remove = QtWidgets.QToolButton()
        remove.setText("-")
        remove.setToolTip("Remove the library from the list (the folder is kept).")
        remove.clicked.connect(self.removeLibrary)

        self.search = QtWidgets.QLineEdit()
        self.search.setPlaceholderText("Search name, tag, description")
        self.search.setClearButtonEnabled(True)
        self.kind = QtWidgets.QComboBox()
        for label, kind in KINDS:
            self.kind.addItem(label, kind)
        self.search.textChanged.connect(self._filter)
        self.kind.currentIndexChanged.connect(self._filter)

        self.save = QtWidgets.QToolButton()
        self.save.setText("Save")
        self.save.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        menu = QtWidgets.QMenu(self.save)
        for label, kind in (("Pose...", "pose"), ("Animation...", "anim"), ("Selection Set...", "set"), ("Mirror Table...", "mirror")):
            menu.addAction(label, functools.partial(self.saveItem, kind))
        self.save.setMenu(menu)
        folder = QtWidgets.QToolButton()
        folder.setText("New Folder")
        refresh = QtWidgets.QToolButton()
        refresh.setText("Refresh")

        self.browser = Browser()
        self.preview = PreviewPanel()
        self.status = QtWidgets.QLabel()
        folder.clicked.connect(self.browser.newFolder)
        refresh.clicked.connect(lambda: self.browser.refresh())
        self.browser.itemSelected.connect(lambda item: self.preview.setItem(item, self._library))
        self.browser.itemActivated.connect(lambda _item: self.preview.applyCurrent())
        self.browser.message.connect(self.status.setText)
        self.preview.message.connect(self.status.setText)

        top = QtWidgets.QHBoxLayout()
        for widget in (self.libraries, add, remove):
            top.addWidget(widget)
        top.addWidget(self.search, 1)
        for widget in (self.kind, self.save, folder, refresh):
            top.addWidget(widget)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        scroll.setWidget(self.preview)
        scroll.setMinimumWidth(240)
        split = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        split.addWidget(self.browser)
        split.addWidget(scroll)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 0)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addLayout(top)
        layout.addWidget(split, 1)
        layout.addWidget(self.status)
        self.reloadLibraries()

    def reloadLibraries(self):
        """登録したライブラリの一覧を読み直して、今使うライブラリを表示する。"""
        self.libraries.clear()
        for path in settings.libraries():
            self.libraries.addItem(Library(path).name, path)
            self.libraries.setItemData(self.libraries.count() - 1, path, QtCore.Qt.ToolTipRole)
        current = settings.currentLibrary()
        self._library = Library(current) if current else None
        if current:
            self.libraries.setCurrentIndex(self.libraries.findData(current))
        self.save.setEnabled(self._library is not None)
        self.browser.setLibrary(self._library)
        self.status.setText(str(self._library.root) if self._library else "Add a library folder with the + button.")

    def addLibrary(self):
        """フォルダーを選んで、ライブラリとして登録する。"""
        path = QtWidgets.QFileDialog.getExistingDirectory(self, "Choose a Library Folder")
        if path:
            settings.addLibrary(path)
            self.reloadLibraries()

    def removeLibrary(self):
        """今のライブラリの登録を外す(フォルダーは消さない)。"""
        if self._library is None:
            return
        answer = QtWidgets.QMessageBox.question(self, "AnimStash", f"Remove '{self._library.name}' from the list? The folder is kept.")
        if answer == QtWidgets.QMessageBox.Yes:
            settings.removeLibrary(self.libraries.currentData())
            self.reloadLibraries()

    def saveItem(self, kind):
        """保存の画面を開き、保存した項目を一覧で選ぶ。

        Args:
            kind (str): 種類(``"pose"``・``"anim"``・``"set"``・``"mirror"``)。
        """
        if self._library is None:
            return
        dialog = SaveDialog(self._library, self.browser.currentFolder(), kind, self)
        if dialog.exec_() and dialog.item is not None:
            self.browser.refreshItems(dialog.item)
            self.status.setText(f"Saved {dialog.item.kind}: {dialog.item.name}")

    def _choose_library(self, index):
        settings.setCurrentLibrary(self.libraries.itemData(index))
        self.reloadLibraries()

    def _filter(self, *_):
        self.browser.setFilter(self.search.text(), self.kind.currentData())


def _build():
    """workspaceControlの中に窓の部品を作る(uiScriptからも呼ぶ)。

    Returns:
        AnimStashWindow | None: 作った部品。workspaceControlが見つからなければNone。
    """
    pointer = omui.MQtUtil.findControl(CONTROL)
    if pointer is None:
        return None
    parent = wrapInstance(int(pointer), QtWidgets.QWidget)
    existing = parent.findChildren(AnimStashWindow)
    if existing:
        # workspaceControlの作成時にuiScriptが組み立て済みなら、二重に作らない。
        _window["widget"] = existing[0]
        return existing[0]
    layout = parent.layout()
    if layout is None:
        layout = QtWidgets.QVBoxLayout(parent)
    layout.setContentsMargins(0, 0, 0, 0)
    widget = AnimStashWindow(parent)
    layout.addWidget(widget)
    _window["widget"] = widget
    return widget


def show():
    """窓を表示する(最初は浮いた窓。Mayaの画面へドックできる)。

    Returns:
        str: workspaceControlの名前。
    """
    if cmds.workspaceControl(CONTROL, exists=True):
        cmds.deleteUI(CONTROL)
    cmds.workspaceControl(
        CONTROL,
        label="AnimStash",
        retain=False,
        floating=True,
        initialWidth=900,
        initialHeight=560,
        uiScript="import animStash.ui.window as _animStashWindow; _animStashWindow._build()",
    )
    _build()
    return CONTROL


def hide():
    """窓を閉じる。"""
    _window["widget"] = None
    if cmds.workspaceControl(CONTROL, exists=True):
        cmds.deleteUI(CONTROL)


def toggle():
    """窓の表示・非表示を切り替える。

    Returns:
        bool: 表示したらTrue。
    """
    if cmds.workspaceControl(CONTROL, exists=True) and cmds.workspaceControl(CONTROL, query=True, visible=True):
        hide()
        return False
    show()
    return True

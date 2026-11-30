"""左のフォルダーの木と、中央の項目の一覧(サムネイルの格子)。"""

import os

from ..core.item import Item
from .qt import QtCore, QtGui, QtWidgets

#: 一覧のサムネイルの大きさ。
ICON_SIZE = 96

#: 種類ごとの色と、画像が無いときに出す文字。
KIND_STYLES = {"pose": ("#4c8eda", "P"), "anim": ("#d9873c", "A"), "set": ("#58a55c", "S"), "mirror": ("#9a6fc4", "M")}

#: 項目を入れておくデータの役割。
ITEM_ROLE = QtCore.Qt.UserRole + 1


class Browser(QtWidgets.QSplitter):
    """フォルダーの木と項目の一覧。選んだ項目は ``itemSelected`` で知らせる。"""

    #: 選んだ項目が変わった(項目。選択が無ければNone)。
    itemSelected = QtCore.Signal(object)

    #: 項目をダブルクリックした(項目)。
    itemActivated = QtCore.Signal(object)

    #: 利用者に知らせる文(1行)。
    message = QtCore.Signal(str)

    def __init__(self, parent=None):
        super().__init__(QtCore.Qt.Horizontal, parent)
        self._library = None
        self._text = ""
        self._kind = None

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._folder_menu)
        self.tree.currentItemChanged.connect(lambda *_: self.refreshItems())

        self.grid = QtWidgets.QListWidget()
        self.grid.setViewMode(QtWidgets.QListView.IconMode)
        self.grid.setResizeMode(QtWidgets.QListView.Adjust)
        self.grid.setMovement(QtWidgets.QListView.Static)
        self.grid.setIconSize(QtCore.QSize(ICON_SIZE, ICON_SIZE))
        self.grid.setGridSize(QtCore.QSize(ICON_SIZE + 16, ICON_SIZE + 34))
        self.grid.setWordWrap(True)
        self.grid.setUniformItemSizes(True)
        self.grid.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.grid.customContextMenuRequested.connect(self._item_menu)
        self.grid.currentItemChanged.connect(lambda *_: self.itemSelected.emit(self.currentItem()))
        self.grid.itemDoubleClicked.connect(lambda entry: self.itemActivated.emit(entry.data(ITEM_ROLE)))

        self.addWidget(self.tree)
        self.addWidget(self.grid)
        self.setStretchFactor(0, 0)
        self.setStretchFactor(1, 1)
        self.setSizes([170, 420])

    def setLibrary(self, library):
        """表示するライブラリを変える。

        Args:
            library (Library | None): ライブラリ。Noneは空にする。
        """
        self._library = library
        self.refresh()

    def setFilter(self, text, kind):
        """検索の言葉と種類の絞り込みを変える。

        Args:
            text (str): 探す言葉。空は現在のフォルダーの項目だけを出す。
            kind (str | None): 種類。Noneは絞らない。
        """
        self._text, self._kind = text.strip(), kind
        self.refreshItems()

    def currentFolder(self):
        """木で選んでいるフォルダーの相対パスを返す。

        Returns:
            str: 根からの相対パス。根なら空。
        """
        current = self.tree.currentItem()
        return current.data(0, ITEM_ROLE) if current is not None else ""

    def currentItem(self):
        """一覧で選んでいる項目を返す。

        Returns:
            Item | None: 項目。選択が無ければNone。
        """
        current = self.grid.currentItem()
        return current.data(ITEM_ROLE) if current is not None else None

    def refresh(self, folder=None):
        """フォルダーの木と一覧を作り直す。

        Args:
            folder (str | None): 作り直したあとに選ぶフォルダー。Noneは今のフォルダー。
        """
        selected = self.currentFolder() if folder is None else folder
        self.tree.blockSignals(True)
        self.tree.clear()
        if self._library is not None:
            root = QtWidgets.QTreeWidgetItem([self._library.name])
            root.setData(0, ITEM_ROLE, "")
            self.tree.addTopLevelItem(root)
            nodes = {"": root}
            for relative in self._library.folders(recursive=True):
                parent, _, name = relative.rpartition("/")
                node = QtWidgets.QTreeWidgetItem([name])
                node.setData(0, ITEM_ROLE, relative)
                nodes[parent].addChild(node)
                nodes[relative] = node
            self.tree.expandAll()
            self.tree.setCurrentItem(nodes.get(selected, root))
        self.tree.blockSignals(False)
        self.refreshItems()

    def refreshItems(self, select=None):
        """項目の一覧を作り直す。

        Args:
            select (Item | None): 作り直したあとに選ぶ項目。Noneは今の項目。
        """
        wanted = select or self.currentItem()
        self.grid.blockSignals(True)
        self.grid.clear()
        chosen = None
        if self._library is not None:
            kinds = None if self._kind is None else [self._kind]
            if self._text:
                items = self._library.search(self._text, kinds=kinds, folder=self.currentFolder())
            else:
                items = [item for item in self._library.items(self.currentFolder()) if kinds is None or item.kind in kinds]
            for item in items:
                entry = QtWidgets.QListWidgetItem(itemIcon(item), item.name)
                entry.setData(ITEM_ROLE, item)
                entry.setToolTip(f"{item.name} ({item.kind})\n{item.path}")
                entry.setTextAlignment(QtCore.Qt.AlignHCenter | QtCore.Qt.AlignTop)
                self.grid.addItem(entry)
                if wanted is not None and item == wanted:
                    chosen = entry
        self.grid.blockSignals(False)
        if chosen is not None:
            self.grid.setCurrentItem(chosen)
        self.itemSelected.emit(self.currentItem())

    def newFolder(self):
        """今のフォルダーの下に、名前を聞いてフォルダーを作る。"""
        if self._library is None:
            return
        name, accepted = QtWidgets.QInputDialog.getText(self, "New Folder", "Folder name:")
        if not accepted or not name.strip():
            return
        parent = self.currentFolder()
        self._run(lambda: self.refresh(self._library.createFolder(f"{parent}/{name}" if parent else name)))

    def _folder_menu(self, position):
        if self._library is None:
            return
        folder = self.currentFolder()
        menu = QtWidgets.QMenu(self)
        menu.addAction("New Folder...", self.newFolder)
        if folder:
            menu.addAction("Rename...", lambda: self._rename_folder(folder))
            menu.addAction("Delete", lambda: self._delete(folder, f"folder '{folder}'"))
        menu.addAction("Show in Explorer", lambda: _reveal(self._library.folderPath(folder)))
        menu.exec_(self.tree.viewport().mapToGlobal(position))

    def _item_menu(self, position):
        item = self.currentItem()
        if item is None or self.grid.itemAt(position) is None:
            return
        menu = QtWidgets.QMenu(self)
        menu.addAction("Rename...", lambda: self._rename_item(item))
        menu.addAction("Delete", lambda: self._delete(item, f"'{item.name}'"))
        menu.addAction("Show in Explorer", lambda: _reveal(item.path))
        menu.exec_(self.grid.viewport().mapToGlobal(position))

    def _rename_folder(self, folder):
        name, accepted = QtWidgets.QInputDialog.getText(self, "Rename Folder", "New name:", text=folder.rpartition("/")[2])
        if accepted and name.strip():
            self._run(lambda: self.refresh(self._library.renameFolder(folder, name)))

    def _rename_item(self, item):
        name, accepted = QtWidgets.QInputDialog.getText(self, "Rename Item", "New name:", text=item.name)
        if accepted and name.strip():
            self._run(lambda: self.refreshItems(self._library.rename(item, name)))

    def _delete(self, target, label):
        answer = QtWidgets.QMessageBox.question(self, "Delete", f"Move {label} to the library's .trash folder?")
        if answer != QtWidgets.QMessageBox.Yes:
            return

        def run():
            self._library.delete(target)
            self.refresh("" if not isinstance(target, Item) else None)
            self.message.emit(f"Moved {label} to .trash")

        self._run(run)

    def _run(self, function):
        """処理を実行し、失敗したら利用者へ知らせる。"""
        try:
            function()
        except (OSError, ValueError, TypeError) as error:
            QtWidgets.QMessageBox.warning(self, "AnimStash", str(error))


def itemIcon(item, size=ICON_SIZE):
    """項目のアイコンを返す(サムネイルが無ければ、種類の色と文字の画像)。

    Args:
        item (Item): 項目。
        size (int): 画像の大きさ。

    Returns:
        QtGui.QIcon: アイコン。
    """
    return QtGui.QIcon(itemPixmap(item, size))


def itemPixmap(item, size=ICON_SIZE, path=None):
    """項目の画像を返す。

    Args:
        item (Item): 項目。
        size (int): 画像の大きさ。
        path (Path | None): 使う画像。Noneは項目のサムネイル。

    Returns:
        QtGui.QPixmap: 種類の色の帯を付けた画像。
    """
    color, letter = KIND_STYLES.get(item.kind, ("#888888", "?"))
    pixmap = QtGui.QPixmap(size, size)
    pixmap.fill(QtGui.QColor("#2b2b2b"))
    painter = QtGui.QPainter(pixmap)
    source = path or item.thumbnailPath
    image = QtGui.QPixmap(str(source)) if source is not None else QtGui.QPixmap()
    if not image.isNull():
        scaled = image.scaled(size, size, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
        painter.drawPixmap((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
    else:
        font = painter.font()
        font.setPixelSize(size // 2)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QtGui.QColor(color))
        painter.drawText(pixmap.rect(), QtCore.Qt.AlignCenter, letter)
    painter.fillRect(0, size - max(3, size // 24), size, max(3, size // 24), QtGui.QColor(color))
    painter.end()
    return pixmap


def _reveal(path):
    """フォルダーをOSのファイルの画面で開く。"""
    path = str(path)
    if os.path.isdir(path):
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(path))

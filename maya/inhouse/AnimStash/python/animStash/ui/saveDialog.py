"""保存の画面(名前・タグ・説明・範囲・サムネイルの撮影)。"""

import shutil
import uuid

from mlib.common import Time

from ..core import targets, thumbnail
from ..core.animItem import AnimItem
from ..core.mirror import DEFAULT_CENTER, DEFAULT_PAIRS, DEFAULT_SIDE, MirrorTable
from ..core.mirrorItem import MirrorItem
from ..core.poseItem import PoseItem
from ..core.setItem import SetItem
from .qt import QtCore, QtGui, QtWidgets

#: 種類ごとの題名。
TITLES = {"pose": "Save Pose", "anim": "Save Animation", "set": "Save Selection Set", "mirror": "Save Mirror Table"}

#: 画面に出すサムネイルの大きさ。
THUMBNAIL_SIZE = 160


class SaveDialog(QtWidgets.QDialog):
    """選んでいるノード(ミラーの表は入力した決まり)を、項目として保存する。"""

    def __init__(self, library, folder, kind, parent=None):
        """保存の画面を作る。

        Args:
            library (Library): 保存先のライブラリ。
            folder (str): 保存先のフォルダー(根からの相対パス)。
            kind (str): 種類(``"pose"``・``"anim"``・``"set"``・``"mirror"``)。
            parent (QtWidgets.QWidget | None): 親の部品。
        """
        super().__init__(parent)
        self.setWindowTitle(TITLES[kind])
        self._library, self._folder, self._kind = library, folder, kind
        self._work = library.root / ".capture" / uuid.uuid4().hex
        self._thumbnail = None
        self.item = None

        self.name = QtWidgets.QLineEdit()
        self.tags = QtWidgets.QLineEdit()
        self.tags.setPlaceholderText("space separated")
        self.description = QtWidgets.QLineEdit()
        form = QtWidgets.QFormLayout()
        form.addRow("Folder", QtWidgets.QLabel(f"{library.name}/{folder}" if folder else library.name))
        form.addRow("Name", self.name)
        form.addRow("Tags", self.tags)
        form.addRow("Description", self.description)

        if kind == "anim":
            start, end = Time.getRange()
            self.start = QtWidgets.QDoubleSpinBox()
            self.end = QtWidgets.QDoubleSpinBox()
            for spin, value in ((self.start, start), (self.end, end)):
                spin.setRange(-100000, 100000)
                spin.setDecimals(1)
                spin.setValue(value)
            row = QtWidgets.QHBoxLayout()
            row.addWidget(self.start)
            row.addWidget(QtWidgets.QLabel("to"))
            row.addWidget(self.end)
            form.addRow("Range", row)
            self.sequence = QtWidgets.QCheckBox("Capture thumbnail sequence")
            self.sequence.setChecked(True)
            self.sequence.setToolTip("Capture the range as an image sequence (played when hovering the preview).")
            form.addRow(self.sequence)
        if kind == "mirror":
            self.pairs = QtWidgets.QLineEdit(", ".join(f"{left}:{right}" for left, right in DEFAULT_PAIRS))
            self.pairs.setToolTip("Left:Right name pairs, separated by commas.")
            self.side = QtWidgets.QLineEdit(" ".join(DEFAULT_SIDE))
            self.side.setToolTip("Attributes to negate on left and right controls.")
            self.center = QtWidgets.QLineEdit(" ".join(DEFAULT_CENTER))
            self.center.setToolTip("Attributes to negate on center controls.")
            form.addRow("Left:Right", self.pairs)
            form.addRow("Negate (sides)", self.side)
            form.addRow("Negate (center)", self.center)

        self.image = QtWidgets.QLabel("No thumbnail")
        self.image.setFixedSize(THUMBNAIL_SIZE, THUMBNAIL_SIZE)
        self.image.setAlignment(QtCore.Qt.AlignCenter)
        self.image.setStyleSheet("background: #2b2b2b;")
        capture = QtWidgets.QPushButton("Capture Thumbnail")
        capture.setToolTip("Capture the active viewport.")
        capture.clicked.connect(self._capture)
        side = QtWidgets.QVBoxLayout()
        side.addWidget(self.image)
        side.addWidget(capture)
        side.addStretch(1)

        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Save | QtWidgets.QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        top = QtWidgets.QHBoxLayout()
        top.addLayout(form, 1)
        if kind != "mirror":
            top.addLayout(side)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(buttons)
        self.finished.connect(lambda *_: shutil.rmtree(str(self._work), ignore_errors=True))
        if kind != "mirror":
            self._capture(quiet=True)

    def _capture(self, *_, quiet=False):
        """ビューポートを1枚撮って、画面に出す。"""
        try:
            self._thumbnail = thumbnail.capture(self._work / f"{uuid.uuid4().hex}.jpg")
        except (OSError, RuntimeError) as error:
            self._thumbnail = None
            if not quiet:
                QtWidgets.QMessageBox.warning(self, "AnimStash", str(error))
            return
        pixmap = QtGui.QPixmap(str(self._thumbnail))
        self.image.setPixmap(pixmap.scaled(THUMBNAIL_SIZE, THUMBNAIL_SIZE, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))

    def _save(self):
        """項目を保存する。同じ名前があれば、置き換えるかを聞く。"""
        try:
            self.item = self._create(overwrite=False)
        except FileExistsError:
            answer = QtWidgets.QMessageBox.question(self, "AnimStash", f"'{self.name.text().strip()}' already exists. Replace it?")
            if answer != QtWidgets.QMessageBox.Yes:
                return
            try:
                self.item = self._create(overwrite=True)
            except (OSError, RuntimeError, TypeError, ValueError) as error:
                QtWidgets.QMessageBox.warning(self, "AnimStash", str(error))
                return
        except (OSError, RuntimeError, TypeError, ValueError) as error:
            QtWidgets.QMessageBox.warning(self, "AnimStash", str(error))
            return
        self.accept()

    def _create(self, overwrite):
        folder = self._library.folderPath(self._folder)
        common = {"tags": self.tags.text().split(), "description": self.description.text(), "overwrite": overwrite}
        name = self.name.text()
        if self._kind == "mirror":
            pairs = [tuple(part.strip() for part in pair.split(":")) for pair in self.pairs.text().split(",") if pair.strip()]
            table = MirrorTable(pairs, side=self.side.text().replace(",", " ").split(), center=self.center.text().replace(",", " ").split())
            return MirrorItem.create(folder, name, table, **common)
        nodes = targets.selectedNodes()
        if not nodes:
            raise ValueError("Select the nodes to save.")
        common["thumbnail"] = self._thumbnail
        if self._kind == "pose":
            return PoseItem.create(folder, name, nodes, **common)
        if self._kind == "set":
            return SetItem.create(folder, name, nodes, **common)
        time = (self.start.value(), self.end.value())
        if time[1] < time[0]:
            raise ValueError("The end of the range is before the start.")
        images = None
        if self.sequence.isChecked():
            try:
                images = thumbnail.captureSequence(self._work / "sequence", time)
            except (OSError, RuntimeError):
                # 連番が撮れなくても、アニメーションの保存は続ける。
                images = None
        return AnimItem.create(folder, name, nodes, time=time, sequence=images, **common)

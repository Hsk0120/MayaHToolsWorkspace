"""右側: 選んだ項目の大きな画像・情報・適用の選択肢。"""

import maya.cmds as cmds
from mlib.common import Time

from ..core import targets
from ..core.mirror import MirrorTable
from .browser import itemPixmap
from .qt import QtCore, QtWidgets

#: 大きな画像の大きさ。
PREVIEW_SIZE = 200

#: ブレンドのスライダーの範囲(%)。
BLEND_RANGE = (-30, 130)

#: 連番を進める間隔(ミリ秒)。
SEQUENCE_INTERVAL = 80


class PreviewImage(QtWidgets.QLabel):
    """項目の画像。連番がある項目は、マウスを乗せている間だけ連番を進める。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(PREVIEW_SIZE, PREVIEW_SIZE)
        self.setAlignment(QtCore.Qt.AlignCenter)
        self._item = None
        self._frames = []
        self._index = 0
        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(SEQUENCE_INTERVAL)
        self._timer.timeout.connect(self._advance)

    def setItem(self, item):
        """表示する項目を変える。

        Args:
            item (Item | None): 項目。Noneは空にする。
        """
        self._timer.stop()
        self._item = item
        self._frames = item.sequencePaths() if item is not None else []
        self._index = 0
        if item is None:
            self.clear()
        else:
            self.setPixmap(itemPixmap(item, PREVIEW_SIZE))

    def enterEvent(self, event):
        if self._frames:
            self._timer.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._timer.stop()
        if self._item is not None:
            self.setPixmap(itemPixmap(self._item, PREVIEW_SIZE))
        super().leaveEvent(event)

    def _advance(self):
        self._index = (self._index + 1) % len(self._frames)
        self.setPixmap(itemPixmap(self._item, PREVIEW_SIZE, self._frames[self._index]))


class PreviewPanel(QtWidgets.QWidget):
    """選んだ項目の情報と、適用の操作。"""

    #: 利用者に知らせる文(1行)。
    message = QtCore.Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._item = None
        self._library = None
        self._blend = None

        self.image = PreviewImage()
        self.title = QtWidgets.QLabel()
        self.title.setStyleSheet("font-weight: bold;")
        self.info = QtWidgets.QLabel()
        self.info.setWordWrap(True)
        self.tags = QtWidgets.QLineEdit()
        self.tags.setPlaceholderText("Tags (space separated)")
        self.tags.editingFinished.connect(self._save_meta)
        self.description = QtWidgets.QLineEdit()
        self.description.setPlaceholderText("Description")
        self.description.editingFinished.connect(self._save_meta)

        self.selectedOnly = QtWidgets.QCheckBox("Selected only")
        self.selectedOnly.setToolTip("Apply only to the selected nodes.")
        self.matchNamespace = QtWidgets.QCheckBox("Use namespace of selection")
        self.matchNamespace.setChecked(True)
        self.matchNamespace.setToolTip("Apply to the character of the selected nodes when its namespace differs from the saved one.")
        self.mirror = QtWidgets.QCheckBox("Mirror")
        self.mirrorTable = QtWidgets.QComboBox()
        self.mirrorTable.setToolTip("Mirror table (left/right names and the attributes to negate).")
        mirror_row = QtWidgets.QHBoxLayout()
        mirror_row.addWidget(self.mirror)
        mirror_row.addWidget(self.mirrorTable, 1)
        self.targetOptions = QtWidgets.QWidget()
        target_layout = QtWidgets.QVBoxLayout(self.targetOptions)
        target_layout.setContentsMargins(0, 0, 0, 0)
        target_layout.addWidget(self.selectedOnly)
        target_layout.addWidget(self.matchNamespace)
        target_layout.addLayout(mirror_row)

        # 種類ごとの操作。選んだ項目の種類の物だけを見せる(高さを、見せている物に合わせるため重ねない)。
        self.pages = {"pose": self._pose_page(), "anim": self._anim_page(), "set": self._set_page(), "mirror": self._mirror_page()}

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.image, 0, QtCore.Qt.AlignHCenter)
        layout.addWidget(self.title)
        layout.addWidget(self.info)
        layout.addWidget(self.tags)
        layout.addWidget(self.description)
        layout.addWidget(self.targetOptions)
        for page in self.pages.values():
            layout.addWidget(page)
        layout.addStretch(1)
        self.setItem(None, None)

    def setItem(self, item, library):
        """表示する項目を変える。

        Args:
            item (Item | None): 項目。Noneは空にする。
            library (Library | None): 項目のライブラリ(ミラーの表の一覧に使う)。
        """
        self._item, self._library = item, library
        self.image.setItem(item)
        enabled = item is not None
        for widget in (self.tags, self.description):
            widget.setEnabled(enabled)
        self.targetOptions.setVisible(enabled and item.kind in ("pose", "anim"))
        for kind, page in self.pages.items():
            page.setVisible(enabled and item.kind == kind)
        if not enabled:
            self.title.setText("No item selected")
            self.info.setText("")
            self.tags.setText("")
            self.description.setText("")
            return
        meta = item.getMeta()
        self.title.setText(item.name)
        lines = [f"Type: {item.kind}", f"Count: {meta.get('count', '-')}"]
        if meta.get("timeRange"):
            lines.append(f"Range: {meta['timeRange'][0]:g} - {meta['timeRange'][1]:g}")
        lines.append(f"Author: {meta.get('author', '-')}")
        lines.append(f"Created: {str(meta.get('created', '-')).replace('T', ' ')}")
        self.info.setText("\n".join(lines))
        self.tags.setText(" ".join(meta.get("tags", [])))
        self.description.setText(str(meta.get("description", "")))
        if item.kind in ("pose", "anim"):
            self._fill_mirror_tables()
        if item.kind == "mirror":
            self._show_mirror_table(item)
        self.blendSlider.blockSignals(True)
        self.blendSlider.setValue(100)
        self.blendSlider.blockSignals(False)
        self.blendValue.setText("100%")

    def applyCurrent(self):
        """選んでいる項目を、今の選択肢で適用する(ダブルクリックと同じ)。"""
        if self._item is None:
            return
        if self._item.kind == "pose":
            self._apply_pose()
        elif self._item.kind == "anim":
            self._apply_anim()
        elif self._item.kind == "set":
            self._select("replace")

    # ------------------------------------------------------------ 画面の部品

    def _pose_page(self):
        page = QtWidgets.QWidget()
        self.blendSlider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.blendSlider.setRange(*BLEND_RANGE)
        self.blendSlider.setValue(100)
        self.blendSlider.setToolTip("Drag to blend from the current pose to the saved pose.")
        self.blendValue = QtWidgets.QLabel("100%")
        self.blendValue.setFixedWidth(40)
        self.blendSlider.sliderPressed.connect(self._blend_start)
        self.blendSlider.valueChanged.connect(self._blend_move)
        self.blendSlider.sliderReleased.connect(self._blend_end)
        self.poseKey = QtWidgets.QCheckBox("Set keys")
        self.poseKey.setToolTip("Set keys on the applied attributes at the current time.")
        button = QtWidgets.QPushButton("Apply Pose")
        button.clicked.connect(self._apply_pose)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(QtWidgets.QLabel("Blend"))
        row.addWidget(self.blendSlider, 1)
        row.addWidget(self.blendValue)
        layout = QtWidgets.QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(row)
        layout.addWidget(self.poseKey)
        layout.addWidget(button)
        return page

    def _anim_page(self):
        page = QtWidgets.QWidget()
        self.animMode = QtWidgets.QComboBox()
        self.animMode.addItem("Replace (range)", "replace")
        self.animMode.addItem("Insert (shift later keys)", "insert")
        self.animMode.addItem("Merge", "merge")
        self.animAtCurrent = QtWidgets.QCheckBox("Start at current time")
        self.animAtCurrent.setChecked(True)
        self.animOffset = QtWidgets.QDoubleSpinBox()
        self.animOffset.setRange(-100000, 100000)
        self.animOffset.setDecimals(1)
        self.animOffset.setToolTip("Frames added to the saved key times (used when 'Start at current time' is off).")
        self.animAtCurrent.toggled.connect(lambda checked: self.animOffset.setEnabled(not checked))
        self.animOffset.setEnabled(False)
        button = QtWidgets.QPushButton("Apply Animation")
        button.clicked.connect(self._apply_anim)
        form = QtWidgets.QFormLayout(page)
        form.setContentsMargins(0, 0, 0, 0)
        form.addRow("Paste", self.animMode)
        form.addRow(self.animAtCurrent)
        form.addRow("Offset", self.animOffset)
        form.addRow(button)
        return page

    def _set_page(self):
        page = QtWidgets.QWidget()
        self.setNamespace = QtWidgets.QCheckBox("Use namespace of selection")
        self.setNamespace.setChecked(True)
        layout = QtWidgets.QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.setNamespace)
        row = QtWidgets.QHBoxLayout()
        for label, mode in (("Select", "replace"), ("Add", "add"), ("Remove", "remove")):
            button = QtWidgets.QPushButton(label)
            button.clicked.connect(lambda *_, mode=mode: self._select(mode))
            row.addWidget(button)
        layout.addLayout(row)
        return page

    def _mirror_page(self):
        page = QtWidgets.QWidget()
        self.mirrorText = QtWidgets.QPlainTextEdit()
        self.mirrorText.setReadOnly(True)
        layout = QtWidgets.QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.mirrorText)
        return page

    # ------------------------------------------------------------ 適用

    def _options(self):
        """貼る先の選択肢(絞り込むノード・名前空間の対応・ミラーの表)を返す。"""
        selection = targets.selectedNodes()
        nodes = selection if self.selectedOnly.isChecked() else None
        if self.selectedOnly.isChecked() and not selection:
            raise ValueError("Nothing is selected.")
        namespace_map = None
        if self.matchNamespace.isChecked() and selection:
            namespace_map = targets.guessNamespaceMap(self._item.load().names(), selection)
        mirror = None
        if self.mirror.isChecked():
            source = self.mirrorTable.currentData()
            mirror = MirrorTable() if source is None else source.load()
        return {"nodes": nodes, "namespaceMap": namespace_map, "mirror": mirror}

    def _apply_pose(self):
        weight = self.blendSlider.value() / 100.0
        self._run(lambda: self._item.apply(weight=weight, key=self.poseKey.isChecked(), **self._options()), "Applied pose")

    def _apply_anim(self):
        def run():
            options = self._options()
            offset = self.animOffset.value()
            if self.animAtCurrent.isChecked():
                time_range = self._item.getMeta().get("timeRange")
                start = time_range[0] if time_range else _first_key(self._item)
                offset = Time.getCurrent() - start
            return self._item.apply(mode=self.animMode.currentData(), timeOffset=offset, **options)

        self._run(run, "Applied animation")

    def _select(self, mode):
        def run():
            namespace_map = None
            selection = targets.selectedNodes()
            if self.setNamespace.isChecked() and selection:
                namespace_map = targets.guessNamespaceMap(self._item.names(), selection)
            found, missing = self._item.select(mode=mode, namespaceMap=namespace_map)
            self.message.emit(f"Selection set: {len(found)} found, {len(missing)} missing")

        self._run(run, None)

    def _blend_start(self):
        try:
            self._blend = self._item.blend(**self._options())
        except (OSError, RuntimeError, TypeError, ValueError) as error:
            self._blend = None
            self.message.emit(f"Blend failed: {error}")
            return
        cmds.undoInfo(openChunk=True, chunkName="animStashPoseBlend")

    def _blend_move(self, value):
        self.blendValue.setText(f"{value}%")
        if self._blend is not None:
            self._blend.set(value / 100.0)

    def _blend_end(self):
        if self._blend is None:
            return
        try:
            if self.poseKey.isChecked():
                self._blend.setKeys()
        finally:
            cmds.undoInfo(closeChunk=True)
            self._report(self._blend.report, f"Blended pose {self.blendSlider.value()}%")
            self._blend = None

    def _run(self, function, label):
        """適用を実行し、結果か失敗を1行で知らせる。"""
        if self._item is None:
            return
        try:
            report = function()
        except (OSError, RuntimeError, TypeError, ValueError) as error:
            QtWidgets.QMessageBox.warning(self, "AnimStash", str(error))
            return
        if label is not None:
            self._report(report, label)

    def _report(self, report, label):
        self.message.emit(f"{label}: {len(report.missing)} missing, {len(report.skipped)} skipped")

    # ------------------------------------------------------------ 情報

    def _save_meta(self):
        if self._item is None:
            return
        meta = self._item.getMeta()
        tags, description = self.tags.text().split(), self.description.text()
        if tags == meta.get("tags", []) and description == meta.get("description", ""):
            return
        try:
            self._item.setMeta(tags=tags, description=description)
        except OSError as error:
            QtWidgets.QMessageBox.warning(self, "AnimStash", str(error))

    def _fill_mirror_tables(self):
        current = self.mirrorTable.currentText()
        self.mirrorTable.clear()
        self.mirrorTable.addItem("Default table", None)
        if self._library is not None:
            for item in self._library.search(kinds=["mirror"]):
                self.mirrorTable.addItem(item.name, item)
        index = self.mirrorTable.findText(current)
        self.mirrorTable.setCurrentIndex(max(index, 0))

    def _show_mirror_table(self, item):
        try:
            table = item.load()
        except ValueError as error:
            self.mirrorText.setPlainText(str(error))
            return
        lines = ["Left / Right:"]
        lines += [f"  {left}  /  {right}" for left, right in table.pairs]
        lines += ["", "Negate (left and right controls):", f"  {', '.join(table.side) or '-'}"]
        lines += ["", "Negate (center controls):", f"  {', '.join(table.center) or '-'}"]
        if table.nodes:
            lines += ["", "Per node:"] + [f"  {name}: {', '.join(attrs)}" for name, attrs in sorted(table.nodes.items())]
        self.mirrorText.setPlainText("\n".join(lines))


def _first_key(item):
    """保存したアニメーションの、いちばん早いキーの時刻を返す。キーが無ければ0。"""
    inputs = [key["input"] for entry in item.load().toData()["curves"] for key in entry["curve"]["keys"]]
    return min(inputs) if inputs else 0.0

"""保存・復元するデータに共通する流れ(取得・保存・読み込み・検査・適用)と、結果の報告、ファイルの読み書き。

ファイルは ``{"header": {...}, "data": {...}}`` の形で、UTF-8・整形(字下げ2)で書く。ヘッダーには、形式名・版・
書き出したmlibとMayaの版・単位を書く。単位は、長さがcm、角度が度、時間が保存したときのUIの時間の単位でのフレーム(とそのfps)。
"""

import copy
import json
import math
import os
import tempfile
from pathlib import Path

import maya.api.OpenMaya as om2
import maya.cmds as cmds
import mlib
from mlib.decorator import undoTransaction
from mlib.json import NameMapping, NodeRef, PlugRef

#: ヘッダーに書く単位。
_UNITS = {"linear": "cm", "angle": "deg", "time": "frame"}
#: 読み込むときのfpsの扱い。"frame" はフレーム番号を保ち、"sec" は秒を保つ。
TIMINGS = ("frame", "sec")


class Report:
    """適用する前の検査の結果と、適用した結果を持つ。

    - ``missing``: 対応するノードが見つからなかったもの。
    - ``skipped``: ロックや接続などで書けず、飛ばしたもの。
    - ``errors``: 適用できない問題。あると、``Snapshot.apply`` は何も変えずに例外にする。
    """

    def __init__(self):
        """空の報告を作る。"""
        self._missing = []
        self._skipped = []
        self._errors = []

    def __repr__(self):
        """それぞれの項目の件数を含む表記を返す。"""
        return f"Report(missing={len(self._missing)}, skipped={len(self._skipped)}, errors={len(self._errors)})"

    @property
    def missing(self):
        """見つからなかったノードなどの名前(名前の対応づけを当てた後)を、新しいlistで返す。"""
        return list(self._missing)

    @property
    def skipped(self):
        """書けずに飛ばしたものの説明(``"<名前>: <理由>"``)を、新しいlistで返す。"""
        return list(self._skipped)

    @property
    def errors(self):
        """適用できない問題の説明を、新しいlistで返す。"""
        return list(self._errors)

    @property
    def valid(self):
        """適用できるか(``errors`` が無いか)を返す。missing・skippedがあってもTrue。"""
        return not self._errors

    def addMissing(self, name):
        """見つからなかったものを記録する。同じ名前は1回だけ記録する。

        Args:
            name (str): 名前の対応づけを当てた後の名前。
        """
        if name not in self._missing:
            self._missing.append(name)

    def addSkipped(self, name, reason):
        """書けずに飛ばしたものを記録する。

        Args:
            name (str): 飛ばしたものの名前。
            reason (str): 理由(``"locked"`` など)。
        """
        self._skipped.append(f"{name}: {reason}")

    def addError(self, message):
        """適用できない問題を記録する。

        Args:
            message (str): 問題の説明。
        """
        self._errors.append(message)

    def warn(self, label):
        """missing・skippedがあれば、まとめて警告を1回出す。

        Args:
            label (str): 警告の先頭に付ける名前(``"PoseSnapshot"`` など)。
        """
        parts = []
        if self._missing:
            parts.append(f"{len(self._missing)} not found ({_summary(self._missing)})")
        if self._skipped:
            parts.append(f"{len(self._skipped)} skipped ({_summary(self._skipped)})")
        if parts:
            mlib.logger.warning("%s: %s", label, "; ".join(parts))


class Snapshot:
    """シーンのデータを取得し、JSONへ保存・復元するクラスに共通する基底クラス。

    それぞれの種類は、``FORMAT``・``VERSION`` と、``capture`` (取得)・``_validate`` (検査)・``_apply`` (適用)を書く。
    名前の対応づけ(``nameMap``・``replace``・``namespaceMap``)は ``mlib.json.NameMapping`` の規則に従う。
    """

    #: 形式名。それぞれの種類が上書きする。
    FORMAT = None

    #: 形式の版。データの形を変えたら上げる(古い版のファイルは読まない)。
    VERSION = None

    def __init__(self, data, *, fps=None):
        """データを持たせる。ふつうは ``capture`` か ``load`` で作る。

        Args:
            data (dict): それぞれの種類の形式のデータ。コピーして持つ。
            fps (float | None): 読み込んだファイルのfps。取得したばかりならNone。既定はNone。

        Raises:
            TypeError: dataが辞書でない場合。
            ValueError: データの形が種類と合わない場合。
        """
        if not isinstance(data, dict):
            raise TypeError("Snapshot data must be a dict.")
        self._require_data(data)
        self._data = copy.deepcopy(data)
        self._fps = fps

    def __repr__(self):
        """クラス名と形式を含む表記(``PoseSnapshot('mlib.pose', 1)``)を返す。"""
        return f"{type(self).__name__}({self.FORMAT!r}, {self.VERSION})"

    @classmethod
    def load(cls, path):
        """JSONファイルを読み込んで作る。

        Args:
            path (str | os.PathLike): ``save`` で書き出したファイル。

        Returns:
            Snapshot: 呼び出したクラスの新しいインスタンス。

        Raises:
            TypeError: pathがstr・os.PathLikeでない場合。
            ValueError: 形式名・版が違う場合、またはデータの形が種類と合わない場合。
            OSError: 読み込みに失敗した場合。
        """
        fps, data = _load(path, cls.FORMAT, cls.VERSION)
        return cls(data, fps=fps)

    @property
    def fps(self):
        """読み込んだファイルのfpsを返す。取得したばかりならNone。"""
        return self._fps

    def toData(self):
        """持っているデータのコピーを返す。変えても、このオブジェクトには影響しない。"""
        return copy.deepcopy(self._data)

    def save(self, path):
        """データをJSONファイルへ書き出す。

        同じフォルダーの一時ファイルへ書いてから置き換えるので、途中で失敗しても元のファイルは壊れない。フォルダーは作らない。

        Args:
            path (str | os.PathLike): 書き出し先。

        Returns:
            pathlib.Path: 書き出したファイルの絶対パス。

        Raises:
            TypeError: pathがstr・os.PathLikeでない場合。
            OSError: 書き出しに失敗した場合。
        """
        return _dump(self._data, path, self.FORMAT, self.VERSION)

    def validate(self, *, nameMap=None, replace=None, namespaceMap=None):
        """適用する前に、シーンとの対応を確かめる。シーンは変えない。

        Args:
            nameMap (dict[str, str] | None): 名前空間を除いた名前の対応表。既定はNone。
            replace (Iterable[tuple[str, str]] | None): 順に当てる文字列の置き換え。既定はNone。
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。

        Returns:
            Report: 見つからないもの・書けないもの・適用できない問題。
        """
        return self._run_validate({"nameMap": nameMap, "replacements": replace, "namespaceMap": namespaceMap}, {})

    def apply(self, *, nameMap=None, replace=None, namespaceMap=None):
        """持っているデータを、名前を対応づけたシーンのノードへ適用する。

        先に検査し、適用できない問題があれば何も変えずに例外にする。1回のUndoにまとめ、途中で失敗したら元に戻す。
        適用できなかったものは飛ばして記録し、最後にまとめて警告する。

        Args:
            nameMap (dict[str, str] | None): 名前空間を除いた名前の対応表。既定はNone。
            replace (Iterable[tuple[str, str]] | None): 順に当てる文字列の置き換え。既定はNone。
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。

        Returns:
            Report: 適用の結果。

        Raises:
            ValueError: 適用できない問題がある場合。
        """
        return self._run_apply({"nameMap": nameMap, "replacements": replace, "namespaceMap": namespaceMap}, {})

    def _run_validate(self, mapping_args, options):
        """検査だけを行う(それぞれの種類の ``validate`` の中身)。"""
        report = Report()
        self._validate(NameMapping(**mapping_args), report, options)
        return report

    def _run_apply(self, mapping_args, options):
        """検査してから、1回のUndoで適用する(それぞれの種類の ``apply`` の中身)。

        errorsがあれば、何も変えずにValueErrorにする。適用の途中で失敗したら元に戻す。
        最後に、missing・skippedをまとめて警告する。
        """
        mapping = NameMapping(**mapping_args)
        report = Report()
        self._validate(mapping, report, options)
        if not report.valid:
            raise ValueError(f"Cannot apply {type(self).__name__}: {'; '.join(report.errors)}")
        with undoTransaction(f"animStash{type(self).__name__}Apply"):
            self._apply(mapping, report, options)
        report.warn(type(self).__name__)
        return report

    def _convert_time(self, frame, timing):
        """保存したときのフレームを、今のシーンのフレームへ換算する。

        ``"frame"`` はフレーム番号をそのまま返す。``"sec"`` は、保存したときのfpsで秒にしてから今のfpsのフレームへ直す。
        取得したばかり(fpsを持たない)ならそのまま返す。

        Raises:
            ValueError: timingが ``"frame"``・``"sec"`` 以外の場合。
        """
        if timing not in TIMINGS:
            raise ValueError(f"timing must be 'frame' or 'sec': {timing!r}")
        if timing == "frame" or self._fps is None:
            return frame
        return frame / self._fps * currentFps()

    def _require_data(self, data):
        """データの形を確かめる。それぞれの種類が上書きする。"""

    def _validate(self, mapping, report, options):
        """シーンとの対応を確かめ、reportへ記録する。それぞれの種類が書く。"""
        raise NotImplementedError

    def _apply(self, mapping, report, options):
        """シーンへ書き戻し、書けなかったものをreportへ記録する。それぞれの種類が書く。"""
        raise NotImplementedError


def currentFps():
    """今のシーンのUIの時間の単位でのfpsを返す。"""
    return 1.0 / om2.MTime(1, om2.MTime.uiUnit()).asUnits(om2.MTime.kSeconds)


def nodeData(ref):
    """ノードの参照を、ファイルに書く辞書(``name``・``path``・``type``)にする。"""
    return {"name": ref.name, "path": ref.dagPath, "type": ref.type}


def nodeRef(data):
    """ファイルの辞書からノードの参照を作る。

    Raises:
        ValueError: 辞書の形が正しくない場合。
    """
    if not isinstance(data, dict) or "name" not in data:
        raise ValueError(f"Invalid node reference: {data!r}")
    try:
        return NodeRef(data["name"], dagPath=data.get("path"), type=data.get("type"))
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid node reference: {data!r}") from error


def plugData(ref):
    """Plugの参照を、ファイルに書く辞書(``node``・``attr``)にする。"""
    return {"node": nodeData(ref.node), "attr": ref.attribute}


def plugRef(data):
    """ファイルの辞書からPlugの参照を作る。

    Raises:
        ValueError: 辞書の形が正しくない場合。
    """
    if not isinstance(data, dict) or "node" not in data or not isinstance(data.get("attr"), str):
        raise ValueError(f"Invalid plug reference: {data!r}")
    try:
        return PlugRef(nodeRef(data["node"]), data["attr"])
    except TypeError as error:
        raise ValueError(f"Invalid plug reference: {data!r}") from error


def requireNodes(nodes):
    """ノード・名前・その並びを、mlibのNodeのlistにする。

    Raises:
        TypeError: ノード・名前・その並びでない場合。
        RuntimeError: ノードが無い場合。
    """
    if isinstance(nodes, (str, mlib.Node)):
        nodes = [nodes]
    try:
        items = list(nodes)
    except TypeError:
        raise TypeError("nodes must be a node, a node name, or a sequence of them.") from None
    result = []
    for item in items:
        if not isinstance(item, (str, mlib.Node)):
            raise TypeError(f"nodes must contain nodes or node names: {type(item).__name__}")
        if isinstance(item, str) and not cmds.objExists(item):
            raise RuntimeError(f"Node does not exist: {item}")
        if isinstance(item, mlib.Node) and not item.isValid():
            raise RuntimeError("A deleted node cannot be used.")
        result.append(item if isinstance(item, mlib.Node) else mlib.getNode(item))
    return result


def _path(path):
    """パスがstrかos.PathLikeかを確かめて、Pathにする。"""
    if not isinstance(path, (str, os.PathLike)):
        raise TypeError(f"path must be str or os.PathLike: {type(path).__name__}")
    return Path(os.fspath(path))


def _dump(data, path, format, version):
    """データにヘッダーを付けて、JSONファイルへ書き出す。"""
    destination = _path(path).resolve()
    header = {"format": format, "version": version, "mlib": mlib.__version__, "maya": cmds.about(version=True), "units": dict(_UNITS, fps=currentFps())}
    text = json.dumps({"header": header, "data": data}, ensure_ascii=False, indent=2, allow_nan=False)
    descriptor, temporary = tempfile.mkstemp(prefix=".animStash-", suffix=".json", dir=str(destination.parent))
    leftover = Path(temporary)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text + "\n")
        leftover.replace(destination)
    finally:
        if leftover.exists():
            leftover.unlink()
    return destination


def _load(path, format, version):
    """JSONファイルを読み込み、保存したときのfpsとデータを返す。形式名・版・単位を確かめる。"""
    with _path(path).open(encoding="utf-8") as stream:
        try:
            payload = json.load(stream)
        except json.JSONDecodeError as error:
            raise ValueError(f"Cannot read {os.fspath(path)} as JSON: {error}") from error
    if not isinstance(payload, dict) or set(payload) != {"header", "data"} or not isinstance(payload["data"], dict):
        raise ValueError(f"{os.fspath(path)} is not a snapshot file ('header' and 'data' are required).")
    header = payload["header"]
    if not isinstance(header, dict) or not isinstance(header.get("units"), dict):
        raise ValueError("The JSON header must be an object with 'units'.")
    units = header["units"]
    for key, unit in _UNITS.items():
        if units.get(key) != unit:
            raise ValueError(f"Unsupported {key} unit in the JSON header: {units.get(key)!r} ({unit!r} is required)")
    if header.get("format") != format:
        raise ValueError(f"{os.fspath(path)} has format {header.get('format')!r}; {format!r} is required.")
    if header.get("version") != version:
        raise ValueError(f"{os.fspath(path)} is {format} version {header.get('version')}; version {version} is required.")
    fps = units.get("fps")
    if fps is None:
        fps = currentFps()
    if isinstance(fps, bool) or not isinstance(fps, (int, float)) or not 0 < fps < math.inf:
        raise ValueError(f"Invalid fps in the JSON header: {fps!r}")
    return float(fps), payload["data"]


def _summary(items, limit=5):
    """長い一覧を先頭だけの文字列にする。"""
    text = ", ".join(items[:limit])
    return text + (", ..." if len(items) > limit else "")

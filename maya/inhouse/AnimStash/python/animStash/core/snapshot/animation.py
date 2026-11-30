"""ノードのアニメーションを保存・復元する。対象は、入力が時間のアニメカーブとアニメーションレイヤー。"""

import math

import maya.cmds as cmds

from mlib.json import NameMapping, PlugRef

from .base import Snapshot, plugData, plugRef, requireNodes
from .curveData import isTimeInput, mergeKeys, outputKind, readCurve, requireCurve, transformKeys, writeCurve

#: 適用するときの、すでにあるキーの扱い。
_MODES = ("replace", "insert", "merge")
#: レイヤーの設定のうち、animLayerコマンドで読み書きするもの。
_LAYER_FLAGS = ("weight", "mute", "solo", "override", "passthrough")
#: レイヤーの設定のうち、enumのアトリビュートとして名前で読み書きするもの。
_LAYER_ENUMS = ("rotationAccumulationMode", "scaleAccumulationMode")


class AnimationSnapshot(Snapshot):
    """ノードのアトリビュートにつながるアニメカーブを、アニメーションレイヤーごとに持つ。

    対象は、入力が時間のアニメカーブ。カーブは次の内容まで保存し、同じ形に作り直す。

    - キーの時刻と値
    - 接線の型・角度・ウェイト、接線とウェイトのロック、ブレークダウン
    - ウェイト付き接線かどうか、前後のインフィニティ

    値はmlibの既定の単位(角度は度、距離はcm)、時刻は保存したときのUIの時間の単位でのフレームで保存する。
    そのため、適用するときのUIの単位には左右されない。

    アニメーションレイヤーに入ったアトリビュートは、ベースレイヤーとそれぞれのレイヤーのカーブを別々に保存する。
    レイヤーの設定(ウェイト・ミュート・ソロ・ロック・オーバーライド・パススルー・回転と
    スケールの累積モード・親レイヤー)も保存する。

    ドリブンキー(入力に単位の無いカーブ)は扱わない。

    データの形::

        {"timeRange": [1.0, 24.0] or None, "rootLayer": "BaseAnimation" or None,
         "layers": [{"name": "L1", "parent": None, "weight": 1.0, "mute": False, "solo": False, "lock": False,
                     "override": False, "passthrough": True, "rotationAccumulationMode": "...",
                     "scaleAccumulationMode": "..."}, ...],
         "curves": [{"plug": {<PlugRef>}, "layer": None or "L1", "curve": {<カーブ>}}, ...]}

    ``layer`` がNoneのカーブは、ベースレイヤーのカーブ(レイヤーが無ければ、アトリビュートへ直接つながるカーブ)。
    カーブの辞書の形は ``curveData.py`` の説明を参照する。

    Examples:
        >>> anim = AnimationSnapshot.capture(mlib.ls(type="joint"), time=(1, 24))
        >>> anim.save("walk.json")
        >>> AnimationSnapshot.load("walk.json").apply(namespaceMap={"chrA": "chrB"}, mode="insert", timeOffset=100)
    """

    FORMAT = "mlib.animation"
    VERSION = 1

    @classmethod
    def capture(cls, nodes, *, time=None):
        """ノードのアトリビュートにつながるアニメカーブと、アニメーションレイヤーを取得する。

        入力が時間のアニメカーブが対象。次のカーブを取得する。

        - アトリビュートへ直接つながるカーブ。
        - アニメーションレイヤーに入ったアトリビュートの、ベースレイヤーとそれぞれのレイヤーのカーブ。

        キーが1つも無い(範囲の中に無い)カーブは保存しない。
        保存したレイヤーの親レイヤーも保存する。ただしルート(BaseAnimation)は除く。

        Args:
            nodes (Iterable[Node | str]): 対象のノード。Nodeや名前を1つだけ渡してもよい。
            time (tuple[float, float] | None): 時刻の範囲。両端を含み、今のUIの時間の単位でのフレームで指定する。
                範囲の中のキーだけを保存する。Noneならすべてのキー。既定はNone。

        Returns:
            AnimationSnapshot: 取得したカーブを持つ新しいインスタンス。

        Raises:
            TypeError: nodesがノードでもその並びでもない場合、またはtimeが2つの数値の並びでない場合。
            ValueError: timeが有限な値でない場合、または開始が終了より大きい場合。
            RuntimeError: ノードが無い場合。
        """
        time_range = _require_time_range(time)
        targets = requireNodes(nodes)
        layer_plugs = _layer_members()
        root = cmds.animLayer(query=True, root=True) if layer_plugs else None
        curves, used_layers = [], []
        seen = set()
        for node in targets:
            full = node.getName(full=True)
            if full in seen:
                continue
            seen.add(full)
            for attribute, layer, curve in _node_curves(full, layer_plugs.get(full, []), root):
                data = readCurve(curve, input_range=time_range)
                if not data["keys"]:
                    continue
                curves.append({"plug": plugData(PlugRef.capture(full + "." + attribute)), "layer": layer, "curve": data})
                if layer is not None and layer not in used_layers:
                    used_layers.append(layer)
        layers = _capture_layers(used_layers, root)
        return cls({"timeRange": list(time_range) if time_range else None, "rootLayer": root if layers else None, "layers": layers, "curves": curves})

    def apply(self, *, nameMap=None, replace=None, namespaceMap=None, mode="replace", timeOffset=0, timing="frame", createLayers=True):
        """保存したカーブを、対応づけたノードのアトリビュートへ書き戻す。

        カーブが無いアトリビュートには、新しく作る。1回のUndoにまとめ、途中で失敗したら元に戻す。

        書き戻せないものは飛ばして記録し、最後にまとめて警告する。

        - ``missing``: 見つからないノード・アトリビュート。
        - ``skipped``: ロックされたアトリビュート。アニメカーブ・アニメーションレイヤー以外
          (コンストレイント・ドリブンキーなど)が入力につながったアトリビュート。
          出力の種類(角度・距離など)が違うカーブ。見つからない、またはロックされたレイヤーのカーブ。

        Args:
            nameMap (dict[str, str] | None): 名前空間を除いた名前の対応表。既定はNone。
            replace (Iterable[tuple[str, str]] | None): 順に当てる文字列の置き換え。既定はNone。
            namespaceMap (dict[str, str] | None): 名前空間の対応。レイヤー名には当てない。既定はNone。
            mode (str): すでにあるキーの扱い。既定は ``"replace"``。

                - ``"replace"``: カーブごと入れ替える。ウェイト付き接線とインフィニティも保存した値にする。
                - ``"insert"``: 保存した範囲のキーだけを置き換え、範囲の外のキーは残す。範囲は ``capture`` の
                  ``time`` で、省略していたらカーブごとの最初と最後のキー(どちらもtimeOffsetを足した後)。
                - ``"merge"``: 同じ時刻のキーだけを上書きし、ほかのキーは残す。

                insert・mergeでは、すでにあるカーブのウェイト付き接線とインフィニティをそのまま保つ。
            timeOffset (float): キーの時刻へ足す量(今のUIの時間の単位でのフレーム)。
            timing (str): 保存したときとfpsが違うときの扱い。既定は ``"frame"``。
                ``"frame"`` はフレーム番号を保つ。``"sec"`` は秒を保つように、時刻と接線を換算する。
            createLayers (bool): Trueなら、見つからないレイヤーを保存した設定で作る。同じ名前の
                レイヤーがあれば、設定を変えずにそれを使う。Falseなら、見つからないレイヤーのカーブを飛ばす。既定はTrue。

        Returns:
            Report: 適用の結果。

        Raises:
            TypeError: timeOffsetが数値でない場合、またはcreateLayersがboolでない場合。
            ValueError: modeが対応していない値の場合、timeOffsetが有限な値でない場合、
                またはtimingが ``"frame"``・``"sec"`` 以外の場合。
        """
        return self._run_apply({"nameMap": nameMap, "replacements": replace, "namespaceMap": namespaceMap}, self._apply_options(mode, timeOffset, timing, createLayers))

    def validate(self, *, nameMap=None, replace=None, namespaceMap=None, mode="replace", timeOffset=0, timing="frame", createLayers=True):
        """適用する前に、シーンとの対応を確かめる。シーンは変えない。

        :meth:`apply` と同じ指定を受け、同じ決まりで確かめる。

        Args:
            nameMap (dict[str, str] | None): 名前空間を除いた名前の対応表。既定はNone。
            replace (Iterable[tuple[str, str]] | None): 順に当てる文字列の置き換え。既定はNone。
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。
            mode (str): :meth:`apply` の ``mode``。既定は ``"replace"``。
            timeOffset (float): :meth:`apply` の ``timeOffset``。既定は0。
            timing (str): :meth:`apply` の ``timing``。既定は ``"frame"``。
            createLayers (bool): :meth:`apply` の ``createLayers``。既定はTrue。

        Returns:
            Report: 見つからないもの・書けないもの・適用できない問題。

        Raises:
            TypeError: timeOffsetが数値でない場合、またはcreateLayersがboolでない場合。
            ValueError: modeが対応していない値の場合、timeOffsetが有限な値でない場合、
                またはtimingが ``"frame"``・``"sec"`` 以外の場合。
        """
        return self._run_validate(
            {"nameMap": nameMap, "replacements": replace, "namespaceMap": namespaceMap}, self._apply_options(mode, timeOffset, timing, createLayers)
        )

    def restricted(self, nodes, *, nameMap=None, replace=None, namespaceMap=None):
        """貼る先が ``nodes`` に入っているカーブだけを持つ、新しいインスタンスを返す。

        Args:
            nodes (Iterable[Node | str]): 貼る先として残すノード。
            nameMap (dict[str, str] | None): 名前空間を除いた名前の対応表。既定はNone。
            replace (Iterable[tuple[str, str]] | None): 順に当てる文字列の置き換え。既定はNone。
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。

        Returns:
            AnimationSnapshot: 絞り込んだ新しいインスタンス。
        """
        mapping = NameMapping(nameMap=nameMap, replacements=replace, namespaceMap=namespaceMap)
        allowed = {node.getName(full=True) for node in requireNodes(nodes)}
        curves = []
        for entry in self._data["curves"]:
            node = plugRef(entry["plug"]).node.resolve(mapping)
            if node is not None and node.getName(full=True) in allowed:
                curves.append(entry)
        return type(self)(dict(self._data, curves=curves), fps=self._fps)

    def mirrored(self, table):
        """左右を入れ替えて貼るためのデータと、名前の対応表を返す。

        反転するアトリビュートのカーブの値(と接線)の符号を変えた新しいインスタンスと、``apply`` の ``nameMap`` に
        渡す左右の名前の対応表を返す。

        Args:
            table (MirrorTable): 左右の名前の決まりと、反転するアトリビュート。

        Returns:
            tuple[AnimationSnapshot, dict[str, str]]: (符号を変えたインスタンス, 名前空間を除いた名前の対応表)。
        """
        curves = []
        names = {}
        for entry in self._data["curves"]:
            base = entry["plug"]["node"]["name"].rpartition("|")[2].rpartition(":")[2]
            opposite = table.oppositeName(base)
            if opposite is not None:
                names[base] = opposite
            if entry["plug"]["attr"] in table.invertedAttributes(base):
                curve = dict(entry["curve"], keys=transformKeys(entry["curve"]["keys"], 1.0, 0.0, -1.0))
                entry = dict(entry, curve=curve)
            curves.append(entry)
        return type(self)(dict(self._data, curves=curves), fps=self._fps), names

    def names(self):
        """保存してあるノードの名前(名前空間つき)を、重なりを除いて返す。

        Returns:
            list[str]: ノードの名前。
        """
        seen = []
        for entry in self._data["curves"]:
            name = entry["plug"]["node"]["name"]
            if name not in seen:
                seen.append(name)
        return seen

    def timeRange(self):
        """保存した範囲を返す。

        Returns:
            tuple[float, float] | None: (開始, 終了)。範囲を指定せずに保存したものはNone。
        """
        value = self._data.get("timeRange")
        return None if value is None else (value[0], value[1])

    def _apply_options(self, mode, time_offset, timing, create_layers):
        """applyとvalidateの、アニメーションだけの指定を確かめて辞書にする。

        Args:
            mode (str): すでにあるキーの扱い。
            time_offset (float): キーの時刻へ足す量。
            timing (str): fpsが違うときの扱い。
            create_layers (bool): 見つからないレイヤーを作るか。

        Returns:
            dict: ``_validate``・``_apply`` へ渡す指定。

        Raises:
            TypeError: time_offsetが数値でない場合、またはcreate_layersがboolでない場合。
            ValueError: modeが対応していない値の場合、time_offsetが有限な値でない場合、
                またはtimingが ``"frame"``・``"sec"`` 以外の場合。
        """
        if mode not in _MODES:
            raise ValueError(f"mode must be one of {_MODES}: {mode!r}")
        if isinstance(time_offset, bool) or not isinstance(time_offset, (int, float)):
            raise TypeError("timeOffset must be a number.")
        if not math.isfinite(time_offset):
            raise ValueError("timeOffset must be a finite number.")
        if not isinstance(create_layers, bool):
            raise TypeError("createLayers must be a bool.")
        self._convert_time(0.0, timing)
        return {"mode": mode, "timeOffset": float(time_offset), "timing": timing, "createLayers": create_layers}

    def _require_data(self, data):
        """``curves``・``layers`` の形を確かめる。

        Args:
            data (dict): 持たせる前のデータ。

        Raises:
            ValueError: データの形が正しくない場合。
        """
        time_range = data.get("timeRange")
        if time_range is not None:
            try:
                _require_time_range(time_range)
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid timeRange in animation data: {time_range!r}") from error
        root = data.get("rootLayer")
        if root is not None and not isinstance(root, str):
            raise ValueError(f"Invalid rootLayer in animation data: {root!r}")
        layers = data.get("layers")
        curves = data.get("curves")
        if not isinstance(layers, list) or not isinstance(curves, list):
            raise ValueError("Animation data requires 'layers' and 'curves' lists.")
        names = []
        for layer in layers:
            _require_layer(layer, names)
            names.append(layer["name"])
        for entry in curves:
            if not isinstance(entry, dict) or set(entry) != {"plug", "layer", "curve"}:
                raise ValueError(f"Invalid animation curve entry: {entry!r}")
            plugRef(entry["plug"])
            if entry["layer"] is not None and entry["layer"] not in names:
                raise ValueError(f"An animation curve refers to an unknown layer: {entry['layer']!r}")
            requireCurve(entry["curve"])
            if not isTimeInput(entry["curve"]["curveType"]):
                raise ValueError(f"Animation curves must have time input: {entry['curve']['curveType']!r}")

    def _validate(self, mapping, report, options):
        """見つからないノード・アトリビュートを記録する。

        Args:
            mapping (NameMapping): 名前の対応づけ。
            report (Report): 記録先。
            options (dict): 使わない。
        """
        for entry in self._data["curves"]:
            _resolve_plug(entry, mapping, report)

    def _apply(self, mapping, report, options):
        """保存したカーブを順に書き込む。

        作ったレイヤーのロックは、最後に保存した状態へ戻す。

        Args:
            mapping (NameMapping): 名前の対応づけ。
            report (Report): 記録先。
            options (dict): mode・timeOffset・timing・createLayers。
        """
        mode, offset = options["mode"], options["timeOffset"]
        scale = self._convert_time(1.0, options["timing"])
        time_range = self._data["timeRange"]
        if time_range is not None:
            time_range = (time_range[0] * scale + offset, time_range[1] * scale + offset)
        layers = _LayerResolver(self._data["layers"], options["createLayers"])
        for entry in self._data["curves"]:
            plug = _resolve_plug(entry, mapping, report)
            if plug is None:
                continue
            name = str(plug)
            saved = entry["curve"]
            kind = outputKind(saved["curveType"])
            keys = transformKeys(saved["keys"], scale, offset, scale if kind == "T" else 1.0)
            if cmds.getAttr(name, lock=True):
                report.addSkipped(name, "locked")
                continue
            layer = None
            if entry["layer"] is not None:
                layer, reason = layers.resolve(entry["layer"])
                if layer is None:
                    report.addSkipped(name, reason)
                    continue
            curve, reason, created = _target_curve(name, layer, keys)
            if curve is None:
                if reason:
                    report.addSkipped(name, reason)
                continue
            curve_type = cmds.nodeType(curve)
            if outputKind(curve_type) != kind or not isTimeInput(curve_type):
                report.addSkipped(name, f"curve type {curve_type} does not match {saved['curveType']}")
                continue
            settings = saved
            existing = []
            if mode != "replace" and not created:
                current = readCurve(curve)
                existing = current["keys"]
                if existing:
                    settings = current
            writeCurve(curve, settings, mergeKeys(existing, keys, mode, time_range))
        layers.restoreLocks()


class _LayerResolver:
    """保存したレイヤー名を、シーンのアニメーションレイヤーへ対応づける(必要なら作る)。"""

    def __init__(self, layers, create):
        """保存したレイヤーの設定を覚えておく。

        Args:
            layers (list[dict]): 保存したレイヤーの設定(親が先に並ぶ)。
            create (bool): Trueなら、見つからないレイヤーを作る。
        """
        self._settings = {layer["name"]: layer for layer in layers}
        self._create = create
        self._resolved = {}
        self._locks = []

    def resolve(self, name):
        """レイヤー名に対応するシーンのレイヤーを返す。

        Args:
            name (str): 保存したレイヤー名。

        Returns:
            tuple[str | None, str]: レイヤー名と、使えない場合の理由。
        """
        if name not in self._resolved:
            self._resolved[name] = self._find_or_create(name)
        return self._resolved[name]

    def restoreLocks(self):
        """作ったレイヤーのうち、保存したときにロックされていたものをロックする。"""
        for layer in self._locks:
            cmds.animLayer(layer, edit=True, lock=True)

    def _find_or_create(self, name):
        """シーンにあるレイヤーを使うか、保存した設定で作る。

        Args:
            name (str): 保存したレイヤー名。

        Returns:
            tuple[str | None, str]: レイヤー名と、使えない場合の理由。
        """
        if cmds.objExists(name) and cmds.nodeType(name) == "animLayer":
            if cmds.animLayer(name, query=True, lock=True):
                return None, f"animation layer {name} is locked"
            return name, ""
        if not self._create:
            return None, f"animation layer {name} not found"
        settings = self._settings[name]
        flags = {}
        if settings["parent"] is not None:
            parent, reason = self.resolve(settings["parent"])
            if parent is None:
                return None, reason
            flags["parent"] = parent
        layer = cmds.animLayer(name, override=settings["override"], passthrough=settings["passthrough"], weight=settings["weight"], **flags)
        for flag in ("mute", "solo"):
            if settings[flag]:
                cmds.animLayer(layer, edit=True, **{flag: True})
        for attribute in _LAYER_ENUMS:
            names = cmds.attributeQuery(attribute, node=layer, listEnum=True)[0].split(":")
            if settings[attribute] in names:
                cmds.setAttr(layer + "." + attribute, names.index(settings[attribute]))
        if settings["lock"]:
            self._locks.append(layer)
        return layer, ""


def _require_time_range(time):
    """時刻の範囲を確かめる。

    Args:
        time (object): Noneか ``(start, end)``。

    Returns:
        tuple[float, float] | None: 範囲。

    Raises:
        TypeError: 2つの数値の並びでない場合。
        ValueError: 有限な値でない場合、または開始が終了より大きい場合。
    """
    if time is None:
        return None
    if not isinstance(time, (list, tuple)) or len(time) != 2 or any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in time):
        raise TypeError("time must be None or a (start, end) pair of numbers.")
    start, end = float(time[0]), float(time[1])
    if not (math.isfinite(start) and math.isfinite(end)):
        raise ValueError("time must be finite numbers.")
    if start > end:
        raise ValueError(f"The start of time must not be greater than the end: {time!r}")
    return start, end


def _require_layer(layer, names):
    """保存したレイヤーの設定の形を確かめる。

    Args:
        layer (object): レイヤーの設定。
        names (list[str]): このレイヤーより前に出てきたレイヤー名(親は先に出てくる)。

    Raises:
        ValueError: 形や型が正しくない場合。
    """
    expected = {"name", "parent", "lock"} | set(_LAYER_FLAGS) | set(_LAYER_ENUMS)
    if not isinstance(layer, dict) or set(layer) != expected:
        raise ValueError(f"Invalid animation layer data: {layer!r}")
    if not isinstance(layer["name"], str) or not layer["name"] or layer["name"] in names:
        raise ValueError(f"Invalid animation layer name: {layer['name']!r}")
    if layer["parent"] is not None and layer["parent"] not in names:
        raise ValueError(f"The parent of an animation layer must come before it: {layer['parent']!r}")
    weight = layer["weight"]
    if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight):
        raise ValueError(f"Invalid animation layer weight: {weight!r}")
    for flag in ("lock", "mute", "solo", "override", "passthrough"):
        if not isinstance(layer[flag], bool):
            raise ValueError(f"Animation layer {flag} must be a bool: {layer[flag]!r}")
    for attribute in _LAYER_ENUMS:
        if not isinstance(layer[attribute], str):
            raise ValueError(f"Animation layer {attribute} must be a string: {layer[attribute]!r}")


def _layer_members():
    """アニメーションレイヤーに入ったアトリビュートを、ノードの完全パスごとに集める。

    Returns:
        dict[str, list[str]]: ノードの完全パスと、アトリビュートのパスの並び(重複なし)。
            レイヤーが無ければ空の辞書。
    """
    members = {}
    for layer in cmds.ls(type="animLayer") or []:
        for plug in cmds.animLayer(layer, query=True, attribute=True) or []:
            node, _, attribute = plug.partition(".")
            full = (cmds.ls(node, long=True) or [node])[0]
            attributes = members.setdefault(full, [])
            if attribute not in attributes:
                attributes.append(attribute)
    return members


def _node_curves(full, layered, root):
    """ノードのアトリビュートにつながる、入力が時間のカーブを集める。

    Args:
        full (str): ノードの完全パス。
        layered (list[str]): アニメーションレイヤーに入ったアトリビュートのパス。
        root (str | None): ルートレイヤー名。

    Returns:
        list[tuple[str, str | None, str]]: (アトリビュートのパス, レイヤー名(ベースはNone), カーブ名)。
    """
    result = []
    pairs = cmds.listConnections(full, source=True, destination=False, connections=True, plugs=True, skipConversionNodes=True) or []
    for destination, source in zip(pairs[::2], pairs[1::2]):
        attribute = destination.partition(".")[2]
        if attribute in layered:
            continue
        curve = source.partition(".")[0]
        if cmds.nodeType(curve).startswith("animCurveT"):
            result.append((attribute, None, curve))
    for attribute in layered:
        plug = full + "." + attribute
        affected = cmds.animLayer([plug], query=True, affectedLayers=True) or []
        # affectedLayersは上のレイヤーから返すので、ベース→下のレイヤーの順に並べ直す。
        for layer in reversed(affected):
            for curve in cmds.animLayer(layer, query=True, findCurveForPlug=plug) or []:
                if cmds.nodeType(curve).startswith("animCurveT"):
                    result.append((attribute, None if layer == root else layer, curve))
                    break
    return result


def _capture_layers(used, root):
    """使ったレイヤーとその親の設定を返す。

    ルートのレイヤーは除く。親が先に来る順に並べる。

    Args:
        used (list[str]): カーブを保存したレイヤー名。
        root (str | None): ルートレイヤー名。

    Returns:
        list[dict]: レイヤーの設定。
    """
    needed = set()
    for name in used:
        layer = name
        while layer and layer != root and layer not in needed:
            needed.add(layer)
            layer = cmds.animLayer(layer, query=True, parent=True)
    result = []
    pending = list(cmds.animLayer(root, query=True, children=True) or []) if root else []
    while pending:
        layer = pending.pop(0)
        children = cmds.animLayer(layer, query=True, children=True) or []
        pending = list(children) + pending
        if layer not in needed:
            continue
        parent = cmds.animLayer(layer, query=True, parent=True)
        settings = {"name": layer, "parent": None if parent in (None, root) else parent, "lock": bool(cmds.animLayer(layer, query=True, lock=True))}
        for flag in _LAYER_FLAGS:
            value = cmds.animLayer(layer, query=True, **{flag: True})
            settings[flag] = float(value) if flag == "weight" else bool(value)
        for attribute in _LAYER_ENUMS:
            settings[attribute] = cmds.getAttr(layer + "." + attribute, asString=True)
        result.append(settings)
    return result


def _resolve_plug(entry, mapping, report):
    """カーブを書くPlugを探し、見つからなければreportへ記録する。

    Args:
        entry (dict): カーブの項目。
        mapping (NameMapping): 名前の対応づけ。
        report (Report): 記録先。

    Returns:
        Plug | None: 見つかったPlug。
    """
    ref = plugRef(entry["plug"])
    plug = ref.resolve(mapping)
    if plug is None:
        node_missing = ref.node.resolve(mapping) is None
        name = mapping.convert(ref.node.name)
        report.addMissing(name if node_missing else name + "." + ref.attribute)
    return plug


def _target_curve(plug, layer, keys):
    """Plug(とレイヤー)のカーブを探す。無ければ、Mayaでキーを打って作る。

    Args:
        plug (str): 書き込むPlugの名前。
        layer (str | None): レイヤー名。Noneならベース(レイヤーに入っていなければ、直接つながるカーブ)。
        keys (list[dict]): 書くキー。空で、カーブも無ければ何もしない。

    Returns:
        tuple[str | None, str, bool]: (カーブ名, 使えない場合の理由(何もしない場合は空文字列),
            ここで作ったカーブならTrue)。
    """
    sources = cmds.listConnections(plug, source=True, destination=False, skipConversionNodes=True) or []
    source_type = cmds.nodeType(sources[0]) if sources else None
    if source_type is not None and not source_type.startswith(("animCurveT", "animBlendNode")):
        return None, f"connected to {source_type}", False
    if layer is None and source_type is not None and source_type.startswith("animCurveT"):
        return sources[0], "", False
    if layer is None and source_type is not None:
        # レイヤーに入ったアトリビュートのベースは、ルートレイヤーのカーブになる。
        layer = cmds.animLayer(query=True, root=True)
    if layer is not None:
        if layer not in (cmds.animLayer([plug], query=True, affectedLayers=True) or []):
            cmds.animLayer(layer, edit=True, attribute=plug)
        curves = cmds.animLayer(layer, query=True, findCurveForPlug=plug) or []
        if curves:
            return curves[0], "", False
    if not keys:
        return None, "", False
    flags = {"animLayer": layer} if layer is not None else {}
    cmds.setKeyframe(plug, time=keys[0]["input"], **flags)
    if layer is not None:
        curves = cmds.animLayer(layer, query=True, findCurveForPlug=plug) or []
    else:
        curves = cmds.listConnections(plug, source=True, destination=False, skipConversionNodes=True, type="animCurve") or []
    if not curves:
        return None, "Maya did not create an animation curve", False
    return curves[0], "", True

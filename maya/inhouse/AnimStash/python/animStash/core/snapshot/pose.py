"""ノードのローカルなアトリビュートの値(ポーズ)を保存・復元する。"""

import math

import maya.api.OpenMaya as om2
import maya.cmds as cmds

import mlib
from mlib.json import NameMapping, NodeRef

from .base import Report, Snapshot, nodeData, nodeRef, requireNodes


class PoseSnapshot(Snapshot):
    """キーを打てるアトリビュートと、チャンネルボックスに表示されるアトリビュートの値を持つ。

    値はスカラー(数値・bool・enumの番号)だけを扱う。mlibの既定の単位(角度は度、距離はcm)で保存するので、
    保存したとき・適用するときのUIの単位には左右されない。

    ロックされたアトリビュートや、接続されているアトリビュートも保存する。適用するときに書けないものは、
    飛ばして報告する。適用してもキーは打たない。ワールド空間は扱わない。

    ``apply`` は、保存した値を、対応づけたノードのアトリビュートへ書き戻す。

    1回のUndoにまとめる。キーは打たない。書き戻せないものは飛ばして記録し、最後にまとめて警告する。
    見つからないノードは ``missing`` に、ロック・入力接続(アニメカーブを含む)のあるアトリビュートと
    対象に無いアトリビュートは ``skipped`` に記録する。

    データの形::

        {"nodes": [{"node": {<NodeRef>}, "attrs": {"translateX": 1.0, "rotateY": 45.0, ...}}, ...]}

    Examples:
        >>> pose = PoseSnapshot.capture(mlib.ls(type="joint"))
        >>> pose.save("pose.json")
        >>> PoseSnapshot.load("pose.json").apply(namespaceMap={"chrA": "chrB"})
    """

    FORMAT = "mlib.pose"
    VERSION = 1

    @classmethod
    def capture(cls, nodes):
        """ノードのアトリビュートの今の値を取得する。

        対象は、キーを打てるアトリビュートと、チャンネルボックスに表示されるアトリビュート。
        ユーザー定義アトリビュートも含む。値がスカラーでないものは保存しない。
        値が有限でない(NaN・無限大)アトリビュートは、保存できないので警告して省く。
        同じノードを何回か指定した場合は、最初の1回だけ記録する。

        Args:
            nodes (Iterable[Node | str]): 対象のノード。Nodeや名前を1つだけ渡してもよい。

        Returns:
            PoseSnapshot: 取得した値を持つ新しいインスタンス。

        Raises:
            TypeError: nodesがノードでもその並びでもない場合。
            RuntimeError: ノードが無い場合。
        """
        entries = []
        seen = set()
        for node in requireNodes(nodes):
            full = node.getName(full=True)
            if full in seen:
                continue
            seen.add(full)
            entries.append({"node": nodeData(NodeRef.capture(node)), "attrs": _capture_pose_attributes(node)})
        return cls({"nodes": entries})

    def apply(self, *, nameMap=None, replace=None, namespaceMap=None, weight=1.0, key=False):
        """保存した値を、対応づけたノードのアトリビュートへ書き戻す。

        1回のUndoにまとめる。書き戻せないものは飛ばして記録し、最後にまとめて警告する。

        Args:
            nameMap (dict[str, str] | None): 名前空間を除いた名前の対応表。既定はNone。
            replace (Iterable[tuple[str, str]] | None): 順に当てる文字列の置き換え。既定はNone。
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。
            weight (float): 今の値から保存した値へ寄せる割合。1.0でそのまま、0.5で半分。0未満・1より大きい値も渡せる。
                整数・bool・enumの値は、1.0以上のときだけ書く。既定は1.0。
            key (bool): Trueなら、書いたアトリビュートへ現在の時刻でキーを打つ。既定はFalse。

        Returns:
            Report: 適用の結果。

        Raises:
            TypeError: weightが数値でない場合、またはkeyがboolでない場合。
            ValueError: weightが有限な値でない場合。
        """
        return self._run_apply({"nameMap": nameMap, "replacements": replace, "namespaceMap": namespaceMap}, _apply_options(weight, key))

    def blend(self, *, nameMap=None, replace=None, namespaceMap=None):
        """割合を変えながら何度も書くための :class:`PoseBlend` を返す(スライダーでの試し用)。

        Args:
            nameMap (dict[str, str] | None): 名前空間を除いた名前の対応表。既定はNone。
            replace (Iterable[tuple[str, str]] | None): 順に当てる文字列の置き換え。既定はNone。
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。

        Returns:
            PoseBlend: 今の値を覚えた、書き込みの用意。
        """
        report = Report()
        plan = self._plan(NameMapping(nameMap=nameMap, replacements=replace, namespaceMap=namespaceMap), report)
        return PoseBlend(plan, report)

    def restricted(self, nodes, *, nameMap=None, replace=None, namespaceMap=None):
        """貼る先が ``nodes`` に入っている項目だけを持つ、新しいインスタンスを返す。

        Args:
            nodes (Iterable[Node | str]): 貼る先として残すノード。
            nameMap (dict[str, str] | None): 名前空間を除いた名前の対応表。既定はNone。
            replace (Iterable[tuple[str, str]] | None): 順に当てる文字列の置き換え。既定はNone。
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。

        Returns:
            PoseSnapshot: 絞り込んだ新しいインスタンス。
        """
        mapping = NameMapping(nameMap=nameMap, replacements=replace, namespaceMap=namespaceMap)
        allowed = {node.getName(full=True) for node in requireNodes(nodes)}
        entries = []
        for entry in self._data["nodes"]:
            node = nodeRef(entry["node"]).resolve(mapping)
            if node is not None and node.getName(full=True) in allowed:
                entries.append(entry)
        return type(self)({"nodes": entries}, fps=self._fps)

    def mirrored(self, table):
        """左右を入れ替えて貼るためのデータと、名前の対応表を返す。

        反転するアトリビュートの値の符号を変えた新しいインスタンスと、``apply`` の ``nameMap`` に渡す
        左右の名前の対応表を返す。中心のノード(反対側の名前が無いもの)は、同じノードへ符号だけを変えて貼る。

        Args:
            table (MirrorTable): 左右の名前の決まりと、反転するアトリビュート。

        Returns:
            tuple[PoseSnapshot, dict[str, str]]: (符号を変えたインスタンス, 名前空間を除いた名前の対応表)。
        """
        entries = []
        names = {}
        for entry in self._data["nodes"]:
            base = entry["node"]["name"].rpartition("|")[2].rpartition(":")[2]
            opposite = table.oppositeName(base)
            if opposite is not None:
                names[base] = opposite
            inverted = set(table.invertedAttributes(base))
            attrs = {name: (-value if name in inverted and not isinstance(value, bool) else value) for name, value in entry["attrs"].items()}
            entries.append({"node": entry["node"], "attrs": attrs})
        return type(self)({"nodes": entries}, fps=self._fps), names

    def names(self):
        """保存してあるノードの名前(名前空間つき)を返す。

        Returns:
            list[str]: ノードの名前。
        """
        return [entry["node"]["name"] for entry in self._data["nodes"]]

    def _require_data(self, data):
        """``nodes`` のそれぞれの項目が、ノードの参照とスカラー値の辞書を持つか確かめる。

        Args:
            data (dict): 持たせる前のデータ。

        Raises:
            ValueError: データの形が正しくない場合。
        """
        entries = data.get("nodes")
        if not isinstance(entries, list):
            raise ValueError("Pose data requires a 'nodes' list.")
        for entry in entries:
            if not isinstance(entry, dict) or not isinstance(entry.get("attrs"), dict):
                raise ValueError(f"Invalid pose entry: {entry!r}")
            nodeRef(entry.get("node"))
            for name, value in entry["attrs"].items():
                if not isinstance(name, str) or not name:
                    raise ValueError(f"Invalid attribute name in pose data: {name!r}")
                if not isinstance(value, (bool, int, float)):
                    raise ValueError(f"Pose values must be numbers or bool: {name!r}={value!r}")

    def _validate(self, mapping, report, options):
        """見つからないノードと、書けないアトリビュートを記録する。

        Args:
            mapping (NameMapping): 名前の対応づけ。
            report (Report): 記録先。
            options (dict): 使わない。
        """
        self._plan(mapping, report)

    def _apply(self, mapping, report, options):
        """書けるアトリビュートへ値を書き込む。

        飛ばすものは :meth:`_validate` で記録してあるので、ここでは書き込みに失敗したものだけを記録する。

        Args:
            mapping (NameMapping): 名前の対応づけ。
            report (Report): 記録先。
            options (dict): weight・key。
        """
        blend = PoseBlend(self._plan(mapping, Report()), report)
        blend.set(options.get("weight", 1.0))
        if options.get("key"):
            blend.setKeys()

    def _plan(self, mapping, report):
        """書き込む (Plug, 値) を集める。

        見つからないものと書けないものは、reportへ記録する。

        Args:
            mapping (NameMapping): 名前の対応づけ。
            report (Report): 記録先。

        Returns:
            list[tuple[Plug, object]]: 書き込める組。
        """
        writes = []
        for entry in self._data["nodes"]:
            ref = nodeRef(entry["node"])
            node = ref.resolve(mapping)
            if node is None:
                report.addMissing(mapping.convert(ref.name))
                continue
            for name, value in entry["attrs"].items():
                plug = _find_plug(node, name)
                label = node.getName() + "." + name
                if plug is None:
                    report.addSkipped(label, "attribute not found")
                    continue
                reason = _block_reason(plug.mplug())
                if reason:
                    report.addSkipped(label, reason)
                    continue
                writes.append((plug, value))
        return writes


class PoseBlend:
    """今の値と保存した値の間を、割合を変えながら書く。

    作ったときの値を覚えておき、:meth:`set` を何度呼んでも、その値から保存した値への割合で書く。
    Undoのまとめは呼び出し側が行う。
    """

    def __init__(self, plan, report):
        """書き込む組を受け取り、今の値を覚える。

        Args:
            plan (list[tuple[Plug, object]]): 書き込める (Plug, 保存した値)。
            report (Report): 書けなかったものの記録先。
        """
        self._report = report
        self._entries = []
        for plug, value in plan:
            try:
                self._entries.append((plug, plug.get(), value))
            except (RuntimeError, TypeError, ValueError) as error:
                report.addSkipped(plug.getName(), f"failed ({error})")

    @property
    def report(self):
        """Report: 見つからなかったもの・書けなかったもの。"""
        return self._report

    def set(self, weight):
        """覚えた値から保存した値へ、割合 ``weight`` で寄せた値を書く。

        Args:
            weight (float): 割合。0で元の値、1で保存した値。
        """
        for plug, start, value in self._entries:
            _write_plug(plug, _blend(start, value, weight), self._report)

    def setKeys(self):
        """書き込み先のアトリビュートへ、現在の時刻でキーを打つ。"""
        for plug, _start, _value in self._entries:
            try:
                cmds.setKeyframe(str(plug))
            except RuntimeError as error:
                self._report.addSkipped(plug.getName(), f"key failed ({error})")


def _apply_options(weight, key):
    """applyの、ポーズだけの指定を確かめて辞書にする。

    Raises:
        TypeError: weightが数値でない場合、またはkeyがboolでない場合。
        ValueError: weightが有限な値でない場合。
    """
    if isinstance(weight, bool) or not isinstance(weight, (int, float)):
        raise TypeError("weight must be a number.")
    if not math.isfinite(weight):
        raise ValueError("weight must be a finite number.")
    if not isinstance(key, bool):
        raise TypeError("key must be a bool.")
    return {"weight": float(weight), "key": key}


def _blend(start, value, weight):
    """元の値から保存した値へ、割合で寄せた値を返す。整数・bool・enumは1.0以上のときだけ切り替える。"""
    if isinstance(value, (bool, int)) or isinstance(start, bool) or not isinstance(start, (int, float)):
        return value if weight >= 1.0 else start
    return start + (value - start) * weight


def _capture_pose_attributes(node):
    """キーを打てるアトリビュートと、チャンネルボックスに表示されるアトリビュートのスカラー値を集める。

    Args:
        node (Node): 対象のノード。

    Returns:
        dict[str, bool | int | float]: ロング名のアトリビュートのパスと値。listAttrの順に並ぶ。
    """
    name = node.getName(full=True)
    names = (cmds.listAttr(name, keyable=True) or []) + (cmds.listAttr(name, channelBox=True) or [])
    values = {}
    for attribute in names:
        plug = _find_plug(node, attribute)
        if plug is None or plug.mplug().isCompound or plug.mplug().isArray:
            continue
        path = _attribute_path(plug.mplug())
        if path in values:
            continue
        try:
            value = plug.get()
        except (RuntimeError, TypeError, ValueError):
            continue
        if isinstance(value, float) and not math.isfinite(value):
            mlib.logger.warning("PoseSnapshot: left out %s (the value is not finite: %r)", plug, value)
            continue
        if isinstance(value, (bool, int, float)):
            values[path] = value
    return values


def _find_plug(node, attribute):
    """ノードのアトリビュートを探す。

    Args:
        node (Node): 対象のノード。
        attribute (str): アトリビュートのパス。

    Returns:
        Plug | None: 見つかったPlug。無ければNone。
    """
    try:
        return node.getPlug(attribute)
    except (AttributeError, RuntimeError, ValueError):
        return None


def _attribute_path(mplug):
    """ロング名のアトリビュートのパスを返す。ノード名は含めない。

    Args:
        mplug (om2.MPlug): 対象のPlug。

    Returns:
        str: ``"translateX"``・``"weight[3]"`` など。
    """
    return mplug.partialName(includeNodeName=False, includeNonMandatoryIndices=True, includeInstancedIndices=True, useLongNames=True)


def _block_reason(mplug):
    """アトリビュートへ値を書けない理由を返す。

    自身と、コンパウンドアトリビュートの親と子について、ロックと入力接続(アニメカーブを含む)を調べる。

    Args:
        mplug (om2.MPlug): 対象のPlug。

    Returns:
        str | None: ``"locked"``・``"connected"``・``"not settable"``。書けるならNone。
    """
    related = [mplug]
    parent = mplug
    while parent.isChild:
        parent = parent.parent()
        related.append(parent)
    pending = [mplug]
    while pending:
        current = pending.pop()
        if current.isCompound:
            children = [current.child(index) for index in range(current.numChildren())]
            related.extend(children)
            pending.extend(children)
    if any(item.isLocked for item in related):
        return "locked"
    if any(item.isDestination for item in related):
        return "connected"
    if mplug.isFreeToChange() != om2.MPlug.kFreeToChange:
        return "not settable"
    return None


def _write_plug(plug, value, report):
    """値を書き込み、失敗したものをreportへ記録する。

    Args:
        plug (Plug): 書き込み先。
        value (object): mlibの既定の単位の値。
        report (Report): 記録先。
    """
    try:
        plug.set(value)
    except (RuntimeError, TypeError, ValueError) as error:
        report.addSkipped(plug.getName(), f"failed ({error})")

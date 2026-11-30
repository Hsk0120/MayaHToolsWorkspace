"""キーの時間の操作(前後へ動かす・間を空ける/詰める・キーをそろえる)と、値のリセット・全体への反映。"""

import json
import math

import maya.cmds as cmds

import mlib
from mlib.common import Time
from mlib.decorator import undoChunk

from . import keys


@undoChunk("animBarNudgeKeys")
def nudgeKeys(frames, everything=False):
    """選んだキー(無ければ選んだノードの現在時刻のキー)を前後へ動かす。

    Args:
        frames (float): 動かすフレーム数。負は前へ。
        everything (bool): Trueは選択に関係なく、シーンの全カーブの現在時刻のキーを動かす。

    Returns:
        int: 動かしたキーの数。
    """
    frames = float(frames)
    if everything:
        now = Time.getCurrent()
        moves = []
        for curve in mlib.ls(type="animCurve"):
            if not curve.isTimeInput():
                continue
            index = keys.keyIndexAt(curve, now)
            if index is not None:
                moves.append((curve, [index]))
    else:
        moves = [(target.curve, target.indices) for target in keys.targets()]
    count = 0
    for curve, indices in moves:
        if _collides(curve, indices, frames):
            # 隣のキーにぶつかる量は、そのカーブを動かさない(Mayaは直前の端数の時刻で止めてしまうため)。
            continue
        # 選んだキーは一緒に動かす。
        curve.getKeyframes(indices).move(timeOffset=frames)
        count += len(indices)
    if count and not everything and not keys.graphEditorKeys() and keys.timelineRange() is None:
        Time.setCurrent(Time.getCurrent() + frames)
    return count


def _collides(curve, indices, frames):
    """選んだキーを動かすと、選んでいない隣のキーと同じ時刻か、それを越えるかを返す。

    Args:
        curve (AnimCurve): カーブ。
        indices (Iterable[int]): 動かすキーの番号。
        frames (float): 動かすフレーム数。

    Returns:
        bool: ぶつかるならTrue。
    """
    inputs = curve.getKeyInputs()
    chosen = set(indices)
    for index in chosen:
        neighbor = index + 1 if frames > 0 else index - 1
        if neighbor in chosen or not 0 <= neighbor < len(inputs):
            continue
        moved = inputs[index] + frames
        if (frames > 0 and moved >= inputs[neighbor] - keys.TIME_EPSILON) or                 (frames < 0 and moved <= inputs[neighbor] + keys.TIME_EPSILON):
            return True
    return False


@undoChunk("animBarInsertFrames")
def insertFrames(frames, nodes=None):
    """現在時刻より後ろのキーを動かし、間を空ける(負は詰める)。

    Args:
        frames (float): 空けるフレーム数。負は詰める(詰めた先にキーがあれば止める)。
        nodes (Iterable[Node] | None): 対象。Noneは選択。

    Returns:
        int: 動かしたカーブの数。

    Raises:
        ValueError: 詰めると現在時刻より前のキーと重なる場合(何も変えない)。
    """
    frames = float(frames)
    now = Time.getCurrent()
    nodes = keys.selectedNodes() if nodes is None else list(nodes)
    curves = []
    for node in nodes:
        for plug in keys.animatedPlugs(node, channelBox=False):
            curve = keys.animCurveOf(plug)
            inputs = curve.getKeyInputs()
            after = [value for value in inputs if value > now + keys.TIME_EPSILON]
            if not after:
                continue
            before = [value for value in inputs if value <= now + keys.TIME_EPSILON]
            if frames < 0 and before and min(after) + frames <= max(before) + keys.TIME_EPSILON:
                raise ValueError("Removing {} frames would overlap the key at frame {}".format(-frames, max(before)))
            curves.append(curve)
    for curve in curves:
        last = max(curve.getKeyInputs())
        curve.getKeyframes(time=(now + keys.TIME_EPSILON, last)).move(timeOffset=frames)
    return len(curves)


@undoChunk("animBarShareKeys")
def shareKeys(nodes=None, selectedOnly=False):
    """選んだノードのキーの時刻をそろえ、どのノードにも同じ時刻のキーを打つ(値は変えない)。

    Args:
        nodes (Iterable[Node] | None): 対象。Noneは選択。
        selectedOnly (bool): TrueはGraph Editorで選んだキーの時刻だけをそろえる。

    Returns:
        int: 打ったキーの数。
    """
    nodes = keys.selectedNodes() if nodes is None else list(nodes)
    times = keys.keyTimesOf(nodes, selectedOnly=selectedOnly)
    count = 0
    for node in nodes:
        plugs = keys.animatedPlugs(node, channelBox=False)
        for plug in plugs:
            curve = keys.animCurveOf(plug)
            existing = curve.getKeyInputs()
            for time in times:
                if all(abs(time - value) > keys.TIME_EPSILON for value in existing):
                    # insert で、その時刻のカーブの値のままキーを足す(今の値で打つとカーブの形が変わる)。
                    plug.setKey(time=time, insert=True)
                    count += 1
    return count


@undoChunk("animBarResetValues")
def resetValues(nodes=None, attributes=None, key=None):
    """選んだノードのアトリビュートを既定値へ戻す。

    nodes・attributes を省き、Graph Editor でキーを選んでいれば、選んだキーの値を既定値にする
    (接線型は保つ)。

    Args:
        nodes (Iterable[Node] | None): 対象。Noneは選択。
        attributes (Iterable[str] | None): 戻すアトリビュート名(``"translate"`` 等の親も可)。Noneはキー可能な全部
            (Channel Boxで選んでいればそれだけ)。
        key (bool | None): Trueは戻した値にキーを打つ。Noneはアニメーションのあるアトリビュートだけ打つ。

    Returns:
        int: 戻したアトリビュートの数(選んだキーを戻した場合はキーの数)。
    """
    if nodes is None and attributes is None:
        selected = keys.graphEditorKeys()
        if selected:
            count = 0
            for curve, indices in selected.items():
                plug = keys.drivenPlug(curve)
                if plug is None:
                    continue
                curve.getKeyframes(indices).setValue(keys.defaultValue(plug))
                count += len(indices)
            return count
    nodes = keys.selectedNodes() if nodes is None else list(nodes)
    now = Time.getCurrent()
    count = 0
    for node in nodes:
        plugs = keys.keyablePlugs(node)
        if attributes is not None:
            wanted = set(attributes)
            plugs = [plug for plug in plugs if plug.getAttributeName() in wanted or
                     (plug.getParent() is not None and plug.getParent().getAttributeName() in wanted)]
        for plug in plugs:
            plug.reset()
            if key or (key is None and keys.animCurveOf(plug) is not None):
                plug.setKey(time=now)
            count += 1
    return count


def inspectResetKeys():
    """Graph Editorで選んだリセット対象のカーブ、入力値、接続先と既定値を返す。"""
    rows = []
    for curve, indices in keys.graphEditorKeys().items():
        plug = keys.drivenPlug(curve)
        if plug is None:
            continue
        path = plug.getNode().getName(full=True) + "." + plug.getAttributeName()
        inputs = curve.getKeyframes(indices).getValues(readInput=True)
        rows.append((curve.getName(), path, inputs, plug.getDefault(uiUnits=True)))
    return rows


def inspectResetDefaults(channelBoxOnly=False):
    """選択ノードのスカラーの定義値(UI単位)と入力状態を照会する。"""
    rows = []
    for kind, path, source, locked in keys.inspectChannels(channelBoxOnly=channelBoxOnly):
        plug = mlib.getPlug(path)
        default = plug.getDefault(uiUnits=True)
        rows.append((path, default, kind, source, locked))
    return rows


def inspectPublishedDefaults():
    """公開ポートの宣言、既定値(UI単位)、実入力とロック状態を照合する。"""
    rows, unavailable = [], {}
    for root in cmds.ls(selection=True, long=True, type="transform") or []:
        ports, missing, channels = keys.inspectPublishedChannels([root])
        unavailable.update(missing)
        plug = root + ".mlrigChannelDefaults"
        captured = json.loads(cmds.getAttr(plug)) if cmds.objExists(plug) else {}
        if not isinstance(captured, dict):
            raise ValueError("Invalid published defaults on " + root)
        for path, roles in ports.items():
            label = ", ".join(f"{role} ({kind})" for role, kind in roles)
            if path not in channels:
                unavailable[path] = label + ": Not a keyable scalar"
                continue
            values = [captured[role] for role, _ in roles if role in captured]
            if any(not isinstance(v, (int, float)) or not math.isfinite(v) or v != values[0] for v in values):
                unavailable[path] = label + ": Invalid or conflicting saved defaults"
                continue
            kind, _, source, locked = channels[path]
            default = values[0] if values else mlib.getPlug(path).getDefault(uiUnits=True)
            rows.append((path, default, kind, source, locked, label))
    return rows, unavailable


@undoChunk("animBarTransformAll")
def transformAll(nodes=None):
    """現在時刻で変えた値の差を、そのアトリビュートの全キーへ足す(ポーズの変更をアニメーション全体へ反映)。

    現在時刻で値を変えてキーを打つ前に呼ぶ。カーブの現在時刻の値と、今の値の差だけ全キーを動かす。

    Args:
        nodes (Iterable[Node] | None): 対象。Noneは選択。

    Returns:
        int: 動かしたカーブの数。
    """
    nodes = keys.selectedNodes() if nodes is None else list(nodes)
    now = Time.getCurrent()
    count = 0
    for node in nodes:
        for plug in keys.animatedPlugs(node):
            curve = keys.animCurveOf(plug)
            value = plug.get()
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                continue
            delta = value - curve.evaluate(now)
            if abs(delta) > 1e-9:
                curve.getKeyframes().move(valueOffset=delta)
                count += 1
    return count



#: transformAll のトグルで覚えた値。{"time": 時刻, "values": [(Plug, 値, カーブの値), ...]}。
_transform_all = {"time": None, "values": []}


def startTransformAll(nodes=None):
    """transformAll のトグルを始め、今の値を覚える(この後にポーズを変え、:func:`finishTransformAll` で反映する)。

    自動キーで現在時刻にキーが打たれても、覚えた値との差を全キーへ足せる。

    Args:
        nodes (Iterable[Node] | None): 対象。Noneは選択。

    Returns:
        int: 値を覚えたアトリビュートの数。
    """
    nodes = keys.selectedNodes() if nodes is None else list(nodes)
    now = Time.getCurrent()
    values = []
    for node in nodes:
        for plug in keys.animatedPlugs(node):
            value = plug.get()
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                values.append((plug, float(value), keys.animCurveOf(plug).evaluate(now)))
    _transform_all.update(time=now, values=values)
    return len(values)


def isTransformAllActive():
    """transformAll のトグルの途中かを返す。

    Returns:
        bool: 値を覚えていればTrue。
    """
    return _transform_all["time"] is not None


def cancelTransformAll():
    """transformAll のトグルをやめる(何も変えない)。

    Returns:
        None: 値を返さない。
    """
    _transform_all.update(time=None, values=[])


@undoChunk("animBarTransformAll")
def finishTransformAll():
    """覚えた値と今の値の差を、そのアトリビュートの全キーへ足し、トグルを終える。

    覚えた時刻のキーが既に変わっていれば(自動キー・手で打った場合)、そのキーには足さない。

    Returns:
        int: 動かしたカーブの数。

    Raises:
        RuntimeError: :func:`startTransformAll` を呼んでいない場合。
        ValueError: 現在時刻が始めたときと違う場合(何も変えず、トグルも続ける)。
    """
    if not isTransformAllActive():
        raise RuntimeError("Transform all has not been started")
    time, values = _transform_all["time"], _transform_all["values"]
    if abs(Time.getCurrent() - time) > keys.TIME_EPSILON:
        # 時刻を動かすとキーを打っていない変更が消えるため、始めた時刻で反映する。
        raise ValueError("Go back to frame {:g} to apply transform all".format(time))
    cancelTransformAll()
    count = 0
    for plug, before, curve_before in values:
        if not plug.isValid():
            continue
        curve = keys.animCurveOf(plug)
        if curve is None:
            continue
        indices = list(range(curve.getKeyCount()))
        index = keys.keyIndexAt(curve, time)
        keyed = abs(curve.evaluate(time) - curve_before) > 1e-9
        # 覚えた時刻でカーブが変わっていればキーを打った後なので、カーブの変化を差にし、そのキーには足さない
        # (足すと二重になる)。変わっていなければ、キーを打たずに変えた値との差を使う。
        delta = curve.evaluate(time) - curve_before if keyed else plug.get() - before
        if abs(delta) <= 1e-9:
            continue
        if keyed and index is not None:
            indices.remove(index)
        if indices:
            curve.getKeyframes(indices).move(valueOffset=delta)
            count += 1
    return count

def previewSteppedBake(step, phase=0, span=None):
    """選択した1カーブの指定範囲を、2コマまたは3コマの位相で事前サンプリングする。"""
    if step not in (2, 3) or phase not in range(step):
        raise ValueError("Choose a 2 or 3 frame step and a phase within it.")
    span = span or keys.timelineRange() or Time.getRange()
    start, end = span
    if start >= end or not float(start).is_integer() or not float(end).is_integer():
        raise ValueError("Choose a range between two different whole frames.")
    plugs = [plug for node in keys.selectedNodes() for plug in keys.animatedPlugs(node)]
    if len(plugs) != 1:
        raise ValueError("Select one animated channel for the stepped bake.")
    curve = plugs[0].getAnimCurve()
    if curve is None or not curve.isTimeInput():
        raise ValueError("The channel must have one directly connected time curve.")
    driver = cmds.connectionInfo(curve.getName() + ".input", sourceFromDestination=True)
    if driver not in ("", "time1.outTime") or cmds.getAttr("time1.enableTimewarp"):
        raise ValueError("A time-warped curve cannot be baked here.")
    times = curve.getKeyInputs()
    if not times or start < times[0] or end > times[-1]:
        raise ValueError("The source keys must span the bake range.")
    samples = sorted({start, end, *range(int(start) + phase, int(end), step)})
    return curve, [(time, curve.evaluate(time)) for time in samples]


@undoChunk("animBarSteppedBake")
def applySteppedBake(curve, rows):
    """確認したサンプルを1回のUndoで書き、範囲の最後のキーから先の接線を保つ。"""
    start, end = rows[0][0], rows[-1][0]
    times = curve.getKeyInputs()
    for boundary in (start, end):
        if boundary not in times:
            cmds.setKeyframe(curve.getName(), time=boundary, insert=True)
    for index, time in reversed(list(enumerate(curve.getKeyInputs()))):
        if start < time < end:
            curve.getKeyframes(index).delete()
    for time, value in rows[:-1]:
        if time != start:
            curve.addKey(time, value)
        curve.getKeyframes(keys.keyIndexAt(curve, time)).setTangent(outTangentType="step")

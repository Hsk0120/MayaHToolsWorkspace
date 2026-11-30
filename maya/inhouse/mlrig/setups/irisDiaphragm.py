"""カメラの絞り(虹彩絞り)の羽根と駆動リングを、絞りの段数から求める標準DGを構築する。"""

import math

import mlib
from mlib.common.scalarGraph import ScalarGraph
from mlib.decorator import nativeUnits, undoTransaction

from mlrig.setups.twistDistribution import TwistDistribution

#: 羽根の縁が支点の円の接線になって駆動リングのピンが動かなくならないようにする、開口の半径の上限(支点の円の半径に対する割合)。
_MAX_OPEN = 0.98


class IrisDiaphragm(TwistDistribution):
    """絞りの段数1つで、絞り羽根と駆動リングを動かす標準DG。

    土台の空間(土台のtransformのローカル)で、光軸をZ、絞りの中心を原点とする。 ``count`` 枚の羽根の支点は半径 ``R`` の
    円の上に等間隔で並び、羽根のまっすぐな縁は支点を通る。縁が支点から中心への向きとなす角を ``φ`` とすると、
    中心から縁までの距離は ``R sin φ`` なので、開口は内接円の半径が ``d = R sin φ`` の正多角形になる。
    開口の半径は、全開の半径 ``maxRadius`` から ``stop`` 段絞った ``maxRadius × 2^(-stop / 2)`` (1段で面積が半分)を、
    最小・全開の半径で止めた値。止める前との差を ``excess`` へ出す。
    羽根のピン(支点から縁に沿って ``pinDistance`` )は駆動リングの放射状の溝に入り、リングはピンの向きだけ回る。
    フレームごとのPython・エクスプレッションは使わない。
    """

    @classmethod
    def evaluate(cls, stop, pivotRadius, maxRadius, minRadius, pinDistance, count):
        """開口の半径・超過・羽根の角度・リングの角度を計算する(DGと同じ式のPython版)。

        Args:
            stop (float): 全開から絞った段数。1段で開口の面積が半分になる。負は全開より大きい半径を求める。
            pivotRadius (float): 羽根の支点が並ぶ円の半径。
            maxRadius (float): 全開の開口の半径(内接円)。
            minRadius (float): 最小の開口の半径(内接円)。
            pinDistance (float): 支点から羽根のピンまでの距離。
            count (int): 羽根の枚数。

        Returns:
            tuple[float, float, float, float, float, float, float]: (開口の半径, 超過(止める前の半径 - 開口の半径),
            羽根の角度(度), 開口の多角形の頂点の半径, 全開に対する面積の比, 駆動リングの角度(度), ピンの半径)。
        """
        high = min(maxRadius, _MAX_OPEN * pivotRadius)
        low = min(minRadius, high)
        raw = maxRadius * 2.0 ** (-0.5 * stop)
        aperture = min(max(raw, low), high)
        along = math.sqrt(pivotRadius * pivotRadius - aperture * aperture)
        ratio = aperture / maxRadius
        return (aperture, raw - aperture, math.degrees(math.atan2(aperture, along)),
                aperture / math.cos(math.pi / count), ratio * ratio,
                math.degrees(math.atan2(-pinDistance * aperture, pivotRadius * pivotRadius - pinDistance * along)),
                math.sqrt(pivotRadius * pivotRadius - 2.0 * pinDistance * along + pinDistance * pinDistance))

    @classmethod
    @undoTransaction("mlrig.IrisDiaphragm.create")
    def create(cls, base=None, count=6, pivotRadius=4.0, maxRadius=3.0, minRadius=0.3, pinDistance=1.5,
               name="irisDiaphragm"):
        """絞りの計算containerを作る。

        Args:
            base (str | Node | None): 土台のtransform(絞りの中心。Zが光軸)。
                出力の行列はこのworldMatrixに追従する。Noneならワールド原点。
            count (int): 羽根の枚数(3〜32)。0枚目の支点は土台の+X、+Xから+Yへ等間隔に並ぶ。
            pivotRadius (float): 羽根の支点が並ぶ円の半径(cm、0より大きい)。
            maxRadius (float): 全開の開口の半径(cm。minRadiusより大きく、pivotRadiusより小さい)。
            minRadius (float): 最小の開口の半径(cm、0以上)。
            pinDistance (float): 支点から羽根のピンまでの距離(cm。0より大きく、pivotRadiusより小さい)。
            name (str): 一意なcontainer名。

        Returns:
            IrisDiaphragm: containerに stop(絞りの段数)・pivotRadius・maxRadius・minRadius・pinDistance(keyable)と、
                aperture・excess・vertexRadius・pinRadius・relativeArea・bladeAngle・ringAngle、
                ``blade<k>Matrix`` (支点が原点、+Xが縁の向き。閉じきると+Xが中心を向く)・ ``ringMatrix``
                (駆動リング。k枚目の溝は、ローカルの+XからZ軸まわりに ``360 k / count`` 度の放射線)の
                ワールド行列を持つ。

        Raises:
            ValueError: 枚数・半径・距離が不正な場合、baseがtransformでない場合、またはnameが既に存在する場合。

        Note:
            全体を内部単位(cm・radian)で組むので、UI単位を変えても自動の unitConversion は入らない。
            開口の半径は ``0.98 × pivotRadius`` でも止める(縁が支点の円の接線にならないようにする)。
        """
        if isinstance(count, bool) or not isinstance(count, int) or not 3 <= count <= 32:
            raise ValueError("count must be an integer between 3 and 32")
        for label, value in (("pivotRadius", pivotRadius), ("maxRadius", maxRadius), ("minRadius", minRadius),
                             ("pinDistance", pinDistance)):
            if isinstance(value, bool) or not math.isfinite(float(value)):
                raise ValueError(label + " must be a finite number")
        if pivotRadius <= 0.0:
            raise ValueError("pivotRadius must be greater than 0")
        if minRadius < 0.0:
            raise ValueError("minRadius must be 0 or more")
        if not minRadius < maxRadius < pivotRadius:
            raise ValueError("maxRadius must be greater than minRadius and smaller than pivotRadius")
        if not 0.0 < pinDistance < pivotRadius:
            raise ValueError("pinDistance must be greater than 0 and smaller than pivotRadius")
        if mlib.objExists(name):
            raise ValueError("IrisDiaphragm container already exists: " + name)
        if base is not None:
            base = mlib.Node(base)
            if not isinstance(base, mlib.Transform):
                raise ValueError("base must be a transform")
        with nativeUnits():
            graph = cls(mlib.createContainer(name=name))
            graph._build(base, count, float(pivotRadius), float(maxRadius), float(minRadius), float(pinDistance))
        return graph

    def _build(self, base, count, pivotRadius, maxRadius, minRadius, pinDistance):
        """createの本体(内部単位の中で呼ぶ)。

        Args:
            base (Node | None): 土台のtransform。
            count (int): 羽根の枚数。
            pivotRadius (float): 支点の円の半径(cm)。
            maxRadius (float): 全開の開口の半径(cm)。
            minRadius (float): 最小の開口の半径(cm)。
            pinDistance (float): 支点からピンまでの距離(cm)。
        """
        owner = self.container
        scalar = ScalarGraph(owner)
        owner.addAttr(longName="stop", attributeType="double", defaultValue=0.0, keyable=True)
        for attribute, value, minimum in (("pivotRadius", pivotRadius, 1e-4), ("maxRadius", maxRadius, 1e-4),
                                          ("minRadius", minRadius, 0.0), ("pinDistance", pinDistance, 0.0)):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=value, minValue=minimum,
                          keyable=True)
        lengths = ["aperture", "excess", "vertexRadius", "pinRadius"]
        angles = ["bladeAngle", "ringAngle"]
        matrices = ["blade%dMatrix" % index for index in range(count)] + ["ringMatrix"]
        for attribute in lengths:
            owner.addAttr(longName=attribute, attributeType="doubleLinear")
        owner.addAttr(longName="relativeArea", attributeType="double")
        for attribute in angles:
            owner.addAttr(longName=attribute, attributeType="doubleAngle")
        for attribute in matrices:
            owner.addAttr(longName=attribute, dataType="matrix")
        radius, full, pin = owner.getPlug("pivotRadius"), owner.getPlug("maxRadius"), owner.getPlug("pinDistance")

        # d = clamp(maxRadius × 2^(-stop / 2), min(minRadius, high), high)、high = min(maxRadius, 0.98 R)、excess = 止める前 - d
        raw = scalar.multiply("rawAperture", full, scalar.multiply(
            "stopFactor", 2.0, scalar.multiply("halfStop", owner.getPlug("stop"), -0.5), operation=3))
        limit = scalar.multiply("openLimit", radius, _MAX_OPEN)
        high = scalar.condition("highLimit", full, limit, limit, full)
        low = scalar.condition("lowLimit", owner.getPlug("minRadius"), high, high, owner.getPlug("minRadius"))
        stopClamp = self._node("clamp", "apertureClamp")
        raw.connectTo(stopClamp.getPlug("inputR"))
        low.connectTo(stopClamp.getPlug("minR"))
        high.connectTo(stopClamp.getPlug("maxR"))
        stopClamp.getPlug("outputR").connectTo(owner.getPlug("aperture"))
        aperture = owner.getPlug("aperture")
        scalar.sum("excessRaw", raw, aperture, subtract=True).connectTo(owner.getPlug("excess"))

        # 多角形の頂点の半径 d / cos(π / count)、面積の比 (d / maxRadius)^2
        scalar.multiply("vertexRaw", aperture, 1.0 / math.cos(math.pi / count)).connectTo(owner.getPlug("vertexRadius"))
        ratio = scalar.multiply("apertureRatio", aperture, full, operation=2)
        scalar.multiply("areaRaw", ratio, ratio).connectTo(owner.getPlug("relativeArea"))

        # 支点から縁の接点までの長さ c = sqrt(R^2 - d^2)。羽根の角度 φ = atan2(d, c)
        radiusSquared = scalar.multiply("radiusSquared", radius, radius)
        along = scalar.multiply("alongRoot", scalar.sum("alongSquared", radiusSquared, scalar.multiply(
            "apertureSquared", aperture, aperture), subtract=True), 0.5, operation=3)

        def angle(role, x, y, target):
            # +X から (x, y, 0) への、Z軸まわりの符号付きの角度。
            node = self._node("angleBetween", role)
            node.getPlug("vector1").set((1.0, 0.0, 0.0))
            x.connectTo(node.getPlug("vector2X"))
            y.connectTo(node.getPlug("vector2Y"))
            node.getPlug("vector2Z").set(0.0)
            node.getPlug("eulerZ").connectTo(owner.getPlug(target))

        angle("bladeRotation", along, aperture, "bladeAngle")

        # 0枚目のピン Q = (R - b c / R, -b d / R)。リングの角度 ψ = atan2(-b d, R^2 - b c)、ピンの半径 sqrt(R^2 - 2 b c + b^2)
        pinAlong = scalar.multiply("pinAlong", pin, along)
        angle("ringRotation", scalar.sum("ringX", radiusSquared, pinAlong, subtract=True),
              scalar.multiply("ringY", scalar.multiply("pinAperture", pin, aperture), -1.0), "ringAngle")
        pinSquared = scalar.sum("pinSquared", scalar.sum("pinReach", radiusSquared, scalar.multiply(
            "pinAlongTwice", pinAlong, 2.0), subtract=True), scalar.multiply("pinDistanceSquared", pin, pin))
        scalar.multiply("pinRoot", pinSquared, 0.5, operation=3).connectTo(owner.getPlug("pinRadius"))

        # 羽根(行ベクトル規約): blade_k = R_z(φ)・[R_z(π)・T(R, 0, 0)]・R_z(2π k / count)・base
        turn = self._node("composeMatrix", "bladeTurn")
        owner.getPlug("bladeAngle").connectTo(turn.getPlug("inputRotateZ"))
        mount = self._node("composeMatrix", "bladeMount")
        mount.getPlug("inputRotateZ").set(math.pi, unit="rad")
        radius.connectTo(mount.getPlug("inputTranslateX"))
        for index in range(count):
            sector = self._node("composeMatrix", "sector%d" % index)
            sector.getPlug("inputRotateZ").set(2.0 * math.pi * index / count, unit="rad")
            world = self._node("multMatrix", "blade%dWorld" % index)
            turn.getPlug("outputMatrix").connectTo(world.getPlug("matrixIn")[0])
            mount.getPlug("outputMatrix").connectTo(world.getPlug("matrixIn")[1])
            sector.getPlug("outputMatrix").connectTo(world.getPlug("matrixIn")[2])
            if base is not None:
                base.getPlug("worldMatrix")[0].connectTo(world.getPlug("matrixIn")[3])
            world.getPlug("matrixSum").connectTo(owner.getPlug("blade%dMatrix" % index))

        # 駆動リング: ring = R_z(ψ)・base
        ring = self._node("composeMatrix", "ringLocal")
        owner.getPlug("ringAngle").connectTo(ring.getPlug("inputRotateZ"))
        if base is None:
            ring.getPlug("outputMatrix").connectTo(owner.getPlug("ringMatrix"))
        else:
            world = self._node("multMatrix", "ringWorld")
            ring.getPlug("outputMatrix").connectTo(world.getPlug("matrixIn")[0])
            base.getPlug("worldMatrix")[0].connectTo(world.getPlug("matrixIn")[1])
            world.getPlug("matrixSum").connectTo(owner.getPlug("ringMatrix"))
        owner.setAttrFlags(lengths + ["relativeArea"] + angles + matrices, keyable=False)

    @property
    def count(self):
        """int: 羽根の枚数。"""
        count = 0
        while self.container.hasAttr("blade%dMatrix" % count):
            count += 1
        return count

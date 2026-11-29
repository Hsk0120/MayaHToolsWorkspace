"""マクファーソン・ストラット式サスペンションのロワアーム・ストラット・ナックルを、車輪の上下動から求める標準DGを構築する。"""

import math

import mlib
from mlib.common.scalarGraph import ScalarGraph
from mlib.decorator import nativeUnits, undoTransaction

from mlrig.setups.twistDistribution import TwistDistribution

#: ロワアームが真上・真下を向いて平方根が0にならないようにする、上下動の上限(腕の長さに対する割合)。
_MAX_SWING = 0.98


class MacPhersonStrut(TwistDistribution):
    """車輪の上下動1つで、ロワアーム・ストラット・ナックルを動かす標準DG。

    土台の空間(土台のtransformのローカル)で、ロワアームの車体側の支点を原点、車輪の側を+X、上を+Y、
    アームの回転軸をZとする。ボールジョイント ``P`` は半径 ``a`` (アームの長さ)の円の上を動き、高さが
    上下動 ``t`` なので ``P = (sqrt(a^2 - t^2), t)`` 。ストラットは車体側の上の取り付け点 ``T`` と ``P`` を結び、
    長さ ``|T - P|`` で伸び縮みする。ナックルはストラットの筒に固定されているので、ストラットの傾きの変化が
    そのままキャンバーの変化になる。基準の姿勢(車高。 ``restTravel`` )でナックルは土台と同じ向き、キャンバーは0。
    上下動はバンプ側・リバウンド側の限界で止め、超えた量を ``excess`` へ出す。
    フレームごとのPython・エクスプレッションは使わない。
    """

    @classmethod
    def evaluate(cls, travel, armLength, topX, topY, bump, droop, restTravel=0.0):
        """止めた上下動・超過・各部の角度と長さを計算する(DGと同じ式のPython版)。

        Args:
            travel (float): 車輪(ボールジョイント)の上下動。アームが水平の高さが0、上が正。
            armLength (float): ロワアームの長さ(travelと同じ単位)。
            topX (float): ストラットの上の取り付け点のX(支点から車輪の側へ)。
            topY (float): ストラットの上の取り付け点のY(支点から上へ)。
            bump (float): 上への限界(0以上)。
            droop (float): 下への限界(0以上)。
            restTravel (float): 基準の姿勢(車高)の上下動。ナックルの向き・キャンバー・縮み・横への動きの0の位置。

        Returns:
            tuple[float, float, float, float, float, float, float, float, float]: (止めた上下動, 超過,
            アームの角度(度), ボールジョイントのX, ストラットの長さ, ストラットの傾き(度。+Yから、Z軸まわり),
            キャンバー(度。車輪の上が外へ倒れると正。基準の姿勢が0), 縮み(基準の姿勢の長さ - 長さ),
            横への動き(ボールジョイントのX - 基準の姿勢のX))。
        """
        limit = _MAX_SWING * armLength
        clamped = min(max(travel, -min(droop, limit)), min(bump, limit))
        reach = math.sqrt(armLength * armLength - clamped * clamped)
        length = math.hypot(topX - reach, topY - clamped)
        lean = math.atan2(-(topX - reach), topY - clamped)
        restY = min(max(restTravel, -limit), limit)
        restX = math.sqrt(armLength * armLength - restY * restY)
        rest = math.atan2(-(topX - restX), topY - restY)
        return (clamped, travel - clamped, math.degrees(math.atan2(clamped, reach)), reach, length,
                math.degrees(lean), math.degrees(rest - lean), math.hypot(topX - restX, topY - restY) - length,
                reach - restX)

    @classmethod
    @undoTransaction("mlrig.MacPhersonStrut.create")
    def create(cls, base=None, armLength=4.0, topX=3.0, topY=6.0, bump=1.5, droop=1.5, restTravel=0.0,
               name="macPhersonStrut"):
        """マクファーソン・ストラットの計算containerを作る。

        Args:
            base (str | Node | None): 土台のtransform(ロワアームの車体側の支点。+Xが車輪の側、+Yが上、Zがアームの回転軸)。
                出力の行列はこのworldMatrixに追従する。Noneならワールド原点。
            armLength (float): ロワアームの長さ(cm、0より大きい)。
            topX (float): ストラットの上の取り付け点のX(cm)。
            topY (float): ストラットの上の取り付け点のY(cm。bumpより大きい)。
            bump (float): 上への上下動の限界(cm、0以上)。
            droop (float): 下への上下動の限界(cm、0以上)。
            restTravel (float): 基準の姿勢(車高)の上下動(cm。絶対値がarmLengthより小さい)。この姿勢でナックルが土台と
                同じ向きになり、camber・compression・scrub が0になる。0ならアームが水平の姿勢。
            name (str): 一意なcontainer名。

        Returns:
            MacPhersonStrut: containerに travel(車輪の上下動)・armLength・strutTopX・strutTopY・bump・droop・restTravel(keyable)と、
                clampedTravel・excess・ballJointX・scrub・strutLength・compression・armAngle・strutAngle・camber、
                ``armMatrix`` (支点が原点、+Xがボールジョイント)・ ``knuckleMatrix`` (ボールジョイントが原点、
                基準の姿勢のとき土台と同じ向き)・ ``strutMatrix`` (上の取り付け点が原点、-Yがボールジョイント)の
                ワールド行列を持つ。

        Raises:
            ValueError: 長さ・限界が不正な場合、topYがbump以下の場合、restTravelの絶対値がarmLength以上の場合、
                baseがtransformでない場合、
                またはnameが既に存在する場合。

        Note:
            全体を内部単位(cm・radian)で組むので、UI単位を変えても自動の unitConversion は入らない。
            上下動は ``±0.98 × armLength`` でも止める(アームが真上・真下を向かないようにする)。
            ストラットの行程(最短・最長の長さ)では止めない。 ``bump`` ・ ``droop`` を行程に合わせて決める。
        """
        for label, value in (("armLength", armLength), ("topX", topX), ("topY", topY), ("bump", bump),
                             ("droop", droop), ("restTravel", restTravel)):
            if isinstance(value, bool) or not math.isfinite(float(value)):
                raise ValueError(label + " must be a finite number")
        if armLength <= 0.0:
            raise ValueError("armLength must be greater than 0")
        if bump < 0.0 or droop < 0.0:
            raise ValueError("bump and droop must be 0 or more")
        if topY <= bump:
            raise ValueError("topY must be greater than bump")
        if abs(restTravel) >= armLength:
            raise ValueError("restTravel must be smaller than armLength")
        if mlib.objExists(name):
            raise ValueError("MacPhersonStrut container already exists: " + name)
        if base is not None:
            base = mlib.Node(base)
            if not isinstance(base, mlib.Transform):
                raise ValueError("base must be a transform")
        with nativeUnits():
            graph = cls(mlib.createContainer(name=name))
            graph._build(base, float(armLength), float(topX), float(topY), float(bump), float(droop),
                         float(restTravel))
        return graph

    def _build(self, base, armLength, topX, topY, bump, droop, restTravel):
        """createの本体(内部単位の中で呼ぶ)。

        Args:
            base (Node | None): 土台のtransform。
            armLength (float): ロワアームの長さ(cm)。
            topX (float): 上の取り付け点のX(cm)。
            topY (float): 上の取り付け点のY(cm)。
            bump (float): 上への限界(cm)。
            droop (float): 下への限界(cm)。
            restTravel (float): 基準の姿勢の上下動(cm)。
        """
        owner = self.container
        scalar = ScalarGraph(owner)
        owner.addAttr(longName="travel", attributeType="doubleLinear", defaultValue=0.0, keyable=True)
        owner.addAttr(longName="armLength", attributeType="doubleLinear", defaultValue=armLength, minValue=1e-4,
                      keyable=True)
        for attribute, value in (("strutTopX", topX), ("strutTopY", topY), ("restTravel", restTravel)):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=value, keyable=True)
        for attribute, value in (("bump", bump), ("droop", droop)):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=value, minValue=0.0,
                          keyable=True)
        lengths = ["clampedTravel", "excess", "ballJointX", "scrub", "strutLength", "compression"]
        angles = ["armAngle", "strutAngle", "camber"]
        matrices = ["armMatrix", "knuckleMatrix", "strutMatrix"]
        for attribute in lengths:
            owner.addAttr(longName=attribute, attributeType="doubleLinear")
        for attribute in angles:
            owner.addAttr(longName=attribute, attributeType="doubleAngle")
        for attribute in matrices:
            owner.addAttr(longName=attribute, dataType="matrix")
        arm = owner.getPlug("armLength")
        topXPlug, topYPlug = owner.getPlug("strutTopX"), owner.getPlug("strutTopY")

        # t = clamp(travel, -min(droop, 0.98 a), min(bump, 0.98 a))、excess = travel - t
        limit = scalar.multiply("swingLimit", arm, _MAX_SWING)
        high = scalar.condition("bumpLimit", owner.getPlug("bump"), limit, limit, owner.getPlug("bump"))
        low = scalar.multiply("droopLimit", scalar.condition("droopMin", owner.getPlug("droop"), limit, limit,
                                                             owner.getPlug("droop")), -1.0)
        stop = self._node("clamp", "travelClamp")
        owner.getPlug("travel").connectTo(stop.getPlug("inputR"))
        low.connectTo(stop.getPlug("minR"))
        high.connectTo(stop.getPlug("maxR"))
        stop.getPlug("outputR").connectTo(owner.getPlug("clampedTravel"))
        travel = owner.getPlug("clampedTravel")
        scalar.sum("excessRaw", owner.getPlug("travel"), travel, subtract=True).connectTo(owner.getPlug("excess"))

        # P = (sqrt(a^2 - t^2), t)。基準の姿勢 P0 も同じ式(t0 = clamp(restTravel, ±0.98 a))。scrub = P.x - P0.x
        armSquared = scalar.multiply("armSquared", arm, arm)

        def circle(role, height):
            # 高さから、円周上のX = sqrt(a^2 - 高さ^2)。
            rest = scalar.sum(role + "Squared", armSquared, scalar.multiply(role + "Height", height, height),
                              subtract=True)
            return scalar.multiply(role + "Root", rest, 0.5, operation=3)

        circle("reach", travel).connectTo(owner.getPlug("ballJointX"))
        reach = owner.getPlug("ballJointX")
        restStop = self._node("clamp", "restClamp")
        owner.getPlug("restTravel").connectTo(restStop.getPlug("inputR"))
        scalar.multiply("restLow", limit, -1.0).connectTo(restStop.getPlug("minR"))
        limit.connectTo(restStop.getPlug("maxR"))
        restHeight = restStop.getPlug("outputR")
        restReach = circle("restReach", restHeight)
        scalar.sum("scrubRaw", reach, restReach, subtract=True).connectTo(owner.getPlug("scrub"))

        def angle(role, first, x, y, target=None):
            # first から (x, y, 0) への、Z軸まわりの符号付きの角度。
            node = self._node("angleBetween", role)
            node.getPlug("vector1").set(first)
            x.connectTo(node.getPlug("vector2X"))
            y.connectTo(node.getPlug("vector2Y"))
            node.getPlug("vector2Z").set(0.0)
            if target is not None:
                node.getPlug("eulerZ").connectTo(owner.getPlug(target))
            return node.getPlug("eulerZ")

        # アームの角度 θ = atan2(t, P.x)
        angle("armRotation", (1.0, 0.0, 0.0), reach, travel, "armAngle")

        # ストラット T - P の長さと、+Y からの傾き φ = atan2(-(T.x - P.x), T.y - t)
        def strut(role, x, y, target=None):
            # (x, y) から上の取り付け点までの (長さ, +Yからの傾き)。
            alongX = scalar.sum(role + "X", topXPlug, x, subtract=True)
            alongY = scalar.sum(role + "Y", topYPlug, y, subtract=True)
            squared = scalar.sum(role + "Squared", scalar.multiply(role + "XSquared", alongX, alongX),
                                 scalar.multiply(role + "YSquared", alongY, alongY))
            return (scalar.multiply(role + "Root", squared, 0.5, operation=3),
                    angle(role + "Rotation", (0.0, 1.0, 0.0), alongX, alongY, target))

        strut("strut", reach, travel, "strutAngle")[0].connectTo(owner.getPlug("strutLength"))

        # 基準の姿勢の長さと傾き φ0。compression = 長さ0 - 長さ、camber = φ0 - φ
        restLength, restAngle = strut("restStrut", restReach, restHeight)
        scalar.sum("compressionRaw", restLength, owner.getPlug("strutLength"), subtract=True).connectTo(
            owner.getPlug("compression"))

        def difference(role, plus, minus, target=None):
            # plus - minus の角度。
            node = self._node("animBlendNodeAdditiveDA", role)
            plus.connectTo(node.getPlug("inputA"))
            minus.connectTo(node.getPlug("inputB"))
            node.getPlug("weightA").set(1.0)
            node.getPlug("weightB").set(-1.0)
            if target is not None:
                node.getPlug("output").connectTo(owner.getPlug(target))
            return node.getPlug("output")

        difference("camberDifference", restAngle, owner.getPlug("strutAngle"), "camber")
        turn = difference("knuckleRotation", owner.getPlug("strutAngle"), restAngle)

        def place(role, rotation, x=None, y=None):
            # R_z(rotation)・T(x, y, 0)・土台のworldMatrix を出力へ。
            local = self._node("composeMatrix", role + "Local")
            rotation.connectTo(local.getPlug("inputRotateZ"))
            if x is not None:
                x.connectTo(local.getPlug("inputTranslateX"))
                y.connectTo(local.getPlug("inputTranslateY"))
            target = owner.getPlug(role + "Matrix")
            if base is None:
                local.getPlug("outputMatrix").connectTo(target)
                return
            world = self._node("multMatrix", role + "World")
            local.getPlug("outputMatrix").connectTo(world.getPlug("matrixIn")[0])
            base.getPlug("worldMatrix")[0].connectTo(world.getPlug("matrixIn")[1])
            world.getPlug("matrixSum").connectTo(target)

        place("arm", owner.getPlug("armAngle"))
        place("knuckle", turn, x=reach, y=travel)
        place("strut", owner.getPlug("strutAngle"), x=topXPlug, y=topYPlug)
        owner.setAttrFlags(lengths + angles + matrices, keyable=False)

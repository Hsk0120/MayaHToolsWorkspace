"""ダブルウィッシュボーン式サスペンションの上下のアームとナックルを、車輪の上下動から求める標準DGを構築する。"""

import math

import mlib
from mlib.common.scalarGraph import ScalarGraph
from mlib.decorator import nativeUnits, undoTransaction

from mlrig.setups.twistDistribution import TwistDistribution

#: ロワアームが真上・真下を向いて平方根が0にならないようにする、上下動の上限(腕の長さに対する割合)。
_MAX_SWING = 0.98
#: アッパーアームの支点とロワ側のボールジョイントの距離の下限(cm)。0での割り算を避ける。
_MIN_DISTANCE = 1e-3


class DoubleWishbone(TwistDistribution):
    """車輪の上下動1つで、ロワアーム・アッパーアーム・ナックルを動かす標準DG。

    土台の空間(土台のtransformのローカル)で、ロワアームの車体側の支点を原点、車輪の側を+X、上を+Y、
    アームの回転軸をZとする。ロワ側のボールジョイント ``P`` は半径 ``a`` (ロワアームの長さ)の円の上を動き、高さが
    上下動 ``t`` なので ``P = (sqrt(a^2 - t^2), t)`` 。アッパー側のボールジョイント ``Q`` は、アッパーアームの支点 ``U`` を
    中心とする半径 ``b`` (アッパーアームの長さ)の円と、 ``P`` を中心とする半径 ``c`` (ナックルの長さ)の円の交点のうち、
    ``P`` から ``U`` を見て右(車輪の側)のもの。ナックルは ``P`` と ``Q`` を結ぶ剛体なので、 ``P→Q`` の傾きの変化が
    そのままキャンバーの変化になる。基準の姿勢(車高。 ``restTravel`` )でナックルは土台と同じ向き、キャンバーは0。
    上下動はバンプ側・リバウンド側の限界で止め、超えた量を ``excess`` へ出す。2つの円が交わらない(組み立てられない)
    ときは距離を端で止め、足りない・余る量を ``linkExcess`` へ出す。
    フレームごとのPython・エクスプレッションは使わない。
    """

    @staticmethod
    def _solve(height, lowerLength, upperLength, knuckleLength, upperX, upperY):
        """ロワ側のボールジョイントの高さから、2つの円の交点を解く。

        Args:
            height (float): ロワ側のボールジョイントの高さ(絶対値がlowerLengthより小さい)。
            lowerLength (float): ロワアームの長さ。
            upperLength (float): アッパーアームの長さ。
            knuckleLength (float): ナックルの長さ(2つのボールジョイントの間隔)。
            upperX (float): アッパーアームの支点のX。
            upperY (float): アッパーアームの支点のY。

        Returns:
            tuple[float, float, float, float, float]: (ロワ側のボールジョイントのX, アッパー側のボールジョイントのX,
            同Y, ナックルの傾き(radian。+Yから、Z軸まわり), 支点までの距離 - 止めた距離)。
        """
        reach = math.sqrt(lowerLength * lowerLength - height * height)
        alongX, alongY = upperX - reach, upperY - height
        distance = math.hypot(alongX, alongY)
        clamped = min(max(distance, max(abs(upperLength - knuckleLength), _MIN_DISTANCE)),
                      upperLength + knuckleLength)
        middle = (clamped * clamped + knuckleLength * knuckleLength - upperLength * upperLength) / (2.0 * clamped)
        side = math.sqrt(max(knuckleLength * knuckleLength - middle * middle, 0.0))
        safe = max(distance, 1e-6)
        unitX, unitY = alongX / safe, alongY / safe
        knuckleX, knuckleY = middle * unitX + side * unitY, middle * unitY - side * unitX
        return reach, reach + knuckleX, height + knuckleY, math.atan2(-knuckleX, knuckleY), distance - clamped

    @classmethod
    def evaluate(cls, travel, lowerLength, upperLength, knuckleLength, upperX, upperY, bump, droop, restTravel=0.0):
        """止めた上下動・超過・ボールジョイントの位置・各部の角度を計算する(DGと同じ式のPython版)。

        Args:
            travel (float): 車輪(ロワ側のボールジョイント)の上下動。ロワアームが水平の高さが0、上が正。
            lowerLength (float): ロワアームの長さ(travelと同じ単位)。
            upperLength (float): アッパーアームの長さ。
            knuckleLength (float): ナックルの長さ(2つのボールジョイントの間隔)。
            upperX (float): アッパーアームの車体側の支点のX(ロワアームの支点から車輪の側へ)。
            upperY (float): アッパーアームの車体側の支点のY(ロワアームの支点から上へ)。
            bump (float): 上への限界(0以上)。
            droop (float): 下への限界(0以上)。
            restTravel (float): 基準の姿勢(車高)の上下動。ナックルの向き・キャンバー・横への動きの0の位置。

        Returns:
            dict[str, float]: clampedTravel・excess・ballJointX・scrub・upperJointX・upperJointY・linkExcess(長さ)と、
            lowerArmAngle・upperArmAngle・knuckleAngle・camber(度。camberは車輪の上が外へ倒れると正で、基準の姿勢が0)。
        """
        limit = _MAX_SWING * lowerLength
        clamped = min(max(travel, -min(droop, limit)), min(bump, limit))
        reach, jointX, jointY, lean, linkExcess = cls._solve(clamped, lowerLength, upperLength, knuckleLength,
                                                             upperX, upperY)
        rest = cls._solve(min(max(restTravel, -limit), limit), lowerLength, upperLength, knuckleLength, upperX,
                          upperY)
        return {"clampedTravel": clamped, "excess": travel - clamped, "ballJointX": reach, "scrub": reach - rest[0],
                "upperJointX": jointX, "upperJointY": jointY, "linkExcess": linkExcess,
                "lowerArmAngle": math.degrees(math.atan2(clamped, reach)),
                "upperArmAngle": math.degrees(math.atan2(jointY - upperY, jointX - upperX)),
                "knuckleAngle": math.degrees(lean), "camber": math.degrees(rest[3] - lean)}

    @classmethod
    @undoTransaction("mlrig.DoubleWishbone.create")
    def create(cls, base=None, lowerLength=4.0, upperLength=3.0, knuckleLength=3.0, upperX=1.0, upperY=2.6,
               bump=1.5, droop=1.5, restTravel=0.0, name="doubleWishbone"):
        """ダブルウィッシュボーンの計算containerを作る。

        Args:
            base (str | Node | None): 土台のtransform(ロワアームの車体側の支点。+Xが車輪の側、+Yが上、Zがアームの回転軸)。
                出力の行列はこのworldMatrixに追従する。Noneならワールド原点。
            lowerLength (float): ロワアームの長さ(cm、0より大きい)。
            upperLength (float): アッパーアームの長さ(cm、0より大きい)。
            knuckleLength (float): ナックルの長さ(2つのボールジョイントの間隔。cm、0より大きい)。
            upperX (float): アッパーアームの車体側の支点のX(cm)。
            upperY (float): アッパーアームの車体側の支点のY(cm)。
            bump (float): 上への上下動の限界(cm、0以上)。
            droop (float): 下への上下動の限界(cm、0以上)。
            restTravel (float): 基準の姿勢(車高)の上下動(cm。絶対値がlowerLengthより小さい)。この姿勢でナックルが土台と
                同じ向きになり、camber・scrub が0になる。0ならロワアームが水平の姿勢。
            name (str): 一意なcontainer名。

        Returns:
            DoubleWishbone: containerに travel(車輪の上下動)・lowerLength・upperLength・knuckleLength・upperPivotX・
                upperPivotY・bump・droop・restTravel(keyable)と、clampedTravel・excess・ballJointX・scrub・upperJointX・
                upperJointY・linkExcess・lowerArmAngle・upperArmAngle・knuckleAngle・camber、
                ``lowerArmMatrix`` (支点が原点、+Xがロワ側のボールジョイント)・ ``upperArmMatrix`` (アッパーアームの支点が原点、
                +Xがアッパー側のボールジョイント)・ ``knuckleMatrix`` (ロワ側のボールジョイントが原点、基準の姿勢のとき
                土台と同じ向き)のワールド行列を持つ。

        Raises:
            ValueError: 長さ・限界が不正な場合、restTravelの絶対値がlowerLength以上の場合、基準の姿勢で2つの円が
                交わらない(組み立てられない)場合、baseがtransformでない場合、またはnameが既に存在する場合。

        Note:
            全体を内部単位(cm・radian)で組むので、UI単位を変えても自動の unitConversion は入らない。
            上下動は ``±0.98 × lowerLength`` でも止める(アームが真上・真下を向かないようにする)。
        """
        values = (("lowerLength", lowerLength), ("upperLength", upperLength), ("knuckleLength", knuckleLength),
                  ("upperX", upperX), ("upperY", upperY), ("bump", bump), ("droop", droop),
                  ("restTravel", restTravel))
        for label, value in values:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(label + " must be a finite number")
        if lowerLength <= 0.0 or upperLength <= 0.0 or knuckleLength <= 0.0:
            raise ValueError("lowerLength, upperLength and knuckleLength must be greater than 0")
        if bump < 0.0 or droop < 0.0:
            raise ValueError("bump and droop must be 0 or more")
        if abs(restTravel) >= lowerLength:
            raise ValueError("restTravel must be smaller than lowerLength")
        numbers = [float(value) for _, value in values]
        restHeight = min(max(numbers[7], -_MAX_SWING * numbers[0]), _MAX_SWING * numbers[0])
        if abs(cls._solve(restHeight, *numbers[:5])[4]) > 1e-9:
            raise ValueError("The arms and the knuckle cannot be assembled at restTravel")
        if mlib.objExists(name):
            raise ValueError("DoubleWishbone container already exists: " + name)
        if base is not None:
            base = mlib.Node(base)
            if not isinstance(base, mlib.Transform):
                raise ValueError("base must be a transform")
        with nativeUnits():
            graph = cls(mlib.createContainer(name=name))
            graph._build(base, *numbers)
        return graph

    def _build(self, base, lowerLength, upperLength, knuckleLength, upperX, upperY, bump, droop, restTravel):
        """createの本体(内部単位の中で呼ぶ)。

        Args:
            base (Node | None): 土台のtransform。
            lowerLength (float): ロワアームの長さ(cm)。
            upperLength (float): アッパーアームの長さ(cm)。
            knuckleLength (float): ナックルの長さ(cm)。
            upperX (float): アッパーアームの支点のX(cm)。
            upperY (float): アッパーアームの支点のY(cm)。
            bump (float): 上への限界(cm)。
            droop (float): 下への限界(cm)。
            restTravel (float): 基準の姿勢の上下動(cm)。
        """
        owner = self.container
        scalar = ScalarGraph(owner)
        owner.addAttr(longName="travel", attributeType="doubleLinear", defaultValue=0.0, keyable=True)
        for attribute, value in (("lowerLength", lowerLength), ("upperLength", upperLength),
                                 ("knuckleLength", knuckleLength)):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=value, minValue=1e-4,
                          keyable=True)
        for attribute, value in (("upperPivotX", upperX), ("upperPivotY", upperY), ("restTravel", restTravel)):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=value, keyable=True)
        for attribute, value in (("bump", bump), ("droop", droop)):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=value, minValue=0.0,
                          keyable=True)
        lengths = ["clampedTravel", "excess", "ballJointX", "scrub", "upperJointX", "upperJointY", "linkExcess"]
        angles = ["lowerArmAngle", "upperArmAngle", "knuckleAngle", "camber"]
        matrices = ["lowerArmMatrix", "upperArmMatrix", "knuckleMatrix"]
        for attribute in lengths:
            owner.addAttr(longName=attribute, attributeType="doubleLinear")
        for attribute in angles:
            owner.addAttr(longName=attribute, attributeType="doubleAngle")
        for attribute in matrices:
            owner.addAttr(longName=attribute, dataType="matrix")
        lower, upper, knuckle = (owner.getPlug("lowerLength"), owner.getPlug("upperLength"),
                                 owner.getPlug("knuckleLength"))
        pivotX, pivotY = owner.getPlug("upperPivotX"), owner.getPlug("upperPivotY")

        def root(role, value):
            # 平方根。
            return scalar.multiply(role, value, 0.5, operation=3)

        def clamp(role, value, low, high):
            # value を low〜high に止める。
            node = self._node("clamp", role)
            value.connectTo(node.getPlug("inputR"))
            for limit, attribute in ((low, "minR"), (high, "maxR")):
                limit.connectTo(node.getPlug(attribute))
            return node.getPlug("outputR")

        # t = clamp(travel, -min(droop, 0.98 a), min(bump, 0.98 a))、excess = travel - t
        limit = scalar.multiply("swingLimit", lower, _MAX_SWING)
        negativeLimit = scalar.multiply("swingLimitNegative", limit, -1.0)
        high = scalar.condition("bumpLimit", owner.getPlug("bump"), limit, limit, owner.getPlug("bump"))
        low = scalar.multiply("droopLimit", scalar.condition("droopMin", owner.getPlug("droop"), limit, limit,
                                                             owner.getPlug("droop")), -1.0)
        clamp("travelClamp", owner.getPlug("travel"), low, high).connectTo(owner.getPlug("clampedTravel"))
        travel = owner.getPlug("clampedTravel")
        scalar.sum("excessRaw", owner.getPlug("travel"), travel, subtract=True).connectTo(owner.getPlug("excess"))
        restHeight = clamp("restClamp", owner.getPlug("restTravel"), negativeLimit, limit)

        # 2つの円が交わる距離の範囲 max(|b - c|, 下限)〜b + c
        lowerSquared = scalar.multiply("lowerSquared", lower, lower)
        upperSquared = scalar.multiply("upperSquared", upper, upper)
        knuckleSquared = scalar.multiply("knuckleSquared", knuckle, knuckle)
        gap = scalar.sum("lengthGap", upper, knuckle, subtract=True)
        gap = root("lengthGapAbsolute", scalar.multiply("lengthGapSquared", gap, gap))
        nearest = scalar.condition("nearest", gap, _MIN_DISTANCE, gap, _MIN_DISTANCE)
        farthest = scalar.sum("farthest", upper, knuckle)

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

        def solve(role, height):
            # 高さから P.x = sqrt(a^2 - 高さ^2) と、P からアッパー側のボールジョイント Q へのベクトル k を求める。
            # d = |U - P|、d' = clamp(d)、m = (d'^2 + c^2 - b^2) / (2 d')、h = sqrt(c^2 - m^2)、
            # ê = (U - P) / d、k = m ê + h (ê.y, -ê.x)
            reach = root(role + "Reach", scalar.sum(role + "ReachSquared", lowerSquared,
                                                    scalar.multiply(role + "HeightSquared", height, height),
                                                    subtract=True))
            alongX = scalar.sum(role + "AlongX", pivotX, reach, subtract=True)
            alongY = scalar.sum(role + "AlongY", pivotY, height, subtract=True)
            distance = root(role + "Distance", scalar.sum(
                role + "DistanceSquared", scalar.multiply(role + "AlongXSquared", alongX, alongX),
                scalar.multiply(role + "AlongYSquared", alongY, alongY)))
            stopped = clamp(role + "DistanceClamp", distance, nearest, farthest)
            numerator = scalar.sum(role + "Numerator", scalar.sum(
                role + "NumeratorSum", scalar.multiply(role + "StoppedSquared", stopped, stopped), knuckleSquared),
                upperSquared, subtract=True)
            middle = scalar.multiply(role + "Middle", numerator, scalar.multiply(role + "Twice", stopped, 2.0),
                                     operation=2)
            sideSquared = scalar.sum(role + "SideSquared", knuckleSquared,
                                     scalar.multiply(role + "MiddleSquared", middle, middle), subtract=True)
            side = root(role + "Side", scalar.condition(role + "SidePositive", sideSquared, 0.0, sideSquared, 0.0))
            safe = scalar.condition(role + "DistanceSafe", distance, 1e-6, distance, 1e-6)
            unitX = scalar.multiply(role + "UnitX", alongX, safe, operation=2)
            unitY = scalar.multiply(role + "UnitY", alongY, safe, operation=2)
            knuckleX = scalar.sum(role + "KnuckleX", scalar.multiply(role + "MiddleX", middle, unitX),
                                  scalar.multiply(role + "SideX", side, unitY))
            knuckleY = scalar.sum(role + "KnuckleY", scalar.multiply(role + "MiddleY", middle, unitY),
                                  scalar.multiply(role + "SideY", side, unitX), subtract=True)
            return reach, alongX, alongY, distance, stopped, knuckleX, knuckleY

        reach, alongX, alongY, distance, stopped, knuckleX, knuckleY = solve("current", travel)
        reach.connectTo(owner.getPlug("ballJointX"))
        reach = owner.getPlug("ballJointX")
        scalar.sum("linkExcessRaw", distance, stopped, subtract=True).connectTo(owner.getPlug("linkExcess"))
        scalar.sum("upperJointXRaw", reach, knuckleX).connectTo(owner.getPlug("upperJointX"))
        scalar.sum("upperJointYRaw", travel, knuckleY).connectTo(owner.getPlug("upperJointY"))

        # ロワアーム θ = atan2(t, P.x)、ナックルの傾き φ = atan2(-k.x, k.y)、アッパーアーム ψ = atan2(Q.y - U.y, Q.x - U.x)
        angle("lowerArmRotation", (1.0, 0.0, 0.0), reach, travel, "lowerArmAngle")
        angle("knuckleLean", (0.0, 1.0, 0.0), knuckleX, knuckleY, "knuckleAngle")
        angle("upperArmRotation", (1.0, 0.0, 0.0), scalar.sum("upperArmX", knuckleX, alongX, subtract=True),
              scalar.sum("upperArmY", knuckleY, alongY, subtract=True), "upperArmAngle")

        # 基準の姿勢の P0 と傾き φ0。scrub = P.x - P0.x、camber = φ0 - φ
        rest = solve("rest", restHeight)
        scalar.sum("scrubRaw", reach, rest[0], subtract=True).connectTo(owner.getPlug("scrub"))
        restAngle = angle("restKnuckleLean", (0.0, 1.0, 0.0), rest[5], rest[6])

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

        difference("camberDifference", restAngle, owner.getPlug("knuckleAngle"), "camber")
        turn = difference("knuckleRotation", owner.getPlug("knuckleAngle"), restAngle)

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

        place("lowerArm", owner.getPlug("lowerArmAngle"))
        place("upperArm", owner.getPlug("upperArmAngle"), x=pivotX, y=pivotY)
        place("knuckle", turn, x=reach, y=travel)
        owner.setAttrFlags(lengths + angles + matrices, keyable=False)

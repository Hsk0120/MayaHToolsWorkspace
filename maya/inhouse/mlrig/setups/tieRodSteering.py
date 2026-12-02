"""ラックとタイロッドでナックルを回す舵の角度と、車輪の上下動で舵が変わるバンプステアを求める標準DGを構築する。"""

import math

import mlib
from mlib.common.scalarGraph import ScalarGraph
from mlib.decorator import nativeUnits, undoTransaction

from mlrig.setups.twistDistribution import TwistDistribution

#: ラックの端からキングピン軸までの水平の距離の下限(cm)。0での割り算を避ける。
_MIN_DISTANCE = 1e-6
#: 基準の姿勢で、ステアリングアームとタイロッドが一直線(死点)とみなす角度(radian)。
_DEAD_POINT = 1e-4


class TieRodSteering(TwistDistribution):
    """ラックの横の動きと車輪の上下動から、タイロッドに引かれるナックルの舵の角度を求める標準DG。

    土台の空間(土台のtransformのローカル)で、基準の姿勢のキングピン軸(ナックルが舵で回る軸)を原点を通るY、車輪の外側を+X、
    車の前を+Zとする。ナックルは上下動 ``travel`` だけ上へ、 ``scrub`` だけ外へ動き、Y軸のまわりに舵の角度 ``δ`` だけ回る。
    タイロッドの外側の端 ``S`` はナックルに固定のステアリングアームの先(ナックルの空間で ``(armX, armHeight, armZ)`` )、
    内側の端 ``T`` はラックの端で、ラックの動き ``rack`` だけXへ滑る。タイロッドは長さ ``L`` の剛体なので ``|S - T| = L`` 。
    これをキングピン軸のまわりの水平な面で見ると、半径 ``s`` (アームの水平の長さ)の円と、 ``T`` を中心とする円の交点で、
    ``cos(δ - β) = (s² + ρ² + dy² - L²) / (2 s ρ)`` ( ``ρ`` は軸から ``T`` までの水平の距離、 ``dy`` は両端の高さの差、
    ``β`` はアームの基準の向きから ``T`` の方向までの角度)から ``δ = β + branch · acos(…)`` が決まる。
    両端の高さの差 ``dy`` が上下動で変わるので、ラックを動かさなくても舵が変わる(バンプステア)。
    ラックは ``±rackLimit`` で止めて超えた量を ``rackExcess`` へ出し、タイロッドが届かない・余るときは
    アームを ``T`` の方(または反対)へ向けて、両端の距離の過不足を ``excess`` へ出す。
    フレームごとのPython・エクスプレッションは使わない。
    """

    @staticmethod
    def restLength(armX, armZ, armHeight, rackX, rackY, rackZ):
        """基準の姿勢(rack・travel・scrub が0、舵が0)での、タイロッドの両端の距離を返す。

        Args:
            armX (float): ステアリングアームの先のX(ナックルの空間)。
            armZ (float): ステアリングアームの先のZ。
            armHeight (float): ステアリングアームの先の高さ(Y)。
            rackX (float): ラックの端のX(土台の空間)。
            rackY (float): ラックの端のY。
            rackZ (float): ラックの端のZ。

        Returns:
            float: 両端の距離。
        """
        return math.sqrt((rackX - armX) ** 2 + (rackY - armHeight) ** 2 + (rackZ - armZ) ** 2)

    @staticmethod
    def _solve(rack, travel, scrub, armX, armZ, armHeight, rackX, rackY, rackZ, length, branch):
        """止めたあとのラックの動きから、舵の角度と両端の距離の過不足を解く。

        Args:
            rack (float): ラックの動き(止めたあと)。
            travel (float): ナックルの上下動。
            scrub (float): ナックルの横への動き。
            armX (float): ステアリングアームの先のX。
            armZ (float): ステアリングアームの先のZ。
            armHeight (float): ステアリングアームの先の高さ。
            rackX (float): ラックの端のX。
            rackY (float): ラックの端のY。
            rackZ (float): ラックの端のZ。
            length (float): タイロッドの長さ。
            branch (float): 交点の選び方(+1か-1)。

        Returns:
            tuple[float, float, float]: (舵の角度(radian), 両端の距離 - タイロッドの長さ, 止める前の余弦)。
        """
        alongX, alongZ, height = rackX + rack - scrub, rackZ, rackY - travel - armHeight
        armSquared = armX * armX + armZ * armZ
        arm = math.sqrt(armSquared)
        distance = max(math.hypot(alongX, alongZ), _MIN_DISTANCE)
        cosine = (armSquared + distance * distance + height * height - length * length) / (2.0 * arm * distance)
        clamped = min(max(cosine, -1.0), 1.0)
        toward = math.atan2(alongX * armZ - alongZ * armX, alongZ * armZ + alongX * armX)
        flat = max(armSquared + distance * distance - 2.0 * arm * distance * clamped, 0.0)
        return toward + branch * math.acos(clamped), math.sqrt(flat + height * height) - length, cosine

    @classmethod
    def evaluate(cls, rack, travel, scrub, armX, armZ, armHeight, rackX, rackY, rackZ, tieRodLength, rackLimit,
                 branch=1.0):
        """止めたラックの動き・舵の角度・バンプステア・過不足を計算する(DGと同じ式のPython版)。

        Args:
            rack (float): ラックの動き(+Xへ動くと正)。
            travel (float): ナックルの上下動(上が正)。
            scrub (float): ナックルの横への動き(外が正)。
            armX (float): ステアリングアームの先のX(ナックルの空間。rackと同じ単位)。
            armZ (float): ステアリングアームの先のZ。
            armHeight (float): ステアリングアームの先の高さ(Y)。
            rackX (float): ラックの端(タイロッドの内側の端)のX(土台の空間。rack が0のとき)。
            rackY (float): ラックの端のY。
            rackZ (float): ラックの端のZ。
            tieRodLength (float): タイロッドの長さ。
            rackLimit (float): ラックの動きの限界(0以上)。
            branch (float): 交点の選び方(+1か-1。containerの ``branch`` )。

        Returns:
            dict[str, float]: clampedRack・rackExcess・excess(長さ)と、steerAngle・bumpSteer(度。Y軸まわりで、+Zが+Xへ
            向く回転が正。bumpSteerは同じラックの位置で travel・scrub が0のときの舵との差)。
        """
        clamped = min(max(rack, -rackLimit), rackLimit)
        steer, excess, _ = cls._solve(clamped, travel, scrub, armX, armZ, armHeight, rackX, rackY, rackZ,
                                      tieRodLength, branch)
        level = cls._solve(clamped, 0.0, 0.0, armX, armZ, armHeight, rackX, rackY, rackZ, tieRodLength, branch)[0]
        return {"clampedRack": clamped, "rackExcess": rack - clamped, "excess": excess,
                "steerAngle": math.degrees(steer), "bumpSteer": math.degrees(steer - level)}

    @classmethod
    @undoTransaction("mlrig.TieRodSteering.create")
    def create(cls, base=None, armX=0.0, armZ=1.5, armHeight=0.0, rackX=-4.0, rackY=0.0, rackZ=1.5,
               tieRodLength=None, rackLimit=1.0, name="tieRodSteering"):
        """ラックとタイロッドの舵の計算containerを作る。

        Args:
            base (str | Node | None): 土台のtransform(原点が基準の姿勢のキングピン軸の上の点。+Xが車輪の外側、+Yが上
                (キングピン軸)、+Zが車の前)。出力の行列はこのworldMatrixに追従する。Noneならワールド原点。
            armX (float): ステアリングアームの先(タイロッドの外側の端)のX(ナックルの空間。cm)。
            armZ (float): ステアリングアームの先のZ(cm)。armX と両方0にはできない。
            armHeight (float): ステアリングアームの先の高さ(Y。cm)。
            rackX (float): ラックの端(タイロッドの内側の端)のX(土台の空間。rack が0のとき。cm)。
            rackY (float): ラックの端のY(cm)。
            rackZ (float): ラックの端のZ(cm)。
            tieRodLength (float | None): タイロッドの長さ(cm、0より大きい)。Noneなら基準の姿勢の両端の距離
                (rack・travel・scrub が0のとき舵が0になる長さ)。
            rackLimit (float): ラックの動きの限界(cm、0以上)。
            name (str): 一意なcontainer名。

        Returns:
            TieRodSteering: containerに rack(ラックの動き)・travel(ナックルの上下動)・scrub(ナックルの横への動き)・
                armX・armZ・armHeight・rackPivotX・rackPivotY・rackPivotZ・tieRodLength・rackLimit(keyable)・branch と、
                clampedRack・rackExcess・excess・steerAngle・bumpSteer、 ``knuckleMatrix`` (キングピン軸の上の点が原点で、
                舵だけ回ったナックル)・ ``outerMatrix`` (タイロッドの外側の端。向きはナックルと同じ)・ ``innerMatrix``
                (ラックの端。向きは土台と同じ)・ ``tieRodMatrix`` (ラックの端が原点で、+Xが外側の端を向く)の
                ワールド行列を持つ。

        Raises:
            ValueError: 数値が不正な場合、armX と armZ が両方0の場合、基準の姿勢でタイロッドが届かない・余る場合、
                基準の姿勢でステアリングアームとタイロッドが一直線(死点)の場合、baseがtransformでない場合、
                またはnameが既に存在する場合。

        Note:
            全体を内部単位(cm・radian)で組むので、UI単位を変えても自動の unitConversion は入らない。
            交点の選び方 ``branch`` は、基準の姿勢の舵が0に近い方を生成時に選ぶ。
        """
        values = [("armX", armX), ("armZ", armZ), ("armHeight", armHeight), ("rackX", rackX), ("rackY", rackY),
                  ("rackZ", rackZ), ("rackLimit", rackLimit)]
        if tieRodLength is not None:
            values.append(("tieRodLength", tieRodLength))
        for label, value in values:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(label + " must be a finite number")
        numbers = [float(value) for _, value in values[:6]]
        if math.hypot(numbers[0], numbers[1]) < 1e-4:
            raise ValueError("armX and armZ must not both be 0")
        if rackLimit < 0.0:
            raise ValueError("rackLimit must be 0 or more")
        if tieRodLength is None:
            length = cls.restLength(*numbers)
        else:
            length = float(tieRodLength)
        if length <= 0.0:
            raise ValueError("tieRodLength must be greater than 0")
        plus = cls._solve(0.0, 0.0, 0.0, *numbers, length, 1.0)
        minus = cls._solve(0.0, 0.0, 0.0, *numbers, length, -1.0)
        if abs(plus[2]) > 1.0 + 1e-9:
            raise ValueError("The tie rod cannot connect the rack and the steering arm at rest")
        if abs(math.sin((plus[0] - minus[0]) / 2.0)) < _DEAD_POINT:
            raise ValueError("The steering arm and the tie rod are in line at rest")

        def wrapped(angle):
            # -π〜π へ折り返した角度の大きさ。
            return abs(math.atan2(math.sin(angle), math.cos(angle)))

        branch = 1.0 if wrapped(plus[0]) <= wrapped(minus[0]) else -1.0
        if mlib.objExists(name):
            raise ValueError("TieRodSteering container already exists: " + name)
        if base is not None:
            base = mlib.Node(base)
            if not isinstance(base, mlib.Transform):
                raise ValueError("base must be a transform")
        with nativeUnits():
            graph = cls(mlib.createContainer(name=name))
            graph._build(base, numbers, length, float(rackLimit), branch)
        return graph

    def _build(self, base, numbers, length, rackLimit, branch):
        """createの本体(内部単位の中で呼ぶ)。

        Args:
            base (Node | None): 土台のtransform。
            numbers (list[float]): armX・armZ・armHeight・rackX・rackY・rackZ (cm)。
            length (float): タイロッドの長さ(cm)。
            rackLimit (float): ラックの動きの限界(cm)。
            branch (float): 交点の選び方(+1か-1)。
        """
        owner = self.container
        scalar = ScalarGraph(owner)
        for attribute in ("rack", "travel", "scrub"):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=0.0, keyable=True)
        for attribute, value in zip(("armX", "armZ", "armHeight", "rackPivotX", "rackPivotY", "rackPivotZ"), numbers):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=value, keyable=True)
        owner.addAttr(longName="tieRodLength", attributeType="doubleLinear", defaultValue=length, minValue=1e-4,
                      keyable=True)
        owner.addAttr(longName="rackLimit", attributeType="doubleLinear", defaultValue=rackLimit, minValue=0.0,
                      keyable=True)
        owner.addAttr(longName="branch", attributeType="double", defaultValue=branch, minValue=-1.0, maxValue=1.0)
        lengths = ["clampedRack", "rackExcess", "excess"]
        angles = ["steerAngle", "bumpSteer"]
        matrices = ["knuckleMatrix", "outerMatrix", "innerMatrix", "tieRodMatrix"]
        for attribute in lengths:
            owner.addAttr(longName=attribute, attributeType="doubleLinear")
        for attribute in angles:
            owner.addAttr(longName=attribute, attributeType="doubleAngle")
        for attribute in matrices:
            owner.addAttr(longName=attribute, dataType="matrix")
        armX, armZ, armHeight = owner.getPlug("armX"), owner.getPlug("armZ"), owner.getPlug("armHeight")
        rod = owner.getPlug("tieRodLength")

        def root(role, value):
            # 平方根。
            return scalar.multiply(role, value, 0.5, operation=3)

        def angle(role, x, y):
            # (1, 0, 0) から (x, y, 0) への、Z軸まわりの符号付きの角度 atan2(y, x)。
            node = self._node("angleBetween", role)
            node.getPlug("vector1").set((1.0, 0.0, 0.0))
            x.connectTo(node.getPlug("vector2X"))
            y.connectTo(node.getPlug("vector2Y"))
            node.getPlug("vector2Z").set(0.0)
            return node.getPlug("eulerZ")

        def blend(role, first, second, weight, target=None):
            # first + weight × second の角度。
            node = self._node("animBlendNodeAdditiveDA", role)
            first.connectTo(node.getPlug("inputA"))
            second.connectTo(node.getPlug("inputB"))
            node.getPlug("weightA").set(1.0)
            if isinstance(weight, float):
                node.getPlug("weightB").set(weight)
            else:
                weight.connectTo(node.getPlug("weightB"))
            if target is not None:
                node.getPlug("output").connectTo(owner.getPlug(target))
            return node.getPlug("output")

        # rack' = clamp(rack, -rackLimit, rackLimit)、rackExcess = rack - rack'
        clamp = self._node("clamp", "rackClamp")
        owner.getPlug("rack").connectTo(clamp.getPlug("inputR"))
        scalar.multiply("rackLimitNegative", owner.getPlug("rackLimit"), -1.0).connectTo(clamp.getPlug("minR"))
        owner.getPlug("rackLimit").connectTo(clamp.getPlug("maxR"))
        clamp.getPlug("outputR").connectTo(owner.getPlug("clampedRack"))
        rack = owner.getPlug("clampedRack")
        scalar.sum("rackExcessRaw", owner.getPlug("rack"), rack, subtract=True).connectTo(owner.getPlug("rackExcess"))

        armSquared = scalar.sum("armSquared", scalar.multiply("armXSquared", armX, armX),
                                scalar.multiply("armZSquared", armZ, armZ))
        arm = root("arm", armSquared)
        rodSquared = scalar.multiply("rodSquared", rod, rod)
        innerX = scalar.sum("innerX", owner.getPlug("rackPivotX"), rack)
        alongZ = owner.getPlug("rackPivotZ")
        doubled = scalar.multiply("branchDoubled", owner.getPlug("branch"), 2.0)

        def solve(role, alongX, height):
            # ρ = |(dx, dz)|、c = (s² + ρ² + dy² - L²) / (2 s ρ)、c' = clamp(c, -1, 1)、
            # β = atan2(dx armZ - dz armX, dz armZ + dx armX)、δ = β + branch acos(c')。
            # acos(c') は半角 atan2(sqrt(1 - c'), sqrt(1 + c')) の2倍で求める(c' = -1 でも向きが決まる)。
            flatSquared = scalar.sum(role + "FlatSquared", scalar.multiply(role + "AlongXSquared", alongX, alongX),
                                     scalar.multiply(role + "AlongZSquared", alongZ, alongZ))
            distance = root(role + "Distance", flatSquared)
            distance = scalar.condition(role + "DistanceSafe", distance, _MIN_DISTANCE, distance, _MIN_DISTANCE)
            distanceSquared = scalar.multiply(role + "DistanceSquared", distance, distance)
            heightSquared = scalar.multiply(role + "HeightSquared", height, height)
            numerator = scalar.sum(role + "Numerator", scalar.sum(
                role + "NumeratorSum", scalar.sum(role + "Planar", armSquared, distanceSquared), heightSquared),
                rodSquared, subtract=True)
            twice = scalar.multiply(role + "Twice", scalar.multiply(role + "ArmDistance", arm, distance), 2.0)
            limited = self._node("clamp", role + "CosineClamp")
            scalar.multiply(role + "Cosine", numerator, twice, operation=2).connectTo(limited.getPlug("inputR"))
            limited.getPlug("minR").set(-1.0)
            limited.getPlug("maxR").set(1.0)
            cosine = limited.getPlug("outputR")
            half = angle(role + "HalfAngle", root(role + "HalfCosine", scalar.sum(role + "OnePlus", 1.0, cosine)),
                         root(role + "HalfSine", scalar.sum(role + "OneMinus", 1.0, cosine, subtract=True)))
            toward = angle(
                role + "Toward",
                scalar.sum(role + "TowardX", scalar.multiply(role + "ZZ", alongZ, armZ),
                           scalar.multiply(role + "XX", alongX, armX)),
                scalar.sum(role + "TowardY", scalar.multiply(role + "XZ", alongX, armZ),
                           scalar.multiply(role + "ZX", alongZ, armX), subtract=True))
            steer = blend(role + "Steer", toward, half, doubled)
            return steer, twice, cosine, distanceSquared, heightSquared

        alongX = scalar.sum("alongX", innerX, owner.getPlug("scrub"), subtract=True)
        height = scalar.sum("height", scalar.sum("heightRack", owner.getPlug("rackPivotY"), owner.getPlug("travel"),
                                                 subtract=True), armHeight, subtract=True)
        steer, twice, cosine, distanceSquared, heightSquared = solve("current", alongX, height)
        steer.connectTo(owner.getPlug("steerAngle"))
        # excess = sqrt(s² + ρ² - 2 s ρ c' + dy²) - L
        flat = scalar.sum("gapFlat", scalar.sum("gapPlanar", armSquared, distanceSquared),
                          scalar.multiply("gapCross", twice, cosine), subtract=True)
        flat = scalar.condition("gapFlatPositive", flat, 0.0, flat, 0.0)
        scalar.sum("excessRaw", root("gap", scalar.sum("gapSquared", flat, heightSquared)), rod,
                   subtract=True).connectTo(owner.getPlug("excess"))
        # bumpSteer = δ - δ(travel = 0, scrub = 0)
        level = solve("level", innerX, scalar.sum("levelHeight", owner.getPlug("rackPivotY"), armHeight,
                                                  subtract=True))[0]
        blend("bumpSteerDifference", owner.getPlug("steerAngle"), level, -1.0, "bumpSteer")

        def world(role, local, parent=None):
            # local × parent(または土台のworldMatrix)。
            if parent is None and base is None:
                return local
            node = self._node("multMatrix", role + "World")
            local.connectTo(node.getPlug("matrixIn")[0])
            (base.getPlug("worldMatrix")[0] if parent is None else parent).connectTo(node.getPlug("matrixIn")[1])
            return node.getPlug("matrixSum")

        # knuckle = R_y(δ)・T(scrub, travel, 0)・base、outer = T(armX, armHeight, armZ)・knuckle、
        # inner = T(rackX + rack', rackY, rackZ)・base、tieRod = inner の位置で +X が outer を向く。
        knuckle = self._node("composeMatrix", "knuckleLocal")
        owner.getPlug("steerAngle").connectTo(knuckle.getPlug("inputRotateY"))
        owner.getPlug("scrub").connectTo(knuckle.getPlug("inputTranslateX"))
        owner.getPlug("travel").connectTo(knuckle.getPlug("inputTranslateY"))
        world("knuckle", knuckle.getPlug("outputMatrix")).connectTo(owner.getPlug("knuckleMatrix"))
        outer = self._node("composeMatrix", "outerLocal")
        for source, axis in ((armX, "X"), (armHeight, "Y"), (armZ, "Z")):
            source.connectTo(outer.getPlug("inputTranslate" + axis))
        world("outer", outer.getPlug("outputMatrix"),
              owner.getPlug("knuckleMatrix")).connectTo(owner.getPlug("outerMatrix"))
        inner = self._node("composeMatrix", "innerLocal")
        innerX.connectTo(inner.getPlug("inputTranslateX"))
        owner.getPlug("rackPivotY").connectTo(inner.getPlug("inputTranslateY"))
        alongZ.connectTo(inner.getPlug("inputTranslateZ"))
        world("inner", inner.getPlug("outputMatrix")).connectTo(owner.getPlug("innerMatrix"))
        aim = self._node("aimMatrix", "tieRodAim")
        owner.getPlug("innerMatrix").connectTo(aim.getPlug("inputMatrix"))
        owner.getPlug("outerMatrix").connectTo(aim.getPlug("primaryTargetMatrix"))
        aim.getPlug("primaryMode").set(1)
        aim.getPlug("primaryInputAxis").set((1.0, 0.0, 0.0))
        aim.getPlug("primaryTargetVector").set((0.0, 0.0, 0.0))
        aim.getPlug("secondaryMode").set(2)
        aim.getPlug("secondaryInputAxis").set((0.0, 1.0, 0.0))
        aim.getPlug("secondaryTargetVector").set((0.0, 1.0, 0.0))
        owner.getPlug("innerMatrix").connectTo(aim.getPlug("secondaryTargetMatrix"))
        aim.getPlug("outputMatrix").connectTo(owner.getPlug("tieRodMatrix"))
        owner.setAttrFlags(lengths + angles + matrices, keyable=False)

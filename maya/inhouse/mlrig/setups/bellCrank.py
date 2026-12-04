"""プッシュロッドの端の上下動から、ベルクランクの角度・ダンパーの長さ・モーションレシオを求める標準DGを構築する。"""

import math

import mlib
from mlib.common.scalarGraph import ScalarGraph
from mlib.decorator import nativeUnits, undoTransaction

from mlrig.setups.twistDistribution import TwistDistribution

#: 距離の下限(cm)。0での割り算を避ける。
_MIN_DISTANCE = 1e-6
#: 基準の姿勢で、クランクの腕とプッシュロッドが一直線(死点)とみなす角度(radian)。
_DEAD_POINT = 1e-4
#: モーションレシオを0にする ``1 - c²`` の下限(死点と、ロッドが届かない・余る範囲)。
_RATIO_GATE = 1e-6


class BellCrank(TwistDistribution):
    """プッシュロッドの端の上下動から、ベルクランク(ロッカー)の角度とダンパーの縮みを求める標準DG。

    土台の空間(土台のtransformのローカル)で、ベルクランクの支点を原点、回る軸をZ、上を+Yとし、機構はXY平面の中で動く。
    クランクには2本の腕があり、プッシュロッド側の腕の先は腕の空間で ``A0 = (inX, inY)`` 、ダンパー側の腕の先は
    ``B0 = (outX, outY)`` 。プッシュロッドのサスペンション側の端 ``P`` は基準の姿勢で ``(rodX, rodY)`` にあり、
    上下動 ``travel`` だけ上へ動く。プッシュロッドは長さ ``L`` の剛体なので ``|R_z(θ) A0 - P| = L`` 。これは半径 ``s``
    (腕の長さ)の円と ``P`` を中心とする円の交点で、 ``cos(θ - β) = (s² + ρ² - L²) / (2 s ρ)`` ( ``ρ`` は支点から ``P`` までの距離、
    ``β`` は腕の基準の向きから ``P`` の方向までの角度)からクランクの角度 ``θ = β + branch · acos(…)`` が決まる。
    ダンパーの車体側の端 ``D = (damperX, damperY)`` とダンパー側の腕の先 ``B = R_z(θ) B0`` の距離が ``damperLength`` で、
    基準の長さ ``restLength`` からの縮みが ``compression`` 。 ``maxCompression`` ・ ``maxExtension`` を超えた分は
    ``compressionExcess`` へ、プッシュロッドが届かない・余るときの両端の距離の過不足は ``rodExcess`` へ出す。
    ``motionRatio`` はダンパーの縮みの上下動に対する比(微分)で、差分を使わずに速度の関係から求める。
    フレームごとのPython・エクスプレッションは使わない。
    """

    @staticmethod
    def _solve(travel, inX, inY, outX, outY, rodX, rodY, damperX, damperY, length, branch):
        """上下動から、クランクの角度・ロッドの過不足・ダンパーの長さ・モーションレシオを解く。

        Args:
            travel (float): プッシュロッドのサスペンション側の端の上下動。
            inX (float): プッシュロッド側の腕の先のX。
            inY (float): プッシュロッド側の腕の先のY。
            outX (float): ダンパー側の腕の先のX。
            outY (float): ダンパー側の腕の先のY。
            rodX (float): プッシュロッドのサスペンション側の端のX。
            rodY (float): プッシュロッドのサスペンション側の端のY(基準の姿勢)。
            damperX (float): ダンパーの車体側の端のX。
            damperY (float): ダンパーの車体側の端のY。
            length (float): プッシュロッドの長さ。
            branch (float): 交点の選び方(+1か-1)。

        Returns:
            tuple[float, float, float, float, float]: (クランクの角度(radian), 両端の距離 - ロッドの長さ, 止める前の余弦,
            ダンパーの長さ, モーションレシオ)。
        """
        height = rodY + travel
        armSquared = inX * inX + inY * inY
        arm = math.sqrt(armSquared)
        distance = max(math.hypot(rodX, height), _MIN_DISTANCE)
        cosine = (armSquared + distance * distance - length * length) / (2.0 * arm * distance)
        clamped = min(max(cosine, -1.0), 1.0)
        toward = math.atan2(inX * height - inY * rodX, inX * rodX + inY * height)
        angle = toward + branch * math.acos(clamped)
        excess = math.sqrt(max(armSquared + distance * distance - 2.0 * arm * distance * clamped, 0.0)) - length
        cos, sin = math.cos(angle), math.sin(angle)
        tipX, tipY = inX * cos - inY * sin, inX * sin + inY * cos
        endX, endY = outX * cos - outY * sin, outX * sin + outY * cos
        damper = max(math.hypot(endX - damperX, endY - damperY), _MIN_DISTANCE)
        ratio = 0.0
        if 1.0 - cosine * cosine > _RATIO_GATE:
            # dθ/dtravel = (A - P)_y / ((A - P)·A')、d(damperLength)/dθ = (B - D)·B' / damperLength
            turning = (tipY - height) / (rodX * tipY - height * tipX)
            ratio = -(damperX * endY - damperY * endX) / damper * turning
        return angle, excess, cosine, damper, ratio

    @classmethod
    def restLengths(cls, inX, inY, outX, outY, rodX, rodY, damperX, damperY, rodLength=None):
        """基準の姿勢(上下動が0)での、プッシュロッドの長さとダンパーの長さを返す。

        Args:
            inX (float): プッシュロッド側の腕の先のX(腕の空間)。
            inY (float): プッシュロッド側の腕の先のY。
            outX (float): ダンパー側の腕の先のX。
            outY (float): ダンパー側の腕の先のY。
            rodX (float): プッシュロッドのサスペンション側の端のX。
            rodY (float): プッシュロッドのサスペンション側の端のY。
            damperX (float): ダンパーの車体側の端のX。
            damperY (float): ダンパーの車体側の端のY。
            rodLength (float | None): プッシュロッドの長さ。Noneなら、クランクの角度が0のときの両端の距離。

        Returns:
            tuple[float, float]: (プッシュロッドの長さ, ダンパーの基準の長さ)。rodLengthを指定した場合のダンパーの長さは、
            クランクの角度が0に近い方の交点での値。
        """
        if rodLength is None:
            return math.hypot(inX - rodX, inY - rodY), math.hypot(outX - damperX, outY - damperY)
        plus = cls._solve(0.0, inX, inY, outX, outY, rodX, rodY, damperX, damperY, rodLength, 1.0)
        minus = cls._solve(0.0, inX, inY, outX, outY, rodX, rodY, damperX, damperY, rodLength, -1.0)
        return rodLength, (plus if _wrapped(plus[0]) <= _wrapped(minus[0]) else minus)[3]

    @classmethod
    def evaluate(cls, travel, inX, inY, outX, outY, rodX, rodY, damperX, damperY, rodLength, restLength,
                 maxCompression, maxExtension, branch=1.0):
        """クランクの角度・ダンパーの長さと縮み・モーションレシオを計算する(DGと同じ式のPython版)。

        Args:
            travel (float): プッシュロッドのサスペンション側の端の上下動(上が正)。
            inX (float): プッシュロッド側の腕の先のX(腕の空間。travelと同じ単位)。
            inY (float): プッシュロッド側の腕の先のY。
            outX (float): ダンパー側の腕の先のX。
            outY (float): ダンパー側の腕の先のY。
            rodX (float): プッシュロッドのサスペンション側の端のX(基準の姿勢)。
            rodY (float): プッシュロッドのサスペンション側の端のY。
            damperX (float): ダンパーの車体側の端のX。
            damperY (float): ダンパーの車体側の端のY。
            rodLength (float): プッシュロッドの長さ。
            restLength (float): ダンパーの基準の長さ。
            maxCompression (float): 縮みの限界(0以上)。
            maxExtension (float): 伸びの限界(0以上)。
            branch (float): 交点の選び方(+1か-1。containerの ``branch`` )。

        Returns:
            dict[str, float]: crankAngle(度。Z軸まわりで、+Xが+Yへ向く回転が正)・rodExcess・damperLength・
            compression( ``restLength - damperLength`` )・compressionExcess(長さ)・motionRatio(縮み / 上下動の微分。
            死点と、ロッドが届かない・余る範囲は0)。
        """
        angle, excess, _, damper, ratio = cls._solve(travel, inX, inY, outX, outY, rodX, rodY, damperX, damperY,
                                                     rodLength, branch)
        compression = restLength - damper
        return {"crankAngle": math.degrees(angle), "rodExcess": excess, "damperLength": damper,
                "compression": compression,
                "compressionExcess": compression - min(max(compression, -maxExtension), maxCompression),
                "motionRatio": ratio}

    @classmethod
    @undoTransaction("mlrig.BellCrank.create")
    def create(cls, base=None, inX=2.0, inY=0.0, outX=0.0, outY=2.0, rodX=3.0, rodY=-4.0, damperX=-4.0, damperY=2.0,
               rodLength=None, maxCompression=1.0, maxExtension=1.0, name="bellCrank"):
        """ベルクランクの計算containerを作る。

        Args:
            base (str | Node | None): 土台のtransform(原点がクランクの支点。回る軸はZ、+Yが上)。
                出力の行列はこのworldMatrixに追従する。Noneならワールド原点。
            inX (float): プッシュロッド側の腕の先のX(腕の空間。cm)。inY と両方0にはできない。
            inY (float): プッシュロッド側の腕の先のY(cm)。
            outX (float): ダンパー側の腕の先のX(腕の空間。cm)。outY と両方0にはできない。
            outY (float): ダンパー側の腕の先のY(cm)。
            rodX (float): プッシュロッドのサスペンション側の端のX(基準の姿勢。cm)。rodY と両方0にはできない。
            rodY (float): プッシュロッドのサスペンション側の端のY(cm)。
            damperX (float): ダンパーの車体側の端のX(cm)。
            damperY (float): ダンパーの車体側の端のY(cm)。
            rodLength (float | None): プッシュロッドの長さ(cm、0より大きい)。Noneなら基準の姿勢の両端の距離
                (上下動が0のときクランクの角度が0になる長さ)。
            maxCompression (float): ダンパーの縮みの限界(cm、0以上)。
            maxExtension (float): ダンパーの伸びの限界(cm、0以上)。
            name (str): 一意なcontainer名。

        Returns:
            BellCrank: containerに travel(プッシュロッドの端の上下動)・inX・inY・outX・outY・rodX・rodY・damperX・damperY・
                rodLength・restLength(上下動が0のときのダンパーの長さ)・maxCompression・maxExtension(keyable)・branch と、
                crankAngle・rodExcess・damperLength・compression・compressionExcess・motionRatio、 ``crankMatrix``
                (支点が原点で、Z軸まわりにクランクの角度だけ回る)・ ``rodEndMatrix`` ・ ``damperEndMatrix``
                (2本の腕の先。向きはクランクと同じ)・ ``rodMatrix`` (プッシュロッドのサスペンション側の端が原点で、
                +Xが腕の先を向く)・ ``damperMatrix`` (ダンパーの車体側の端が原点で、+Xが腕の先を向く)のワールド行列を持つ。

        Raises:
            ValueError: 数値が不正な場合、腕の長さが0の場合、プッシュロッドの端が支点にある場合、基準の姿勢でロッドが
                届かない・余る場合、基準の姿勢で腕とロッドが一直線(死点)の場合、ダンパーの基準の長さが0の場合、
                baseがtransformでない場合、またはnameが既に存在する場合。

        Note:
            全体を内部単位(cm・radian)で組むので、UI単位を変えても自動の unitConversion は入らない。
            交点の選び方 ``branch`` は、基準の姿勢のクランクの角度が0に近い方を生成時に選ぶ。
        """
        values = [("inX", inX), ("inY", inY), ("outX", outX), ("outY", outY), ("rodX", rodX), ("rodY", rodY),
                  ("damperX", damperX), ("damperY", damperY), ("maxCompression", maxCompression),
                  ("maxExtension", maxExtension)]
        if rodLength is not None:
            values.append(("rodLength", rodLength))
        for label, value in values:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(label + " must be a finite number")
        numbers = [float(value) for _, value in values[:8]]
        if math.hypot(numbers[0], numbers[1]) < 1e-4:
            raise ValueError("inX and inY must not both be 0")
        if math.hypot(numbers[2], numbers[3]) < 1e-4:
            raise ValueError("outX and outY must not both be 0")
        if math.hypot(numbers[4], numbers[5]) < 1e-4:
            raise ValueError("rodX and rodY must not both be 0")
        if maxCompression < 0.0 or maxExtension < 0.0:
            raise ValueError("maxCompression and maxExtension must be 0 or more")
        if rodLength is None:
            length = math.hypot(numbers[0] - numbers[4], numbers[1] - numbers[5])
        else:
            length = float(rodLength)
        if length <= 0.0:
            raise ValueError("rodLength must be greater than 0")
        plus = cls._solve(0.0, *numbers, length, 1.0)
        minus = cls._solve(0.0, *numbers, length, -1.0)
        if abs(plus[2]) > 1.0 + 1e-9:
            raise ValueError("The pushrod cannot connect the crank and the suspension at rest")
        if abs(math.sin((plus[0] - minus[0]) / 2.0)) < _DEAD_POINT:
            raise ValueError("The crank arm and the pushrod are in line at rest")
        branch, rest = (1.0, plus[3]) if _wrapped(plus[0]) <= _wrapped(minus[0]) else (-1.0, minus[3])
        if rest < 1e-4:
            raise ValueError("The damper length at rest must be greater than 0")
        if mlib.objExists(name):
            raise ValueError("BellCrank container already exists: " + name)
        if base is not None:
            base = mlib.Node(base)
            if not isinstance(base, mlib.Transform):
                raise ValueError("base must be a transform")
        with nativeUnits():
            graph = cls(mlib.createContainer(name=name))
            graph._build(base, numbers, length, rest, float(maxCompression), float(maxExtension), branch)
        return graph

    def _build(self, base, numbers, length, rest, maxCompression, maxExtension, branch):
        """createの本体(内部単位の中で呼ぶ)。

        Args:
            base (Node | None): 土台のtransform。
            numbers (list[float]): inX・inY・outX・outY・rodX・rodY・damperX・damperY (cm)。
            length (float): プッシュロッドの長さ(cm)。
            rest (float): ダンパーの基準の長さ(cm)。
            maxCompression (float): 縮みの限界(cm)。
            maxExtension (float): 伸びの限界(cm)。
            branch (float): 交点の選び方(+1か-1)。
        """
        owner = self.container
        scalar = ScalarGraph(owner)
        owner.addAttr(longName="travel", attributeType="doubleLinear", defaultValue=0.0, keyable=True)
        names = ("inX", "inY", "outX", "outY", "rodX", "rodY", "damperX", "damperY")
        for attribute, value in zip(names, numbers):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=value, keyable=True)
        owner.addAttr(longName="rodLength", attributeType="doubleLinear", defaultValue=length, minValue=1e-4,
                      keyable=True)
        for attribute, value in (("restLength", rest), ("maxCompression", maxCompression),
                                 ("maxExtension", maxExtension)):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=value, minValue=0.0,
                          keyable=True)
        owner.addAttr(longName="branch", attributeType="double", defaultValue=branch, minValue=-1.0, maxValue=1.0)
        lengths = ["rodExcess", "damperLength", "compression", "compressionExcess"]
        matrices = ["crankMatrix", "rodEndMatrix", "damperEndMatrix", "rodMatrix", "damperMatrix"]
        for attribute in lengths:
            owner.addAttr(longName=attribute, attributeType="doubleLinear")
        owner.addAttr(longName="crankAngle", attributeType="doubleAngle")
        owner.addAttr(longName="motionRatio", attributeType="double")
        for attribute in matrices:
            owner.addAttr(longName=attribute, dataType="matrix")
        inX, inY, outX, outY, rodX, rodY, damperX, damperY = [owner.getPlug(attribute) for attribute in names]
        rod = owner.getPlug("rodLength")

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

        def cross(role, ax, ay, bx, by):
            # ax by - ay bx
            return scalar.sum(role, scalar.multiply(role + "First", ax, by), scalar.multiply(role + "Second", ay, bx),
                              subtract=True)

        # h = rodY + travel、ρ = |(rodX, h)|、c = (s² + ρ² - L²) / (2 s ρ)、c' = clamp(c, -1, 1)、
        # β = atan2(inX h - inY rodX, inX rodX + inY h)、θ = β + branch acos(c')。
        # acos(c') は半角 atan2(sqrt(1 - c'), sqrt(1 + c')) の2倍で求める(c' = -1 でも向きが決まる)。
        height = scalar.sum("height", rodY, owner.getPlug("travel"))
        armSquared = scalar.sum("armSquared", scalar.multiply("inXSquared", inX, inX),
                                scalar.multiply("inYSquared", inY, inY))
        arm = root("arm", armSquared)
        distance = root("distance", scalar.sum("distanceSquaredRaw", scalar.multiply("rodXSquared", rodX, rodX),
                                               scalar.multiply("heightSquared", height, height)))
        distance = scalar.condition("distanceSafe", distance, _MIN_DISTANCE, distance, _MIN_DISTANCE)
        distanceSquared = scalar.multiply("distanceSquared", distance, distance)
        planar = scalar.sum("planar", armSquared, distanceSquared)
        twice = scalar.multiply("twice", scalar.multiply("armDistance", arm, distance), 2.0)
        raw = scalar.multiply("cosine", scalar.sum("numerator", planar, scalar.multiply("rodSquared", rod, rod),
                                                   subtract=True), twice, operation=2)
        limited = self._node("clamp", "cosineClamp")
        raw.connectTo(limited.getPlug("inputR"))
        limited.getPlug("minR").set(-1.0)
        limited.getPlug("maxR").set(1.0)
        cosine = limited.getPlug("outputR")
        halfAngle = angle("halfAngle", root("halfCosine", scalar.sum("onePlus", 1.0, cosine)),
                          root("halfSine", scalar.sum("oneMinus", 1.0, cosine, subtract=True)))
        toward = angle("toward",
                       scalar.sum("towardX", scalar.multiply("inXRodX", inX, rodX),
                                  scalar.multiply("inYHeight", inY, height)),
                       cross("towardY", inX, inY, rodX, height))
        solve = self._node("animBlendNodeAdditiveDA", "solve")
        toward.connectTo(solve.getPlug("inputA"))
        halfAngle.connectTo(solve.getPlug("inputB"))
        solve.getPlug("weightA").set(1.0)
        scalar.multiply("branchDoubled", owner.getPlug("branch"), 2.0).connectTo(solve.getPlug("weightB"))
        solve.getPlug("output").connectTo(owner.getPlug("crankAngle"))
        # rodExcess = sqrt(s² + ρ² - 2 s ρ c') - L
        gap = scalar.sum("gapSquared", planar, scalar.multiply("gapCross", twice, cosine), subtract=True)
        gap = scalar.condition("gapPositive", gap, 0.0, gap, 0.0)
        scalar.sum("rodExcessRaw", root("gap", gap), rod, subtract=True).connectTo(owner.getPlug("rodExcess"))

        def world(role, local):
            # local × 土台のworldMatrix。
            if base is None:
                return local
            node = self._node("multMatrix", role + "World")
            local.connectTo(node.getPlug("matrixIn")[0])
            base.getPlug("worldMatrix")[0].connectTo(node.getPlug("matrixIn")[1])
            return node.getPlug("matrixSum")

        def point(role, x, y):
            # T(x, y, 0)
            node = self._node("composeMatrix", role)
            x.connectTo(node.getPlug("inputTranslateX"))
            y.connectTo(node.getPlug("inputTranslateY"))
            return node.getPlug("outputMatrix")

        # crank = R_z(θ)・base、rodEnd = T(inX, inY, 0)・crank、damperEnd = T(outX, outY, 0)・crank。
        # 腕の先の土台の空間での位置 A・B は、土台を掛ける前の行列を分解して読む。
        pivot = self._node("composeMatrix", "crankLocal")
        owner.getPlug("crankAngle").connectTo(pivot.getPlug("inputRotateZ"))
        world("crank", pivot.getPlug("outputMatrix")).connectTo(owner.getPlug("crankMatrix"))
        tips = {}
        for role, x, y in (("rodEnd", inX, inY), ("damperEnd", outX, outY)):
            local = self._node("multMatrix", role + "Local")
            point(role + "Offset", x, y).connectTo(local.getPlug("matrixIn")[0])
            pivot.getPlug("outputMatrix").connectTo(local.getPlug("matrixIn")[1])
            world(role, local.getPlug("matrixSum")).connectTo(owner.getPlug(role + "Matrix"))
            read = self._node("decomposeMatrix", role + "Position")
            local.getPlug("matrixSum").connectTo(read.getPlug("inputMatrix"))
            tips[role] = (read.getPlug("outputTranslateX"), read.getPlug("outputTranslateY"))
        # rod・damper は、固定側の端の位置で +X が腕の先を向き、+Z が土台のZ(クランクの軸)に合う行列。
        for role, x, y, target in (("rod", rodX, height, "rodEndMatrix"), ("damper", damperX, damperY, "damperEndMatrix")):
            mounted = world(role + "Mount", point(role + "MountLocal", x, y))
            aim = self._node("aimMatrix", role + "Aim")
            mounted.connectTo(aim.getPlug("inputMatrix"))
            owner.getPlug(target).connectTo(aim.getPlug("primaryTargetMatrix"))
            aim.getPlug("primaryMode").set(1)
            aim.getPlug("primaryInputAxis").set((1.0, 0.0, 0.0))
            aim.getPlug("primaryTargetVector").set((0.0, 0.0, 0.0))
            aim.getPlug("secondaryMode").set(2)
            aim.getPlug("secondaryInputAxis").set((0.0, 0.0, 1.0))
            aim.getPlug("secondaryTargetVector").set((0.0, 0.0, 1.0))
            mounted.connectTo(aim.getPlug("secondaryTargetMatrix"))
            aim.getPlug("outputMatrix").connectTo(owner.getPlug(role + "Matrix"))
        # damperLength = |B - D|、compression = restLength - damperLength、
        # compressionExcess = compression - clamp(compression, -maxExtension, maxCompression)
        (tipX, tipY), (endX, endY) = tips["rodEnd"], tips["damperEnd"]
        offsetX = scalar.sum("damperOffsetX", endX, damperX, subtract=True)
        offsetY = scalar.sum("damperOffsetY", endY, damperY, subtract=True)
        damper = root("damperDistance", scalar.sum("damperSquared", scalar.multiply("damperOffsetXSquared", offsetX, offsetX),
                                                   scalar.multiply("damperOffsetYSquared", offsetY, offsetY)))
        damper = scalar.condition("damperSafe", damper, _MIN_DISTANCE, damper, _MIN_DISTANCE)
        damper.connectTo(owner.getPlug("damperLength"))
        scalar.sum("compressionRaw", owner.getPlug("restLength"), damper,
                   subtract=True).connectTo(owner.getPlug("compression"))
        clamp = self._node("clamp", "compressionClamp")
        owner.getPlug("compression").connectTo(clamp.getPlug("inputR"))
        scalar.multiply("maxExtensionNegative", owner.getPlug("maxExtension"), -1.0).connectTo(clamp.getPlug("minR"))
        owner.getPlug("maxCompression").connectTo(clamp.getPlug("maxR"))
        scalar.sum("compressionOver", owner.getPlug("compression"), clamp.getPlug("outputR"),
                   subtract=True).connectTo(owner.getPlug("compressionExcess"))
        # motionRatio = -((D × B)_z / damperLength)・((A_y - h) / (rodX A_y - h A_x))。
        # 分母は s ρ branch sqrt(1 - c²) に等しいので、1 - c² が小さい(死点・届かない・余る)ときは0にする。
        gate = scalar.sum("ratioGate", 1.0, scalar.multiply("cosineSquared", raw, raw), subtract=True)
        denominator = scalar.condition("ratioDenominator", gate, _RATIO_GATE, cross("ratioCross", rodX, height, tipX, tipY),
                                       1.0)
        turning = scalar.multiply("turning", scalar.sum("ratioRise", tipY, height, subtract=True), denominator,
                                  operation=2)
        shortening = scalar.multiply("shortening", cross("damperCross", damperX, damperY, endX, endY), damper,
                                     operation=2)
        ratio = scalar.multiply("ratioNegative", scalar.multiply("ratioRaw", shortening, turning), -1.0)
        scalar.condition("ratioSafe", gate, _RATIO_GATE, ratio, 0.0).connectTo(owner.getPlug("motionRatio"))
        owner.setAttrFlags(lengths + ["crankAngle", "motionRatio"] + matrices, keyable=False)


def _wrapped(angle):
    """-π〜π へ折り返した角度の大きさを返す。

    Args:
        angle (float): 角度(radian)。

    Returns:
        float: 折り返した角度の絶対値。
    """
    return abs(math.atan2(math.sin(angle), math.cos(angle)))

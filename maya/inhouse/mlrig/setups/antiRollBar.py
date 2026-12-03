"""左右の車輪の上下動から、スタビライザー(アンチロールバー)の腕の角度・棒のねじれ・リンクの行列を求める標準DGを構築する。"""

import math

import mlib
from mlib.common.scalarGraph import ScalarGraph
from mlib.decorator import nativeUnits, undoTransaction

from mlrig.setups.twistDistribution import TwistDistribution

#: 棒の軸からリンクの下の端までの距離の下限(cm)。0での割り算を避ける。
_MIN_DISTANCE = 1e-6
#: 基準の姿勢で、腕とリンクが一直線(死点)とみなす角度(radian)。
_DEAD_POINT = 1e-4
#: 棒の途中の行列の数の上限。
_MAX_COUNT = 64


class AntiRollBar(TwistDistribution):
    """左右の車輪の上下動から、スタビライザーの左右の腕の角度と棒のねじれを求める標準DG。

    土台の空間(土台のtransformのローカル)で、棒の軸(車体のブッシュで支えられて回る軸)を原点を通るX、上を+Y、車の前を+Zとする。
    棒の両端 ``(±halfWidth, 0, 0)`` に腕が付き、腕は棒の軸(X)のまわりに回る。腕の先は腕の空間で ``(0, armY, armZ)`` 。
    リンク(腕の先とサスペンションをつなぐ棒)のサスペンション側の端 ``M`` は、基準の姿勢で腕の付け根から
    ``(±mountX, mountY, mountZ)`` にあり、その側の車輪の上下動 ``travel`` だけ上へ動く。リンクは長さ ``L`` の剛体なので
    ``|腕の先 - M| = L`` 。これを棒の軸に垂直な面で見ると、半径 ``s`` (腕の長さ)の円と ``M`` を中心とする円の交点で、
    ``cos(φ - β) = (s² + ρ² + mountX² - L²) / (2 s ρ)`` ( ``ρ`` は軸から ``M`` までの面内の距離、 ``β`` は腕の基準の向きから
    ``M`` の方向までの角度)から腕の角度 ``φ = β + branch · acos(…)`` が左右それぞれに決まる。
    左右の角度の差 ``twist = φ左 - φ右`` が棒のねじれで、左右が同じだけ動けば0(棒は回るだけ)、逆へ動くと大きくなる。
    ``maxTwist`` を超えたねじれは ``twistExcess`` へ、リンクが届かない・余るときの両端の距離の過不足は
    ``leftExcess`` ・ ``rightExcess`` へ出す。棒の途中の行列 ``barMatrix`` は、右端から左端へ角度を線形に配る。
    フレームごとのPython・エクスプレッションは使わない。
    """

    @staticmethod
    def restLength(armY, armZ, mountX, mountY, mountZ):
        """基準の姿勢(上下動が0、腕の角度が0)での、リンクの両端の距離を返す。

        Args:
            armY (float): 腕の先のY(腕の空間)。
            armZ (float): 腕の先のZ。
            mountX (float): リンクのサスペンション側の端の、腕の付け根からの横のずれ。
            mountY (float): リンクのサスペンション側の端のY。
            mountZ (float): リンクのサスペンション側の端のZ。

        Returns:
            float: 両端の距離。
        """
        return math.sqrt(mountX ** 2 + (mountY - armY) ** 2 + (mountZ - armZ) ** 2)

    @staticmethod
    def _solve(travel, armY, armZ, mountX, mountY, mountZ, length, branch):
        """片側の上下動から、腕の角度と両端の距離の過不足を解く。

        Args:
            travel (float): その側の車輪の上下動。
            armY (float): 腕の先のY。
            armZ (float): 腕の先のZ。
            mountX (float): リンクのサスペンション側の端の横のずれ。
            mountY (float): リンクのサスペンション側の端のY。
            mountZ (float): リンクのサスペンション側の端のZ。
            length (float): リンクの長さ。
            branch (float): 交点の選び方(+1か-1)。

        Returns:
            tuple[float, float, float]: (腕の角度(radian), 両端の距離 - リンクの長さ, 止める前の余弦)。
        """
        height = mountY + travel
        armSquared = armY * armY + armZ * armZ
        arm = math.sqrt(armSquared)
        distance = max(math.hypot(height, mountZ), _MIN_DISTANCE)
        cosine = (armSquared + distance * distance + mountX * mountX - length * length) / (2.0 * arm * distance)
        clamped = min(max(cosine, -1.0), 1.0)
        toward = math.atan2(armY * mountZ - armZ * height, armY * height + armZ * mountZ)
        flat = max(armSquared + distance * distance - 2.0 * arm * distance * clamped, 0.0)
        return toward + branch * math.acos(clamped), math.sqrt(flat + mountX * mountX) - length, cosine

    @classmethod
    def evaluate(cls, leftTravel, rightTravel, armY, armZ, mountX, mountY, mountZ, linkLength, maxTwist, branch=1.0):
        """左右の腕の角度・棒のねじれ・過不足を計算する(DGと同じ式のPython版)。

        Args:
            leftTravel (float): 左(+X側)の車輪の上下動(上が正)。
            rightTravel (float): 右(-X側)の車輪の上下動。
            armY (float): 腕の先のY(腕の空間。travelと同じ単位)。
            armZ (float): 腕の先のZ。
            mountX (float): リンクのサスペンション側の端の、腕の付け根からの横のずれ(外が正)。
            mountY (float): リンクのサスペンション側の端のY(基準の姿勢)。
            mountZ (float): リンクのサスペンション側の端のZ。
            linkLength (float): リンクの長さ。
            maxTwist (float): ねじれの限界(度、0以上)。
            branch (float): 交点の選び方(+1か-1。containerの ``branch`` )。

        Returns:
            dict[str, float]: leftExcess・rightExcess(長さ)と、leftAngle・rightAngle・barAngle・twist・twistExcess
            (度。X軸まわりで、+Yが+Zへ向く回転が正。barAngleは左右の平均、twistは左 - 右)。
        """
        left = cls._solve(leftTravel, armY, armZ, mountX, mountY, mountZ, linkLength, branch)
        right = cls._solve(rightTravel, armY, armZ, mountX, mountY, mountZ, linkLength, branch)
        twist = math.degrees(left[0] - right[0])
        return {"leftExcess": left[1], "rightExcess": right[1],
                "leftAngle": math.degrees(left[0]), "rightAngle": math.degrees(right[0]),
                "barAngle": math.degrees((left[0] + right[0]) / 2.0), "twist": twist,
                "twistExcess": twist - min(max(twist, -maxTwist), maxTwist)}

    @classmethod
    @undoTransaction("mlrig.AntiRollBar.create")
    def create(cls, base=None, halfWidth=4.0, armY=0.0, armZ=-2.0, mountX=0.0, mountY=-1.5, mountZ=-2.0,
               linkLength=None, maxTwist=30.0, count=5, name="antiRollBar"):
        """スタビライザーの計算containerを作る。

        Args:
            base (str | Node | None): 土台のtransform(原点が棒の中央。+Xが車の左、+Yが上、+Zが車の前。棒の軸はX)。
                出力の行列はこのworldMatrixに追従する。Noneならワールド原点。
            halfWidth (float): 棒の中央から腕の付け根までの距離(cm、0より大きい)。
            armY (float): 腕の先(リンクの棒側の端)のY(腕の空間。cm)。
            armZ (float): 腕の先のZ(cm)。armY と両方0にはできない。既定の負は後ろ向きの腕。
            mountX (float): リンクのサスペンション側の端の、腕の付け根からの横のずれ(外が正。cm)。
            mountY (float): リンクのサスペンション側の端のY(基準の姿勢。cm)。
            mountZ (float): リンクのサスペンション側の端のZ(cm)。
            linkLength (float | None): リンクの長さ(cm、0より大きい)。Noneなら基準の姿勢の両端の距離
                (上下動が0のとき腕の角度が0になる長さ)。
            maxTwist (float): ねじれの限界(度、0以上)。
            count (int): 棒の途中の行列 ``barMatrix`` の数(2以上。右端から左端まで等間隔)。
            name (str): 一意なcontainer名。

        Returns:
            AntiRollBar: containerに leftTravel・rightTravel(左右の車輪の上下動)・halfWidth・armY・armZ・mountX・mountY・
                mountZ・linkLength・maxTwist(keyable)・branch・barCount と、leftAngle・rightAngle・barAngle・twist・
                twistExcess・leftExcess・rightExcess、 ``leftArmMatrix`` ・ ``rightArmMatrix`` (腕の付け根が原点で、
                X軸まわりに腕の角度だけ回る)・ ``leftTipMatrix`` ・ ``rightTipMatrix`` (腕の先。向きは腕と同じ)・
                ``leftLinkMatrix`` ・ ``rightLinkMatrix`` (リンクのサスペンション側の端が原点で、+Xが腕の先を向く)・
                ``barMatrix`` (棒の途中。右端から左端へ角度を線形に配る)のワールド行列を持つ。

        Raises:
            ValueError: 数値が不正な場合、armY と armZ が両方0の場合、基準の姿勢でリンクが届かない・余る場合、
                基準の姿勢で腕とリンクが一直線(死点)の場合、baseがtransformでない場合、またはnameが既に存在する場合。

        Note:
            全体を内部単位(cm・radian)で組むので、UI単位を変えても自動の unitConversion は入らない。
            交点の選び方 ``branch`` は、基準の姿勢の腕の角度が0に近い方を生成時に選ぶ。
        """
        values = [("armY", armY), ("armZ", armZ), ("mountX", mountX), ("mountY", mountY), ("mountZ", mountZ),
                  ("halfWidth", halfWidth), ("maxTwist", maxTwist)]
        if linkLength is not None:
            values.append(("linkLength", linkLength))
        for label, value in values:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(label + " must be a finite number")
        if isinstance(count, bool) or not isinstance(count, int) or not 2 <= count <= _MAX_COUNT:
            raise ValueError("count must be an integer from 2 to {}".format(_MAX_COUNT))
        numbers = [float(value) for _, value in values[:5]]
        if math.hypot(numbers[0], numbers[1]) < 1e-4:
            raise ValueError("armY and armZ must not both be 0")
        if halfWidth <= 0.0:
            raise ValueError("halfWidth must be greater than 0")
        if maxTwist < 0.0:
            raise ValueError("maxTwist must be 0 or more")
        if linkLength is None:
            length = cls.restLength(*numbers)
        else:
            length = float(linkLength)
        if length <= 0.0:
            raise ValueError("linkLength must be greater than 0")
        plus = cls._solve(0.0, *numbers, length, 1.0)
        minus = cls._solve(0.0, *numbers, length, -1.0)
        if abs(plus[2]) > 1.0 + 1e-9:
            raise ValueError("The link cannot connect the arm and the suspension at rest")
        if abs(math.sin((plus[0] - minus[0]) / 2.0)) < _DEAD_POINT:
            raise ValueError("The arm and the link are in line at rest")

        def wrapped(angle):
            # -π〜π へ折り返した角度の大きさ。
            return abs(math.atan2(math.sin(angle), math.cos(angle)))

        branch = 1.0 if wrapped(plus[0]) <= wrapped(minus[0]) else -1.0
        if mlib.objExists(name):
            raise ValueError("AntiRollBar container already exists: " + name)
        if base is not None:
            base = mlib.Node(base)
            if not isinstance(base, mlib.Transform):
                raise ValueError("base must be a transform")
        with nativeUnits():
            graph = cls(mlib.createContainer(name=name))
            graph._build(base, float(halfWidth), numbers, length, math.radians(maxTwist), count, branch)
        return graph

    def _build(self, base, halfWidth, numbers, length, maxTwist, count, branch):
        """createの本体(内部単位の中で呼ぶ)。

        Args:
            base (Node | None): 土台のtransform。
            halfWidth (float): 棒の中央から腕の付け根までの距離(cm)。
            numbers (list[float]): armY・armZ・mountX・mountY・mountZ (cm)。
            length (float): リンクの長さ(cm)。
            maxTwist (float): ねじれの限界(radian)。
            count (int): 棒の途中の行列の数。
            branch (float): 交点の選び方(+1か-1)。
        """
        owner = self.container
        scalar = ScalarGraph(owner)
        for attribute in ("leftTravel", "rightTravel"):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=0.0, keyable=True)
        owner.addAttr(longName="halfWidth", attributeType="doubleLinear", defaultValue=halfWidth, minValue=1e-4,
                      keyable=True)
        for attribute, value in zip(("armY", "armZ", "mountX", "mountY", "mountZ"), numbers):
            owner.addAttr(longName=attribute, attributeType="doubleLinear", defaultValue=value, keyable=True)
        owner.addAttr(longName="linkLength", attributeType="doubleLinear", defaultValue=length, minValue=1e-4,
                      keyable=True)
        owner.addAttr(longName="maxTwist", attributeType="doubleAngle", minValue=0.0, keyable=True)
        owner.getPlug("maxTwist").set(maxTwist, unit="rad")
        owner.addAttr(longName="branch", attributeType="double", defaultValue=branch, minValue=-1.0, maxValue=1.0)
        owner.addAttr(longName="barCount", attributeType="long", defaultValue=count)
        lengths = ["leftExcess", "rightExcess"]
        angles = ["leftAngle", "rightAngle", "barAngle", "twist", "twistExcess"]
        matrices = ["leftArmMatrix", "rightArmMatrix", "leftTipMatrix", "rightTipMatrix", "leftLinkMatrix",
                    "rightLinkMatrix"]
        for attribute in lengths:
            owner.addAttr(longName=attribute, attributeType="doubleLinear")
        for attribute in angles:
            owner.addAttr(longName=attribute, attributeType="doubleAngle")
        for attribute in matrices:
            owner.addAttr(longName=attribute, dataType="matrix")
        owner.addAttr(longName="barMatrix", dataType="matrix", multi=True)
        armY, armZ = owner.getPlug("armY"), owner.getPlug("armZ")
        mountX, mountY, mountZ = owner.getPlug("mountX"), owner.getPlug("mountY"), owner.getPlug("mountZ")
        link = owner.getPlug("linkLength")
        half = owner.getPlug("halfWidth")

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

        def blend(role, first, firstWeight, second, secondWeight, target=None):
            # firstWeight × first + secondWeight × second の角度。
            node = self._node("animBlendNodeAdditiveDA", role)
            first.connectTo(node.getPlug("inputA"))
            second.connectTo(node.getPlug("inputB"))
            node.getPlug("weightA").set(firstWeight)
            if isinstance(secondWeight, float):
                node.getPlug("weightB").set(secondWeight)
            else:
                secondWeight.connectTo(node.getPlug("weightB"))
            if target is not None:
                node.getPlug("output").connectTo(owner.getPlug(target))
            return node.getPlug("output")

        armSquared = scalar.sum("armSquared", scalar.multiply("armYSquared", armY, armY),
                                scalar.multiply("armZSquared", armZ, armZ))
        arm = root("arm", armSquared)
        linkSquared = scalar.multiply("linkSquared", link, link)
        offsetSquared = scalar.multiply("mountXSquared", mountX, mountX)
        depthSquared = scalar.multiply("mountZSquared", mountZ, mountZ)
        doubled = scalar.multiply("branchDoubled", owner.getPlug("branch"), 2.0)
        heights = {}

        def solve(side):
            # h = mountY + travel、ρ = |(h, mountZ)|、c = (s² + ρ² + mountX² - L²) / (2 s ρ)、c' = clamp(c, -1, 1)、
            # β = atan2(armY mountZ - armZ h, armY h + armZ mountZ)、φ = β + branch acos(c')。
            # acos(c') は半角 atan2(sqrt(1 - c'), sqrt(1 + c')) の2倍で求める(c' = -1 でも向きが決まる)。
            height = scalar.sum(side + "Height", mountY, owner.getPlug(side + "Travel"))
            heights[side] = height
            distance = root(side + "Distance", scalar.sum(
                side + "FlatSquared", scalar.multiply(side + "HeightSquared", height, height), depthSquared))
            distance = scalar.condition(side + "DistanceSafe", distance, _MIN_DISTANCE, distance, _MIN_DISTANCE)
            distanceSquared = scalar.multiply(side + "DistanceSquared", distance, distance)
            numerator = scalar.sum(side + "Numerator", scalar.sum(
                side + "NumeratorSum", scalar.sum(side + "Planar", armSquared, distanceSquared), offsetSquared),
                linkSquared, subtract=True)
            twice = scalar.multiply(side + "Twice", scalar.multiply(side + "ArmDistance", arm, distance), 2.0)
            limited = self._node("clamp", side + "CosineClamp")
            scalar.multiply(side + "Cosine", numerator, twice, operation=2).connectTo(limited.getPlug("inputR"))
            limited.getPlug("minR").set(-1.0)
            limited.getPlug("maxR").set(1.0)
            cosine = limited.getPlug("outputR")
            halfAngle = angle(side + "HalfAngle",
                              root(side + "HalfCosine", scalar.sum(side + "OnePlus", 1.0, cosine)),
                              root(side + "HalfSine", scalar.sum(side + "OneMinus", 1.0, cosine, subtract=True)))
            toward = angle(
                side + "Toward",
                scalar.sum(side + "TowardX", scalar.multiply(side + "YY", armY, height),
                           scalar.multiply(side + "ZZ", armZ, mountZ)),
                scalar.sum(side + "TowardY", scalar.multiply(side + "YZ", armY, mountZ),
                           scalar.multiply(side + "ZY", armZ, height), subtract=True))
            blend(side + "Solve", toward, 1.0, halfAngle, doubled, side + "Angle")
            # excess = sqrt(s² + ρ² - 2 s ρ c' + mountX²) - L
            flat = scalar.sum(side + "GapFlat", scalar.sum(side + "GapPlanar", armSquared, distanceSquared),
                              scalar.multiply(side + "GapCross", twice, cosine), subtract=True)
            flat = scalar.condition(side + "GapFlatPositive", flat, 0.0, flat, 0.0)
            scalar.sum(side + "ExcessRaw", root(side + "Gap", scalar.sum(side + "GapSquared", flat, offsetSquared)),
                       link, subtract=True).connectTo(owner.getPlug(side + "Excess"))
            return owner.getPlug(side + "Angle")

        left, right = solve("left"), solve("right")
        # barAngle = (φ左 + φ右) / 2、twist = φ左 - φ右、twistExcess = twist - clamp(twist, -maxTwist, maxTwist)
        blend("barAverage", left, 0.5, right, 0.5, "barAngle")
        blend("twistDifference", left, 1.0, right, -1.0, "twist")
        clamp = self._node("clamp", "twistClamp")
        owner.getPlug("twist").connectTo(clamp.getPlug("inputR"))
        scalar.multiply("maxTwistNegative", owner.getPlug("maxTwist"), -1.0).connectTo(clamp.getPlug("minR"))
        owner.getPlug("maxTwist").connectTo(clamp.getPlug("maxR"))
        blend("twistOver", owner.getPlug("twist"), 1.0, clamp.getPlug("outputR"), -1.0, "twistExcess")

        def world(role, local, parent=None):
            # local × parent(または土台のworldMatrix)。
            if parent is None and base is None:
                return local
            node = self._node("multMatrix", role + "World")
            local.connectTo(node.getPlug("matrixIn")[0])
            (base.getPlug("worldMatrix")[0] if parent is None else parent).connectTo(node.getPlug("matrixIn")[1])
            return node.getPlug("matrixSum")

        # arm = R_x(φ)・T(±halfWidth, 0, 0)・base、tip = T(0, armY, armZ)・arm、
        # mount = T(±(halfWidth + mountX), mountY + travel, mountZ)・base、link = mount の位置で +X が tip を向く。
        negativeHalf = scalar.multiply("halfWidthNegative", half, -1.0)
        outside = scalar.sum("mountOutside", half, mountX)
        for side, along, outer in (("left", half, outside),
                                   ("right", negativeHalf, scalar.multiply("mountOutsideNegative", outside, -1.0))):
            pivot = self._node("composeMatrix", side + "ArmLocal")
            owner.getPlug(side + "Angle").connectTo(pivot.getPlug("inputRotateX"))
            along.connectTo(pivot.getPlug("inputTranslateX"))
            world(side + "Arm", pivot.getPlug("outputMatrix")).connectTo(owner.getPlug(side + "ArmMatrix"))
            tip = self._node("composeMatrix", side + "TipLocal")
            armY.connectTo(tip.getPlug("inputTranslateY"))
            armZ.connectTo(tip.getPlug("inputTranslateZ"))
            world(side + "Tip", tip.getPlug("outputMatrix"),
                  owner.getPlug(side + "ArmMatrix")).connectTo(owner.getPlug(side + "TipMatrix"))
            mount = self._node("composeMatrix", side + "MountLocal")
            outer.connectTo(mount.getPlug("inputTranslateX"))
            heights[side].connectTo(mount.getPlug("inputTranslateY"))
            mountZ.connectTo(mount.getPlug("inputTranslateZ"))
            mounted = world(side + "Mount", mount.getPlug("outputMatrix"))
            aim = self._node("aimMatrix", side + "LinkAim")
            mounted.connectTo(aim.getPlug("inputMatrix"))
            owner.getPlug(side + "TipMatrix").connectTo(aim.getPlug("primaryTargetMatrix"))
            aim.getPlug("primaryMode").set(1)
            aim.getPlug("primaryInputAxis").set((1.0, 0.0, 0.0))
            aim.getPlug("primaryTargetVector").set((0.0, 0.0, 0.0))
            aim.getPlug("secondaryMode").set(2)
            aim.getPlug("secondaryInputAxis").set((0.0, 1.0, 0.0))
            aim.getPlug("secondaryTargetVector").set((1.0, 0.0, 0.0))
            mounted.connectTo(aim.getPlug("secondaryTargetMatrix"))
            aim.getPlug("outputMatrix").connectTo(owner.getPlug(side + "LinkMatrix"))
        # bar[i] = R_x((1 - t) φ右 + t φ左)・T((2t - 1) halfWidth, 0, 0)・base、t = i / (count - 1)
        for index in range(count):
            ratio = index / float(count - 1)
            role = "bar{}".format(index)
            section = self._node("composeMatrix", role + "Local")
            blend(role + "Angle", right, 1.0 - ratio, left, ratio).connectTo(section.getPlug("inputRotateX"))
            scalar.multiply(role + "Along", half, 2.0 * ratio - 1.0).connectTo(section.getPlug("inputTranslateX"))
            world(role, section.getPlug("outputMatrix")).connectTo(owner.getPlug("barMatrix")[index])
        owner.setAttrFlags(lengths + angles + matrices, keyable=False)

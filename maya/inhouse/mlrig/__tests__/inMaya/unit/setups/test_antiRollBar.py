"""AntiRollBarの腕の角度・ねじれ・行列を、式と幾何の条件(リンクの長さ・腕の先の位置)で確認する。"""

import math
import unittest

from maya import cmds
from maya.api import OpenMaya as om

from mlrig.setups import AntiRollBar

#: 既定の寸法(armY, armZ, mountX, mountY, mountZ)。
DEFAULT = (0.0, -2.0, 0.0, -1.5, -2.0)


def _matrix(owner, attribute):
    """containerの行列アトリビュートの値。"""
    return om.MMatrix(cmds.getAttr("{}.{}".format(owner, attribute)))


class AntiRollBarTest(unittest.TestCase):
    """標準ノードの数値評価・幾何の条件・範囲の端・単位・引数検査を確認する。"""

    def setUp(self):
        """移動・回転した土台を作る。"""
        cmds.file(new=True, force=True)
        cmds.currentUnit(angle="deg", linear="cm")
        self.base = cmds.createNode("transform", name="barBase")
        cmds.setAttr(self.base + ".translate", 3, 7, -2)
        cmds.setAttr(self.base + ".rotate", 20, -35, 12)

    def check(self, owner, left=0.0, right=0.0, geometry=DEFAULT, length=None, limit=30.0, halfWidth=4.0, base=None,
              count=5, tolerance=3e-3):
        """値の出力を式と比べ、行列が機構の条件を満たすことを、角度の式から独立に確かめる。"""
        owner = str(owner)
        if length is None:
            length = AntiRollBar.restLength(*geometry)
        branch = cmds.getAttr(owner + ".branch")
        expected = AntiRollBar.evaluate(left, right, *geometry, length, limit, branch)
        for attribute, value in expected.items():
            delta = tolerance if attribute.endswith("Excess") and attribute != "twistExcess" else 0.04
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), value, delta=delta, msg=attribute)
        world = om.MMatrix(cmds.getAttr(base + ".worldMatrix[0]")) if base else om.MMatrix()
        inverse = world.inverse()
        armY, armZ, mountX, mountY, mountZ = geometry
        for side, sign, travel in (("left", 1.0, left), ("right", -1.0, right)):
            arm = _matrix(owner, side + "ArmMatrix") * inverse
            tip = om.MPoint() * (_matrix(owner, side + "TipMatrix") * inverse)
            link = _matrix(owner, side + "LinkMatrix") * inverse
            # 腕: 付け根が(±halfWidth, 0, 0)で、棒の軸(X)は土台と同じ向き。X軸まわりにだけ回る。
            self.assertTrue((om.MPoint() * arm).isEquivalent(om.MPoint(sign * halfWidth, 0.0, 0.0), tolerance))
            self.assertTrue((om.MVector(1, 0, 0) * arm).isEquivalent(om.MVector(1, 0, 0), 1e-4))
            up = om.MVector(0, 1, 0) * arm
            angle = math.radians(expected[side + "Angle"])
            self.assertAlmostEqual(math.degrees(math.atan2(up.z, up.y)),
                                   math.degrees(math.atan2(math.sin(angle), math.cos(angle))), delta=0.04)
            # 腕の先は腕に固定。棒の軸からの距離が変わらず、腕の付け根と同じX。
            self.assertTrue((om.MPoint(0.0, armY, armZ) * arm).isEquivalent(tip, tolerance))
            self.assertAlmostEqual(math.hypot(tip.y, tip.z), math.hypot(armY, armZ), delta=tolerance)
            self.assertAlmostEqual(tip.x, sign * halfWidth, delta=tolerance)
            # リンクのサスペンション側の端は、その側の上下動だけ上へ動く。
            mount = om.MPoint() * link
            self.assertTrue(mount.isEquivalent(
                om.MPoint(sign * (halfWidth + mountX), mountY + travel, mountZ), tolerance))
            # リンクは剛体: 両端の距離が linkLength + excess(届く範囲では excess が0)。+Xが腕の先を向く。
            reach = (tip - mount).length()
            self.assertAlmostEqual(reach, length + expected[side + "Excess"], delta=tolerance)
            self.assertTrue((om.MPoint(reach, 0.0, 0.0) * link).isEquivalent(tip, tolerance))
        # 棒の途中: 右端から左端へ等間隔で、角度は右から左へ線形に変わる。両端は腕と同じ行列。
        self.assertEqual(cmds.getAttr(owner + ".barMatrix", size=True), count)
        for index in range(count):
            ratio = index / float(count - 1)
            section = _matrix(owner, "barMatrix[{}]".format(index)) * inverse
            self.assertTrue((om.MPoint() * section).isEquivalent(
                om.MPoint((2.0 * ratio - 1.0) * halfWidth, 0.0, 0.0), tolerance))
            up = om.MVector(0, 1, 0) * section
            angle = math.radians((1.0 - ratio) * expected["rightAngle"] + ratio * expected["leftAngle"])
            self.assertAlmostEqual(math.degrees(math.atan2(up.z, up.y)),
                                   math.degrees(math.atan2(math.sin(angle), math.cos(angle))), delta=0.04)
        self.assertTrue((_matrix(owner, "barMatrix[0]")).isEquivalent(_matrix(owner, "rightArmMatrix"), 1e-3))
        self.assertTrue((_matrix(owner, "barMatrix[{}]".format(count - 1))).isEquivalent(
            _matrix(owner, "leftArmMatrix"), 1e-3))
        return expected

    def test_rest_pose(self):
        """上下動が0では、角度・ねじれ・過不足が0で、腕は土台と同じ向き。"""
        owner = str(AntiRollBar.create(self.base).container)
        for attribute in ("leftAngle", "rightAngle", "barAngle", "twist", "twistExcess", "leftExcess", "rightExcess"):
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), 0.0, delta=3e-3, msg=attribute)
        self.assertAlmostEqual(cmds.getAttr(owner + ".linkLength"), 1.5, places=6)
        self.assertAlmostEqual(cmds.getAttr(owner + ".branch"), 1.0)
        self.assertEqual(cmds.getAttr(owner + ".barCount"), 5)
        inverse = om.MMatrix(cmds.getAttr(self.base + ".worldInverseMatrix[0]"))
        arm = _matrix(owner, "leftArmMatrix") * inverse
        self.assertTrue(arm.isEquivalent(om.MMatrix(((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (4, 0, 0, 1))), 1e-4))
        self.check(owner, base=self.base)

    def test_heave(self):
        """左右が同じだけ動くと、棒は回るだけでねじれない。後ろ向きの腕は上がると角度が正。"""
        owner = str(AntiRollBar.create(self.base).container)
        previous = None
        for travel in (-1.0, -0.5, 0.0, 0.4, 0.9, 1.3):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".leftTravel", travel)
                cmds.setAttr(owner + ".rightTravel", travel)
                expected = self.check(owner, left=travel, right=travel, base=self.base)
                self.assertAlmostEqual(cmds.getAttr(owner + ".twist"), 0.0, delta=1e-3)
                self.assertAlmostEqual(cmds.getAttr(owner + ".barAngle"), expected["leftAngle"], delta=0.04)
                self.assertAlmostEqual(expected["leftExcess"], 0.0, places=9)
                if previous is not None:
                    self.assertGreater(expected["leftAngle"], previous + 5.0)
                previous = expected["leftAngle"]
        self.assertGreater(previous, 30.0)

    def test_roll(self):
        """左右が逆へ動くと、ねじれが出る。左が上・右が下なら twist は正で、棒の平均の角度は小さい。"""
        owner = str(AntiRollBar.create(self.base, maxTwist=90.0).container)
        previous = 0.0
        for travel in (0.2, 0.5, 0.8, 1.1):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".leftTravel", travel)
                cmds.setAttr(owner + ".rightTravel", -travel)
                expected = self.check(owner, left=travel, right=-travel, limit=90.0, base=self.base)
                self.assertGreater(expected["leftAngle"], 0.0)
                self.assertLess(expected["rightAngle"], 0.0)
                self.assertAlmostEqual(expected["twist"], expected["leftAngle"] - expected["rightAngle"], places=9)
                self.assertGreater(expected["twist"], previous + 5.0)
                self.assertLess(abs(expected["barAngle"]), abs(expected["twist"]) / 4.0)
                previous = expected["twist"]
        # 左右を入れ替えると符号が反転する。
        cmds.setAttr(owner + ".leftTravel", -1.1)
        cmds.setAttr(owner + ".rightTravel", 1.1)
        self.assertAlmostEqual(cmds.getAttr(owner + ".twist"), -previous, delta=0.04)
        # 片側だけ動かす(片輪の乗り上げ): 動いた側の腕だけ回る。
        cmds.setAttr(owner + ".leftTravel", 0.0)
        expected = self.check(owner, right=1.1, limit=90.0, base=self.base)
        self.assertAlmostEqual(expected["leftAngle"], 0.0, places=6)
        self.assertAlmostEqual(expected["twist"], -expected["rightAngle"], places=9)

    def test_twist_limit(self):
        """maxTwist の外は twistExcess に超えた量が出て、戻すと0へ戻る。腕の角度そのものは止めない。"""
        owner = str(AntiRollBar.create(self.base, maxTwist=20.0).container)
        seen = []
        for left, right in ((0.2, -0.2), (0.5, -0.5), (1.0, -1.0), (-1.0, 1.0), (0.1, 0.0), (0.0, 0.0)):
            with self.subTest(left=left, right=right):
                cmds.setAttr(owner + ".leftTravel", left)
                cmds.setAttr(owner + ".rightTravel", right)
                expected = self.check(owner, left=left, right=right, limit=20.0, base=self.base)
                if abs(expected["twist"]) > 20.0:
                    self.assertAlmostEqual(abs(expected["twistExcess"]), abs(expected["twist"]) - 20.0, places=9)
                    self.assertGreater(expected["twistExcess"] * expected["twist"], 0.0)
                else:
                    self.assertEqual(expected["twistExcess"], 0.0)
                seen.append(expected["twistExcess"])
        self.assertGreater(seen[2], 10.0)
        self.assertLess(seen[3], -10.0)
        self.assertEqual(seen[0], 0.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".twistExcess"), 0.0, delta=1e-3)
        # 限界を0にすると、ねじれがそのまま超過になる。
        cmds.setAttr(owner + ".maxTwist", 0.0)
        cmds.setAttr(owner + ".leftTravel", 0.5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".twistExcess"), cmds.getAttr(owner + ".twist"), delta=1e-3)
        self.check(owner, left=0.5, limit=0.0, base=self.base)

    def test_excess(self):
        """リンクが届かない・余るときは、腕がリンクの端の方・反対を向いて止まり、その側の excess に過不足が出る。"""
        owner = str(AntiRollBar.create(self.base, maxTwist=360.0, name="reach").container)
        # 左を下げすぎる: リンクの端が棒の軸から遠ざかり、腕を向けても届かない(正)。
        cmds.setAttr(owner + ".leftTravel", -4.0)
        far = math.hypot(-5.5, -2.0) - 2.0 - 1.5
        self.assertGreater(far, 0.5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".leftExcess"), far, delta=2e-3)
        self.assertAlmostEqual(cmds.getAttr(owner + ".rightExcess"), 0.0, delta=2e-3)
        expected = self.check(owner, left=-4.0, limit=360.0, base=self.base)
        # 届かないとき、腕はリンクの端の方をまっすぐ向く。
        self.assertAlmostEqual(expected["leftAngle"], math.degrees(math.atan2(-(-2.0) * -5.5, (-2.0) * -2.0)), places=6)
        # 右を上げすぎる: 端が軸の高さを越えて上へ離れても届かない(正)。
        cmds.setAttr(owner + ".leftTravel", 0.0)
        cmds.setAttr(owner + ".rightTravel", 5.5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".rightExcess"), math.hypot(4.0, -2.0) - 3.5, delta=2e-3)
        self.assertAlmostEqual(cmds.getAttr(owner + ".leftExcess"), 0.0, delta=2e-3)
        self.check(owner, right=5.5, limit=360.0, base=self.base)
        # 戻すと0へ戻る。
        cmds.setAttr(owner + ".rightTravel", 0.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".rightExcess"), 0.0, delta=2e-3)
        self.assertAlmostEqual(cmds.getAttr(owner + ".rightAngle"), 0.0, delta=0.03)
        # リンクを長くしすぎると余る(負): 腕をリンクの端の反対へ向けても、両端の距離が長さに足りない。
        cmds.setAttr(owner + ".linkLength", 5.0)
        near = math.hypot(-1.5, -2.0) + 2.0 - 5.0
        self.assertLess(near, -0.4)
        self.assertAlmostEqual(cmds.getAttr(owner + ".leftExcess"), near, delta=2e-3)
        self.assertAlmostEqual(cmds.getAttr(owner + ".rightExcess"), near, delta=2e-3)
        self.check(owner, length=5.0, limit=360.0, base=self.base)

    def test_front_arm_offset_and_branch(self):
        """前向きの腕では上がると角度が負。横にずれたリンク(mountX)でも長さの条件を満たす。交点は生成時に決まる。"""
        geometry = (0.3, 2.2, 0.5, 1.8, 2.0)
        owner = str(AntiRollBar.create(self.base, armY=0.3, armZ=2.2, mountX=0.5, mountY=1.8, mountZ=2.0,
                                       maxTwist=90.0, name="frontArm").container)
        self.assertAlmostEqual(cmds.getAttr(owner + ".branch"), 1.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".leftAngle"), 0.0, delta=0.03)
        for left, right in ((0.0, 0.0), (0.6, 0.0), (-0.5, 0.4), (0.8, -0.8), (-0.9, -0.9)):
            with self.subTest(left=left, right=right):
                cmds.setAttr(owner + ".leftTravel", left)
                cmds.setAttr(owner + ".rightTravel", right)
                self.check(owner, left=left, right=right, geometry=geometry, limit=90.0, base=self.base)
        cmds.setAttr(owner + ".leftTravel", 0.6)
        cmds.setAttr(owner + ".rightTravel", 0.0)
        self.assertLess(cmds.getAttr(owner + ".leftAngle"), -5.0)
        # リンクの端が腕の先より前にある配置でも、基準の姿勢の角度は0で、長さの条件を満たす。
        other = str(AntiRollBar.create(self.base, mountY=-1.2, mountZ=-1.1, name="other").container)
        self.assertAlmostEqual(cmds.getAttr(other + ".leftAngle"), 0.0, delta=0.03)
        cmds.setAttr(other + ".leftTravel", 0.3)
        self.check(other, left=0.3, geometry=(0.0, -2.0, 0.0, -1.2, -1.1), base=self.base)

    def test_explicit_length_and_count(self):
        """リンクの長さを指定すると基準の姿勢の角度が0でなくなる(左右同じなのでねじれは0)。棒の行列の数を変えられる。"""
        owner = str(AntiRollBar.create(self.base, linkLength=1.9, count=9, name="long").container)
        expected = self.check(owner, length=1.9, count=9, base=self.base)
        self.assertGreater(abs(expected["leftAngle"]), 2.0)
        self.assertLess(abs(expected["leftAngle"]), 30.0)
        self.assertAlmostEqual(expected["twist"], 0.0, places=9)
        self.assertAlmostEqual(expected["leftExcess"], 0.0, places=9)
        two = str(AntiRollBar.create(self.base, count=2, name="two").container)
        cmds.setAttr(two + ".leftTravel", 0.7)
        self.check(two, left=0.7, count=2, base=self.base)

    def test_edit_parameters(self):
        """生成後に腕・リンクの端・リンクの長さ・幅・限界を変えても、条件を満たす。"""
        owner = str(AntiRollBar.create(None, name="edit").container)
        for geometry, length, limit, width, left, right in (
                ((0.0, -2.0, 0.0, -1.5, -2.0), 1.5, 30.0, 4.0, 0.6, -0.5),
                ((0.2, -2.5, 0.4, -2.0, -2.2), 2.3, 15.0, 5.5, -0.7, 0.9),
                ((-0.3, -1.6, -0.2, -1.0, -1.9), 0.8, 60.0, 2.5, 0.3, 0.3),
                ((0.0, -2.0, 0.0, -1.5, -2.0), 1.5, 0.0, 4.0, 0.0, 0.5)):
            with self.subTest(geometry=geometry, left=left):
                for attribute, value in zip(("armY", "armZ", "mountX", "mountY", "mountZ"), geometry):
                    cmds.setAttr(owner + "." + attribute, value)
                for attribute, value in (("linkLength", length), ("maxTwist", limit), ("halfWidth", width),
                                         ("leftTravel", left), ("rightTravel", right)):
                    cmds.setAttr(owner + "." + attribute, value)
                self.check(owner, left=left, right=right, geometry=geometry, length=length, limit=limit,
                           halfWidth=width)

    def test_ui_units(self):
        """UIの単位がradian・meterでも、内部の値(cm・radian)の計算は変わらず、unitConversionを作らない。"""
        before = set(cmds.ls(type="unitConversion"))
        cmds.currentUnit(angle="rad", linear="m")
        try:
            owner = str(AntiRollBar.create(self.base, maxTwist=20.0, name="units").container)
            self.assertEqual(set(cmds.ls(type="unitConversion")), before)
            cmds.setAttr(owner + ".leftTravel", 0.008)
            cmds.setAttr(owner + ".rightTravel", -0.006)
            expected = AntiRollBar.evaluate(0.8, -0.6, *DEFAULT, 1.5, 20.0)
            self.assertAlmostEqual(cmds.getAttr(owner + ".armZ"), -0.02, places=6)
            self.assertAlmostEqual(cmds.getAttr(owner + ".maxTwist"), math.radians(20.0), places=6)
            for attribute in ("leftAngle", "rightAngle", "barAngle", "twist", "twistExcess"):
                self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), math.radians(expected[attribute]),
                                       places=3, msg=attribute)
        finally:
            cmds.currentUnit(angle="deg", linear="cm")
        self.assertEqual(set(cmds.ls(type="unitConversion")), before)
        self.assertGreater(abs(expected["twistExcess"]), 5.0)
        self.check(owner, left=0.8, right=-0.6, limit=20.0, base=self.base)

    def test_base_follow(self):
        """土台の移動・回転に、すべての行列が追従する。"""
        owner = str(AntiRollBar.create(self.base, mountX=0.3).container)
        cmds.setAttr(self.base + ".translate", -4, 3, 6)
        cmds.setAttr(self.base + ".rotate", -70, 10, 130)
        cmds.setAttr(owner + ".leftTravel", -0.7)
        cmds.setAttr(owner + ".rightTravel", 0.9)
        self.check(owner, left=-0.7, right=0.9, geometry=(0.0, -2.0, 0.3, -1.5, -2.0), base=self.base)

    def test_invalid_arguments(self):
        """不正な数値、長さ0の腕、届かない・死点の基準の姿勢、transformでない土台、既存の名前を拒否する。"""
        for kwargs in ({"armY": 0.0, "armZ": 0.0}, {"armZ": float("nan")}, {"mountX": float("inf")},
                       {"mountY": True}, {"armY": "1"}, {"maxTwist": -0.1}, {"halfWidth": 0.0}, {"halfWidth": -1.0},
                       {"linkLength": 0.0}, {"linkLength": -2.0}, {"linkLength": 0.2}, {"linkLength": 9.0},
                       {"mountY": 0.0, "mountZ": -4.0}, {"mountY": 0.0, "mountZ": -1.0},
                       {"count": 1}, {"count": 2.0}, {"count": True}, {"count": 65}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                AntiRollBar.create(self.base, **kwargs)
        with self.assertRaises(ValueError):
            AntiRollBar.create("time1")
        self.assertFalse(cmds.objExists("antiRollBar"))
        AntiRollBar.create(self.base, name="taken")
        with self.assertRaises(ValueError):
            AntiRollBar.create(self.base, name="taken")

    def test_undo_removes_graph(self):
        """生成を1回のUndoで取り消せる。"""
        cmds.undoInfo(state=True)
        cmds.flushUndo()
        before = set(cmds.ls())
        AntiRollBar.create(self.base, name="undoBar")
        self.assertTrue(cmds.objExists("undoBar"))
        cmds.undo()
        self.assertEqual(set(cmds.ls()), before)


if __name__ == "__main__":
    unittest.main()

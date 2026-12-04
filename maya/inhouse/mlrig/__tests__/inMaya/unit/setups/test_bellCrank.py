"""BellCrankのクランクの角度・ダンパーの長さ・モーションレシオ・行列を、式と幾何の条件(ロッドの長さ・腕の先の位置)で確認する。"""

import math
import unittest

from maya import cmds
from maya.api import OpenMaya as om

from mlrig.setups import BellCrank

#: 既定の寸法(inX, inY, outX, outY, rodX, rodY, damperX, damperY)。
DEFAULT = (2.0, 0.0, 0.0, 2.0, 3.0, -4.0, -4.0, 2.0)
#: 既定の寸法でのプッシュロッドの長さ。
ROD = math.sqrt(17.0)
NAMES = ("inX", "inY", "outX", "outY", "rodX", "rodY", "damperX", "damperY")


def _matrix(owner, attribute):
    """containerの行列アトリビュートの値。"""
    return om.MMatrix(cmds.getAttr("{}.{}".format(owner, attribute)))


class BellCrankTest(unittest.TestCase):
    """標準ノードの数値評価・幾何の条件・範囲の端・単位・引数検査を確認する。"""

    def setUp(self):
        """移動・回転した土台を作る。"""
        cmds.file(new=True, force=True)
        cmds.currentUnit(angle="deg", linear="cm")
        self.base = cmds.createNode("transform", name="crankBase")
        cmds.setAttr(self.base + ".translate", 3, 7, -2)
        cmds.setAttr(self.base + ".rotate", 20, -35, 12)

    def check(self, owner, travel=0.0, geometry=DEFAULT, length=None, rest=None, limits=(1.0, 1.0), base=None,
              tolerance=3e-3):
        """値の出力を式と比べ、行列が機構の条件を満たすことを、角度の式から独立に確かめる。"""
        owner = str(owner)
        lengths = BellCrank.restLengths(*geometry, rodLength=length)
        length = lengths[0]
        if rest is None:
            rest = lengths[1]
        branch = cmds.getAttr(owner + ".branch")
        expected = BellCrank.evaluate(travel, *geometry, length, rest, limits[0], limits[1], branch)
        for attribute, value in expected.items():
            delta = {"crankAngle": 0.04, "motionRatio": 1e-2}.get(attribute, tolerance)
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), value, delta=delta, msg=attribute)
        world = om.MMatrix(cmds.getAttr(base + ".worldMatrix[0]")) if base else om.MMatrix()
        inverse = world.inverse()
        inX, inY, outX, outY, rodX, rodY, damperX, damperY = geometry
        crank = _matrix(owner, "crankMatrix") * inverse
        # クランク: 支点が原点で、軸(Z)は土台と同じ向き。Z軸まわりにだけ回る。
        self.assertTrue((om.MPoint() * crank).isEquivalent(om.MPoint(), tolerance))
        self.assertTrue((om.MVector(0, 0, 1) * crank).isEquivalent(om.MVector(0, 0, 1), 1e-4))
        side = om.MVector(1, 0, 0) * crank
        angle = math.radians(expected["crankAngle"])
        self.assertAlmostEqual(math.degrees(math.atan2(side.y, side.x)),
                               math.degrees(math.atan2(math.sin(angle), math.cos(angle))), delta=0.04)
        # 2本の腕の先はクランクに固定で、支点からの距離が変わらない。
        rodEnd = om.MPoint() * (_matrix(owner, "rodEndMatrix") * inverse)
        damperEnd = om.MPoint() * (_matrix(owner, "damperEndMatrix") * inverse)
        self.assertTrue((om.MPoint(inX, inY, 0.0) * crank).isEquivalent(rodEnd, tolerance))
        self.assertTrue((om.MPoint(outX, outY, 0.0) * crank).isEquivalent(damperEnd, tolerance))
        self.assertAlmostEqual(math.hypot(rodEnd.x, rodEnd.y), math.hypot(inX, inY), delta=tolerance)
        self.assertAlmostEqual(rodEnd.z, 0.0, delta=tolerance)
        # プッシュロッドのサスペンション側の端は上下動だけ上へ動く。ロッドは剛体: 両端の距離が rodLength + rodExcess。
        rod = _matrix(owner, "rodMatrix") * inverse
        mount = om.MPoint() * rod
        self.assertTrue(mount.isEquivalent(om.MPoint(rodX, rodY + travel, 0.0), tolerance))
        reach = (rodEnd - mount).length()
        self.assertAlmostEqual(reach, length + expected["rodExcess"], delta=tolerance)
        self.assertTrue((om.MPoint(reach, 0.0, 0.0) * rod).isEquivalent(rodEnd, tolerance))
        self.assertTrue((om.MVector(0, 0, 1) * rod).isEquivalent(om.MVector(0, 0, 1), 1e-4))
        # ダンパー: 車体側の端は動かず、+Xが腕の先を向く。両端の距離が damperLength で、縮みは基準の長さとの差。
        damper = _matrix(owner, "damperMatrix") * inverse
        self.assertTrue((om.MPoint() * damper).isEquivalent(om.MPoint(damperX, damperY, 0.0), tolerance))
        stroke = (damperEnd - om.MPoint(damperX, damperY, 0.0)).length()
        self.assertAlmostEqual(stroke, cmds.getAttr(owner + ".damperLength"), delta=tolerance)
        self.assertTrue((om.MPoint(stroke, 0.0, 0.0) * damper).isEquivalent(damperEnd, tolerance))
        self.assertAlmostEqual(cmds.getAttr(owner + ".compression"), rest - stroke, delta=tolerance)
        return expected

    def test_rest_pose(self):
        """上下動が0では、角度・縮み・過不足が0で、クランクは土台と同じ向き。既定の寸法のモーションレシオは1。"""
        owner = str(BellCrank.create(self.base).container)
        for attribute in ("crankAngle", "compression", "compressionExcess", "rodExcess"):
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), 0.0, delta=3e-3, msg=attribute)
        self.assertAlmostEqual(cmds.getAttr(owner + ".rodLength"), ROD, places=6)
        self.assertAlmostEqual(cmds.getAttr(owner + ".restLength"), 4.0, places=6)
        self.assertAlmostEqual(cmds.getAttr(owner + ".damperLength"), 4.0, delta=3e-3)
        self.assertAlmostEqual(cmds.getAttr(owner + ".branch"), 1.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".motionRatio"), 1.0, delta=5e-3)
        self.assertTrue(_matrix(owner, "crankMatrix").isEquivalent(
            om.MMatrix(cmds.getAttr(self.base + ".worldMatrix[0]")), 1e-4))
        self.check(owner, base=self.base)

    def test_bump_and_droop(self):
        """端が上がるとクランクが正へ回ってダンパーが縮み、下がると伸びる。上下動に対して単調。"""
        owner = str(BellCrank.create(self.base, maxCompression=9.0, maxExtension=9.0).container)
        previous = None
        for travel in (-1.2, -0.8, -0.3, 0.0, 0.4, 0.9, 1.5):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                expected = self.check(owner, travel=travel, limits=(9.0, 9.0), base=self.base)
                self.assertAlmostEqual(expected["rodExcess"], 0.0, places=9)
                self.assertEqual(expected["compressionExcess"], 0.0)
                self.assertGreater(expected["motionRatio"], 0.3)
                if previous is not None:
                    self.assertGreater(expected["crankAngle"], previous["crankAngle"] + 3.0)
                    self.assertGreater(expected["compression"], previous["compression"] + 0.1)
                previous = expected
        self.assertGreater(previous["crankAngle"], 30.0)
        self.assertGreater(previous["compression"], 1.0)

    def test_motion_ratio(self):
        """motionRatio は縮みの上下動に対する微分。式の差分と、DGの縮みの差分の両方に一致する。"""
        geometry = (2.0, 0.3, -0.4, 2.5, 3.0, -4.0, -4.0, 1.5)
        owner = str(BellCrank.create(self.base, **dict(zip(NAMES, geometry)), maxCompression=9.0,
                                     maxExtension=9.0, name="ratio").container)
        length, rest = BellCrank.restLengths(*geometry)
        step = 1e-5
        for travel in (-1.2, -0.4, 0.0, 0.5, 1.1):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                expected = self.check(owner, travel=travel, geometry=geometry, limits=(9.0, 9.0), base=self.base)
                ahead = BellCrank.evaluate(travel + step, *geometry, length, rest, 9.0, 9.0)["compression"]
                behind = BellCrank.evaluate(travel - step, *geometry, length, rest, 9.0, 9.0)["compression"]
                self.assertAlmostEqual(expected["motionRatio"], (ahead - behind) / (2.0 * step), places=6)
                ratio = cmds.getAttr(owner + ".motionRatio")
                cmds.setAttr(owner + ".travel", travel + 0.1)
                ahead = cmds.getAttr(owner + ".compression")
                cmds.setAttr(owner + ".travel", travel - 0.1)
                behind = cmds.getAttr(owner + ".compression")
                self.assertAlmostEqual(ratio, (ahead - behind) / 0.2, delta=0.03)
        # ダンパー側の腕を2倍にすると、同じクランクの角度でダンパーの動きがほぼ2倍になる。
        cmds.setAttr(owner + ".travel", 0.0)
        small = cmds.getAttr(owner + ".motionRatio")
        cmds.setAttr(owner + ".outX", -0.8)
        cmds.setAttr(owner + ".outY", 5.0)
        self.assertGreater(cmds.getAttr(owner + ".motionRatio"), small * 1.5)

    def test_compression_limit(self):
        """maxCompression・maxExtension の外は compressionExcess に超えた量が出て、戻すと0へ戻る。クランクは止めない。"""
        owner = str(BellCrank.create(self.base, maxCompression=0.5, maxExtension=0.3).container)
        seen = []
        for travel in (0.2, 0.45, 1.2, -0.2, -1.0, 0.0):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                expected = self.check(owner, travel=travel, limits=(0.5, 0.3), base=self.base)
                if expected["compression"] > 0.5:
                    self.assertAlmostEqual(expected["compressionExcess"], expected["compression"] - 0.5, places=9)
                elif expected["compression"] < -0.3:
                    self.assertAlmostEqual(expected["compressionExcess"], expected["compression"] + 0.3, places=9)
                else:
                    self.assertEqual(expected["compressionExcess"], 0.0)
                seen.append(expected["compressionExcess"])
        self.assertEqual(seen[0], 0.0)
        self.assertEqual(seen[1], 0.0)
        self.assertGreater(seen[2], 0.4)
        self.assertEqual(seen[3], 0.0)
        self.assertLess(seen[4], -0.4)
        self.assertAlmostEqual(cmds.getAttr(owner + ".compressionExcess"), 0.0, delta=1e-3)
        # 限界を0にすると、縮みがそのまま超過になる。
        cmds.setAttr(owner + ".maxCompression", 0.0)
        cmds.setAttr(owner + ".travel", 0.4)
        self.assertAlmostEqual(cmds.getAttr(owner + ".compressionExcess"), cmds.getAttr(owner + ".compression"),
                               delta=1e-3)
        self.check(owner, travel=0.4, limits=(0.0, 0.3), base=self.base)

    def test_rod_excess(self):
        """ロッドが届かない・余るときは、腕がロッドの端の方・反対を向いて止まり、rodExcess に過不足が出る。比は0。"""
        owner = str(BellCrank.create(self.base, maxCompression=9.0, maxExtension=9.0, name="reach").container)
        length = ROD
        # 下げすぎる: 端が支点から遠ざかり、腕を向けても届かない(正)。
        cmds.setAttr(owner + ".travel", -6.0)
        far = math.hypot(3.0, -10.0) - 2.0 - length
        self.assertGreater(far, 0.5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".rodExcess"), far, delta=2e-3)
        self.assertEqual(cmds.getAttr(owner + ".motionRatio"), 0.0)
        expected = self.check(owner, travel=-6.0, limits=(9.0, 9.0), base=self.base)
        # 届かないとき、腕はロッドの端の方をまっすぐ向く。
        self.assertAlmostEqual(expected["crankAngle"], math.degrees(math.atan2(-10.0, 3.0)), places=6)
        # 戻すと0へ戻る。
        cmds.setAttr(owner + ".travel", 0.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".rodExcess"), 0.0, delta=2e-3)
        self.assertAlmostEqual(cmds.getAttr(owner + ".crankAngle"), 0.0, delta=0.03)
        self.assertAlmostEqual(cmds.getAttr(owner + ".motionRatio"), 1.0, delta=5e-3)
        # ロッドを長くしすぎると余る(負): 腕を端の反対へ向けても、両端の距離が長さに足りない。
        cmds.setAttr(owner + ".rodLength", 9.0)
        near = math.hypot(3.0, -4.0) + 2.0 - 9.0
        self.assertLess(near, -0.4)
        self.assertAlmostEqual(cmds.getAttr(owner + ".rodExcess"), near, delta=2e-3)
        self.assertEqual(cmds.getAttr(owner + ".motionRatio"), 0.0)
        cmds.setAttr(owner + ".restLength", 4.0)
        self.check(owner, length=9.0, rest=4.0, limits=(9.0, 9.0), base=self.base)

    def test_mirrored_geometry_and_branch(self):
        """左右を反転した配置では交点の選び方が逆(-1)で、クランクは逆へ回り、縮みは同じ。"""
        geometry = (-2.0, 0.0, 0.0, 2.0, -3.0, -4.0, 4.0, 2.0)
        owner = str(BellCrank.create(self.base, **dict(zip(NAMES, geometry)), maxCompression=9.0,
                                     maxExtension=9.0, name="mirrored").container)
        normal = str(BellCrank.create(self.base, maxCompression=9.0, maxExtension=9.0, name="normal").container)
        self.assertAlmostEqual(cmds.getAttr(owner + ".branch"), -1.0)
        for travel in (0.0, 0.7, -0.9, 1.4):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                cmds.setAttr(normal + ".travel", travel)
                self.check(owner, travel=travel, geometry=geometry, limits=(9.0, 9.0), base=self.base)
                self.assertAlmostEqual(cmds.getAttr(owner + ".crankAngle"), -cmds.getAttr(normal + ".crankAngle"),
                                       delta=0.04)
                self.assertAlmostEqual(cmds.getAttr(owner + ".compression"), cmds.getAttr(normal + ".compression"),
                                       delta=3e-3)
                self.assertAlmostEqual(cmds.getAttr(owner + ".motionRatio"), cmds.getAttr(normal + ".motionRatio"),
                                       delta=1e-2)

    def test_pull_rod(self):
        """ダンパーが反対側にある配置(プルロッドの向き)では、端が上がるとダンパーが伸び、比は負。"""
        geometry = (2.0, 0.0, 0.0, 2.0, 3.0, -4.0, 4.0, 2.0)
        owner = str(BellCrank.create(self.base, **dict(zip(NAMES, geometry)), maxCompression=9.0,
                                     maxExtension=9.0, name="pull").container)
        cmds.setAttr(owner + ".travel", 0.8)
        expected = self.check(owner, travel=0.8, geometry=geometry, limits=(9.0, 9.0), base=self.base)
        self.assertLess(expected["compression"], -0.3)
        self.assertLess(expected["motionRatio"], -0.3)

    def test_explicit_rod_length(self):
        """ロッドの長さを指定すると基準の姿勢の角度が0でなくなるが、縮みは上下動が0のとき0。"""
        owner = str(BellCrank.create(self.base, rodLength=4.6, name="long").container)
        expected = self.check(owner, length=4.6, base=self.base)
        self.assertGreater(abs(expected["crankAngle"]), 2.0)
        self.assertLess(abs(expected["crankAngle"]), 40.0)
        self.assertAlmostEqual(expected["compression"], 0.0, places=9)
        self.assertAlmostEqual(expected["rodExcess"], 0.0, places=9)
        cmds.setAttr(owner + ".travel", 0.5)
        self.assertGreater(self.check(owner, travel=0.5, length=4.6, base=self.base)["compression"], 0.2)

    def test_edit_parameters(self):
        """生成後に腕・ロッドの端・ダンパーの端・長さ・限界を変えても、条件を満たす。"""
        owner = str(BellCrank.create(None, name="edit").container)
        for geometry, length, rest, limits, travel in (
                (DEFAULT, ROD, 4.0, (1.0, 1.0), 0.6),
                ((2.5, 0.4, -0.3, 1.6, 4.0, -3.5, -5.0, 1.0), 4.4, 4.5, (0.2, 0.1), -0.7),
                ((1.5, -0.5, 0.5, 2.2, 6.0, -2.0, -3.0, 3.0), 5.1, 3.3, (2.0, 0.0), 0.9),
                (DEFAULT, ROD, 4.0, (0.0, 0.0), -0.4)):
            with self.subTest(geometry=geometry, travel=travel):
                for attribute, value in zip(NAMES, geometry):
                    cmds.setAttr(owner + "." + attribute, value)
                for attribute, value in (("rodLength", length), ("restLength", rest), ("maxCompression", limits[0]),
                                         ("maxExtension", limits[1]), ("travel", travel)):
                    cmds.setAttr(owner + "." + attribute, value)
                self.check(owner, travel=travel, geometry=geometry, length=length, rest=rest, limits=limits)

    def test_ui_units(self):
        """UIの単位がradian・meterでも、内部の値(cm・radian)の計算は変わらず、unitConversionを作らない。"""
        before = set(cmds.ls(type="unitConversion"))
        cmds.currentUnit(angle="rad", linear="m")
        try:
            owner = str(BellCrank.create(self.base, maxCompression=0.5, name="units").container)
            self.assertEqual(set(cmds.ls(type="unitConversion")), before)
            cmds.setAttr(owner + ".travel", 0.012)
            expected = BellCrank.evaluate(1.2, *DEFAULT, ROD, 4.0, 0.5, 1.0)
            self.assertAlmostEqual(cmds.getAttr(owner + ".rodX"), 0.03, places=6)
            self.assertAlmostEqual(cmds.getAttr(owner + ".maxCompression"), 0.005, places=6)
            self.assertAlmostEqual(cmds.getAttr(owner + ".crankAngle"), math.radians(expected["crankAngle"]), places=3)
            for attribute in ("damperLength", "compression", "compressionExcess"):
                self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), expected[attribute] / 100.0,
                                       delta=5e-5, msg=attribute)
            self.assertAlmostEqual(cmds.getAttr(owner + ".motionRatio"), expected["motionRatio"], delta=1e-2)
        finally:
            cmds.currentUnit(angle="deg", linear="cm")
        self.assertEqual(set(cmds.ls(type="unitConversion")), before)
        self.assertGreater(expected["compressionExcess"], 0.3)
        self.check(owner, travel=1.2, limits=(0.5, 1.0), base=self.base)

    def test_base_follow(self):
        """土台の移動・回転に、すべての行列が追従する。"""
        owner = str(BellCrank.create(self.base).container)
        cmds.setAttr(self.base + ".translate", -4, 3, 6)
        cmds.setAttr(self.base + ".rotate", -70, 10, 130)
        cmds.setAttr(owner + ".travel", -0.7)
        self.check(owner, travel=-0.7, base=self.base)

    def test_invalid_arguments(self):
        """不正な数値、長さ0の腕、届かない・死点の基準の姿勢、長さ0のダンパー、transformでない土台、既存の名前を拒否する。"""
        for kwargs in ({"inX": 0.0, "inY": 0.0}, {"outX": 0.0, "outY": 0.0}, {"rodX": 0.0, "rodY": 0.0},
                       {"inX": float("nan")}, {"damperX": float("inf")}, {"rodY": True}, {"outY": "1"},
                       {"maxCompression": -0.1}, {"maxExtension": -0.1}, {"rodLength": 0.0}, {"rodLength": -2.0},
                       {"rodLength": 0.5}, {"rodLength": 9.0}, {"rodX": 5.0, "rodY": 0.0},
                       {"damperX": 0.0, "damperY": 2.0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                BellCrank.create(self.base, **kwargs)
        with self.assertRaises(ValueError):
            BellCrank.create("time1")
        self.assertFalse(cmds.objExists("bellCrank"))
        BellCrank.create(self.base, name="taken")
        with self.assertRaises(ValueError):
            BellCrank.create(self.base, name="taken")

    def test_undo_removes_graph(self):
        """生成を1回のUndoで取り消せる。"""
        cmds.undoInfo(state=True)
        cmds.flushUndo()
        before = set(cmds.ls())
        BellCrank.create(self.base, name="undoCrank")
        self.assertTrue(cmds.objExists("undoCrank"))
        cmds.undo()
        self.assertEqual(set(cmds.ls()), before)


if __name__ == "__main__":
    unittest.main()

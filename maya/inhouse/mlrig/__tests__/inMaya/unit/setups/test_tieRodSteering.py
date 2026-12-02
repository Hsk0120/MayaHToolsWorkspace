"""TieRodSteeringの舵の角度・バンプステア・行列を、式と幾何の条件(タイロッドの長さ・アームの先の位置)で確認する。"""

import math
import unittest

from maya import cmds
from maya.api import OpenMaya as om

from mlrig.setups import TieRodSteering

#: 既定の寸法(armX, armZ, armHeight, rackX, rackY, rackZ)。
DEFAULT = (0.0, 1.5, 0.0, -4.0, 0.0, 1.5)


def _matrix(owner, attribute):
    """containerの行列アトリビュートの値。"""
    return om.MMatrix(cmds.getAttr("{}.{}".format(owner, attribute)))


class TieRodSteeringTest(unittest.TestCase):
    """標準ノードの数値評価・幾何の条件・範囲の端・単位・引数検査を確認する。"""

    def setUp(self):
        """移動・回転した土台を作る。"""
        cmds.file(new=True, force=True)
        cmds.currentUnit(angle="deg", linear="cm")
        self.base = cmds.createNode("transform", name="steeringBase")
        cmds.setAttr(self.base + ".translate", 3, 7, -2)
        cmds.setAttr(self.base + ".rotate", 20, -35, 12)

    def check(self, owner, rack=0.0, travel=0.0, scrub=0.0, geometry=DEFAULT, length=None, limit=1.0, base=None,
              tolerance=3e-3):
        """値の出力を式と比べ、4つの行列が機構の条件を満たすことを、角度の式から独立に確かめる。"""
        owner = str(owner)
        if length is None:
            length = TieRodSteering.restLength(*geometry)
        branch = cmds.getAttr(owner + ".branch")
        expected = TieRodSteering.evaluate(rack, travel, scrub, *geometry, length, limit, branch)
        for attribute, value in expected.items():
            delta = 0.03 if attribute in ("steerAngle", "bumpSteer") else tolerance
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), value, delta=delta, msg=attribute)
        world = om.MMatrix(cmds.getAttr(base + ".worldMatrix[0]")) if base else om.MMatrix()
        inverse = world.inverse()
        knuckle = _matrix(owner, "knuckleMatrix") * inverse
        outer = om.MPoint() * (_matrix(owner, "outerMatrix") * inverse)
        inner = om.MPoint() * (_matrix(owner, "innerMatrix") * inverse)
        tieRod = _matrix(owner, "tieRodMatrix") * inverse
        armX, armZ, armHeight, rackX, rackY, rackZ = geometry
        # ナックル: 原点が(scrub, travel, 0)で、キングピン軸(Y)は土台と同じ向き。舵の角度だけY軸まわりに回る。
        self.assertTrue((om.MPoint() * knuckle).isEquivalent(om.MPoint(scrub, travel, 0.0), tolerance))
        self.assertTrue((om.MVector(0, 1, 0) * knuckle).isEquivalent(om.MVector(0, 1, 0), 1e-4))
        forward = om.MVector(0, 0, 1) * knuckle
        self.assertAlmostEqual(math.degrees(math.atan2(forward.x, forward.z)),
                               math.degrees(math.atan2(math.sin(math.radians(expected["steerAngle"])),
                                                       math.cos(math.radians(expected["steerAngle"])))), delta=0.03)
        # 外側の端はナックルに固定のアームの先。キングピン軸からの水平の距離と高さが変わらない。
        self.assertTrue((om.MPoint(armX, armHeight, armZ) * knuckle).isEquivalent(outer, tolerance))
        self.assertAlmostEqual(math.hypot(outer.x - scrub, outer.z), math.hypot(armX, armZ), delta=tolerance)
        self.assertAlmostEqual(outer.y, travel + armHeight, delta=tolerance)
        # 内側の端は止めたラックの動きだけXへ滑ったラックの端。
        self.assertTrue(inner.isEquivalent(om.MPoint(rackX + expected["clampedRack"], rackY, rackZ), tolerance))
        # タイロッドは剛体: 両端の距離が tieRodLength + excess(届く範囲では excess が0)。
        self.assertAlmostEqual((outer - inner).length(), length + expected["excess"], delta=tolerance)
        # タイロッドの行列: 原点が内側の端で、+Xが外側の端を向く。
        self.assertTrue((om.MPoint() * tieRod).isEquivalent(inner, tolerance))
        reach = (outer - inner).length()
        self.assertTrue((om.MPoint(reach, 0.0, 0.0) * tieRod).isEquivalent(outer, tolerance))
        return expected

    def test_rest_pose(self):
        """rack・travel・scrub が0では、舵・バンプステア・超過が0で、ナックルは土台と同じ向き。"""
        owner = str(TieRodSteering.create(self.base).container)
        for attribute in ("steerAngle", "bumpSteer", "excess", "rackExcess", "clampedRack"):
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), 0.0, delta=2e-3, msg=attribute)
        self.assertAlmostEqual(cmds.getAttr(owner + ".tieRodLength"), 4.0, places=6)
        self.assertAlmostEqual(cmds.getAttr(owner + ".branch"), 1.0)
        knuckle = _matrix(owner, "knuckleMatrix") * om.MMatrix(cmds.getAttr(self.base + ".worldInverseMatrix[0]"))
        self.assertTrue(knuckle.isEquivalent(om.MMatrix(), 1e-4))
        self.check(owner, base=self.base)

    def test_rack(self):
        """ラックを外(+X)へ動かすと、前向きのアームの先が外へ押されて舵が正へ回る。式と幾何の条件に一致する。"""
        owner = str(TieRodSteering.create(self.base).container)
        previous = None
        for rack in (-1.0, -0.6, -0.2, 0.0, 0.3, 0.7, 1.0):
            with self.subTest(rack=rack):
                cmds.setAttr(owner + ".rack", rack)
                steer = self.check(owner, rack=rack, base=self.base)["steerAngle"]
                self.assertAlmostEqual(cmds.getAttr(owner + ".excess"), 0.0, delta=2e-3)
                self.assertAlmostEqual(cmds.getAttr(owner + ".bumpSteer"), 0.0, delta=0.02)
                if previous is not None:
                    self.assertGreater(steer, previous + 1.0)
                previous = steer
        self.assertGreater(previous, 20.0)

    def test_bump_steer(self):
        """ラックの端とアームの先の高さが違うと、上下動だけで舵が変わる。高さが同じなら上下で対称(2次)になる。"""
        geometry = (0.0, 1.5, 0.0, -4.0, 1.0, 1.5)
        owner = str(TieRodSteering.create(self.base, rackY=1.0, name="bump").container)
        values = {}
        for travel in (-1.0, -0.5, 0.0, 0.5, 1.0):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                expected = self.check(owner, travel=travel, geometry=geometry, base=self.base)
                self.assertAlmostEqual(expected["bumpSteer"], expected["steerAngle"], places=9)
                values[travel] = cmds.getAttr(owner + ".bumpSteer")
        self.assertAlmostEqual(values[0.0], 0.0, delta=0.01)
        # ラックの端が高い: 上がると両端の高さの差が縮み、タイロッドが水平へ伸びてアームを外へ押す(正)。下がると逆。
        self.assertGreater(values[1.0], values[0.5] + 0.5)
        self.assertGreater(values[0.5], 0.5)
        self.assertLess(values[-0.5], -0.5)
        self.assertLess(values[-1.0], values[-0.5] - 0.5)
        # ラックを切った状態でも、同じラックの位置で travel が0のときとの差が出る。
        cmds.setAttr(owner + ".rack", 0.6)
        cmds.setAttr(owner + ".travel", 0.8)
        expected = self.check(owner, rack=0.6, travel=0.8, geometry=geometry, base=self.base)
        level = TieRodSteering.evaluate(0.6, 0.0, 0.0, *geometry, TieRodSteering.restLength(*geometry), 1.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".bumpSteer"), expected["steerAngle"] - level["steerAngle"],
                               delta=0.03)
        # 高さが同じ(タイロッドが水平)なら、上下どちらでも同じ向きに同じだけ変わる。
        flat = str(TieRodSteering.create(self.base, name="flat").container)
        cmds.setAttr(flat + ".travel", 0.8)
        up = cmds.getAttr(flat + ".bumpSteer")
        cmds.setAttr(flat + ".travel", -0.8)
        self.assertAlmostEqual(cmds.getAttr(flat + ".bumpSteer"), up, delta=0.02)
        self.assertLess(abs(up), abs(values[1.0]))
        self.check(flat, travel=-0.8, base=self.base)

    def test_scrub(self):
        """ナックルが外へ動くと、ラックを内へ引いたのと同じだけ舵が変わる。"""
        owner = str(TieRodSteering.create(self.base).container)
        cmds.setAttr(owner + ".scrub", 0.4)
        moved = self.check(owner, scrub=0.4, base=self.base)
        pulled = TieRodSteering.evaluate(-0.4, 0.0, 0.0, *DEFAULT, 4.0, 1.0)
        self.assertAlmostEqual(moved["steerAngle"], pulled["steerAngle"], places=9)
        self.assertAlmostEqual(cmds.getAttr(owner + ".bumpSteer"), pulled["steerAngle"], delta=0.03)
        self.assertLess(moved["steerAngle"], -5.0)

    def test_rack_limit(self):
        """rackLimit の外は端で止まって rackExcess に超えた量が出て、戻すと元へ戻る。"""
        owner = str(TieRodSteering.create(self.base, rackLimit=0.8).container)
        for rack, clamped, excess in ((0.5, 0.5, 0.0), (0.8, 0.8, 0.0), (1.3, 0.8, 0.5), (9.0, 0.8, 8.2),
                                      (0.0, 0.0, 0.0), (-0.8, -0.8, 0.0), (-2.0, -0.8, -1.2), (0.2, 0.2, 0.0)):
            with self.subTest(rack=rack):
                cmds.setAttr(owner + ".rack", rack)
                self.assertAlmostEqual(cmds.getAttr(owner + ".clampedRack"), clamped, places=6)
                self.assertAlmostEqual(cmds.getAttr(owner + ".rackExcess"), excess, places=5)
                self.check(owner, rack=rack, limit=0.8, base=self.base)

    def test_excess(self):
        """タイロッドが届かない・余るときは、アームがラックの端の方・反対を向いて止まり、excess に過不足が出る。"""
        owner = str(TieRodSteering.create(self.base, rackLimit=5.0, name="reach").container)
        # ラックを内へ引きすぎる: アームを向けても届かない(正)。アームはラックの端の方を向く。
        cmds.setAttr(owner + ".rack", -3.0)
        far = math.hypot(-7.0, 1.5) - 1.5 - 4.0
        self.assertGreater(far, 0.5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".excess"), far, delta=2e-3)
        expected = self.check(owner, rack=-3.0, limit=5.0, base=self.base)
        self.assertAlmostEqual(expected["steerAngle"], math.degrees(math.atan2(-7.0, 1.5)), places=6)
        # ラックを外へ押しすぎる: アームを反対へ向けても余る(負)。
        cmds.setAttr(owner + ".rack", 3.0)
        near = math.hypot(-1.0, 1.5) + 1.5 - 4.0
        self.assertLess(near, -0.5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".excess"), near, delta=2e-3)
        self.check(owner, rack=3.0, limit=5.0, base=self.base)
        # 戻すと0へ戻る。
        cmds.setAttr(owner + ".rack", 0.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".excess"), 0.0, delta=2e-3)
        self.assertAlmostEqual(cmds.getAttr(owner + ".steerAngle"), 0.0, delta=0.02)
        # タイロッドを短くしても届かない(正)。大きく上下しても、高さの差で届かなくなる。
        cmds.setAttr(owner + ".tieRodLength", 2.2)
        self.assertAlmostEqual(cmds.getAttr(owner + ".excess"), math.hypot(-4.0, 1.5) - 1.5 - 2.2, delta=2e-3)
        self.check(owner, length=2.2, limit=5.0, base=self.base)
        cmds.setAttr(owner + ".tieRodLength", 4.0)
        cmds.setAttr(owner + ".travel", 6.0)
        self.assertGreater(cmds.getAttr(owner + ".excess"), 1.0)
        self.check(owner, travel=6.0, limit=5.0, base=self.base)

    def test_rear_arm_and_branch(self):
        """後ろ向きのアーム(後ろ引き)では、ラックを外へ動かすと舵が負へ回る。交点の選び方は生成時に決まる。"""
        geometry = (0.3, -1.5, 0.2, -4.0, 0.4, -1.2)
        owner = str(TieRodSteering.create(self.base, armX=0.3, armZ=-1.5, armHeight=0.2, rackY=0.4, rackZ=-1.2,
                                          name="rear").container)
        self.assertAlmostEqual(cmds.getAttr(owner + ".branch"), -1.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".steerAngle"), 0.0, delta=0.02)
        for rack, travel in ((0.0, 0.0), (0.7, 0.0), (-0.7, 0.0), (0.4, 0.9), (-1.0, -0.6)):
            with self.subTest(rack=rack, travel=travel):
                cmds.setAttr(owner + ".rack", rack)
                cmds.setAttr(owner + ".travel", travel)
                self.check(owner, rack=rack, travel=travel, geometry=geometry, base=self.base)
        cmds.setAttr(owner + ".travel", 0.0)
        cmds.setAttr(owner + ".rack", 0.7)
        self.assertLess(cmds.getAttr(owner + ".steerAngle"), -5.0)

    def test_explicit_length(self):
        """タイロッドの長さを指定すると、基準の姿勢の舵が0でなくなる(トーの調整)。舵が0に近い方の交点を選ぶ。"""
        owner = str(TieRodSteering.create(self.base, tieRodLength=4.2, name="toe").container)
        self.assertAlmostEqual(cmds.getAttr(owner + ".branch"), 1.0)
        expected = self.check(owner, length=4.2, base=self.base)
        self.assertGreater(expected["steerAngle"], 2.0)
        self.assertLess(expected["steerAngle"], 20.0)
        self.assertAlmostEqual(expected["excess"], 0.0, places=9)
        self.assertAlmostEqual(cmds.getAttr(owner + ".bumpSteer"), 0.0, delta=0.02)

    def test_edit_parameters(self):
        """生成後にアーム・ラックの端・タイロッドの長さ・限界を変えても、条件を満たす。"""
        owner = str(TieRodSteering.create(None, name="edit").container)
        for geometry, length, limit, rack, travel, scrub in (
                ((0.0, 1.5, 0.0, -4.0, 0.0, 1.5), 4.0, 1.0, 0.6, 0.5, 0.1),
                ((0.2, 2.0, 0.3, -5.0, 0.8, 1.6), 5.3, 1.5, -1.2, -0.7, 0.0),
                ((-0.3, 1.2, -0.2, -3.0, 0.1, 1.0), 2.8, 0.5, 0.9, 0.4, -0.2),
                ((0.0, 1.5, 0.0, -4.0, 0.0, 1.5), 4.0, 0.0, 0.5, 0.0, 0.0)):
            with self.subTest(geometry=geometry, rack=rack):
                for attribute, value in zip(("armX", "armZ", "armHeight", "rackPivotX", "rackPivotY", "rackPivotZ"),
                                            geometry):
                    cmds.setAttr(owner + "." + attribute, value)
                for attribute, value in (("tieRodLength", length), ("rackLimit", limit), ("rack", rack),
                                         ("travel", travel), ("scrub", scrub)):
                    cmds.setAttr(owner + "." + attribute, value)
                self.check(owner, rack=rack, travel=travel, scrub=scrub, geometry=geometry, length=length,
                           limit=limit)

    def test_ui_units(self):
        """UIの単位がradian・meterでも、内部の値(cm・radian)の計算は変わらず、unitConversionを作らない。"""
        before = set(cmds.ls(type="unitConversion"))
        cmds.currentUnit(angle="rad", linear="m")
        try:
            owner = str(TieRodSteering.create(self.base, rackY=1.0, name="units").container)
            self.assertEqual(set(cmds.ls(type="unitConversion")), before)
            cmds.setAttr(owner + ".rack", 0.005)
            cmds.setAttr(owner + ".travel", 0.006)
            geometry = (0.0, 1.5, 0.0, -4.0, 1.0, 1.5)
            expected = TieRodSteering.evaluate(0.5, 0.6, 0.0, *geometry, TieRodSteering.restLength(*geometry), 1.0)
            self.assertAlmostEqual(cmds.getAttr(owner + ".armZ"), 0.015, places=6)
            self.assertAlmostEqual(cmds.getAttr(owner + ".clampedRack"), 0.005, places=6)
            self.assertAlmostEqual(cmds.getAttr(owner + ".steerAngle"), math.radians(expected["steerAngle"]),
                                   places=4)
            self.assertAlmostEqual(cmds.getAttr(owner + ".bumpSteer"), math.radians(expected["bumpSteer"]),
                                   places=4)
        finally:
            cmds.currentUnit(angle="deg", linear="cm")
        self.assertEqual(set(cmds.ls(type="unitConversion")), before)
        self.check(owner, rack=0.5, travel=0.6, geometry=geometry, base=self.base)

    def test_base_follow(self):
        """土台の移動・回転に、4つの行列が追従する。"""
        owner = str(TieRodSteering.create(self.base, rackY=0.6).container)
        cmds.setAttr(self.base + ".translate", -4, 3, 6)
        cmds.setAttr(self.base + ".rotate", -70, 10, 130)
        cmds.setAttr(owner + ".rack", -0.7)
        cmds.setAttr(owner + ".travel", 0.9)
        self.check(owner, rack=-0.7, travel=0.9, geometry=(0.0, 1.5, 0.0, -4.0, 0.6, 1.5), base=self.base)

    def test_invalid_arguments(self):
        """不正な数値、長さ0のアーム、届かない・死点の基準の姿勢、transformでない土台、既存の名前を拒否する。"""
        for kwargs in ({"armX": 0.0, "armZ": 0.0}, {"armZ": float("nan")}, {"rackX": float("inf")},
                       {"rackY": True}, {"armHeight": "1"}, {"rackLimit": -0.1}, {"tieRodLength": 0.0},
                       {"tieRodLength": -2.0}, {"tieRodLength": 1.0}, {"tieRodLength": 9.0},
                       {"rackX": 0.0, "rackZ": 4.0}, {"rackX": 0.0, "rackZ": -4.0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                TieRodSteering.create(self.base, **kwargs)
        with self.assertRaises(ValueError):
            TieRodSteering.create("time1")
        self.assertFalse(cmds.objExists("tieRodSteering"))
        TieRodSteering.create(self.base, name="taken")
        with self.assertRaises(ValueError):
            TieRodSteering.create(self.base, name="taken")

    def test_undo_removes_graph(self):
        """生成を1回のUndoで取り消せる。"""
        cmds.undoInfo(state=True)
        cmds.flushUndo()
        before = set(cmds.ls())
        TieRodSteering.create(self.base, name="undoSteering")
        self.assertTrue(cmds.objExists("undoSteering"))
        cmds.undo()
        self.assertEqual(set(cmds.ls()), before)


if __name__ == "__main__":
    unittest.main()

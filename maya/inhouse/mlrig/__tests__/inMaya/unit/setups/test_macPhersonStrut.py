"""MacPhersonStrutのアーム・ストラット・ナックルの行列を、式と幾何の条件(円周上・一直線・筒に固定)で確認する。"""

import math
import unittest

from maya import cmds
from maya.api import OpenMaya as om

from mlrig.setups import MacPhersonStrut


def _matrix(owner, attribute):
    """containerの行列アトリビュートの値。"""
    return om.MMatrix(cmds.getAttr("{}.{}".format(owner, attribute)))


class MacPhersonStrutTest(unittest.TestCase):
    """標準ノードの数値評価・幾何の条件・範囲の端・単位・引数検査を確認する。"""

    def setUp(self):
        """移動・回転した土台を作る。"""
        cmds.file(new=True, force=True)
        cmds.currentUnit(angle="deg", linear="cm")
        self.base = cmds.createNode("transform", name="strutBase")
        cmds.setAttr(self.base + ".translate", 3, 7, -2)
        cmds.setAttr(self.base + ".rotate", 20, -35, 12)

    def check(self, owner, travel, arm=4.0, top=(3.0, 6.0), bump=1.5, droop=1.5, rest=0.0, base=None,
              tolerance=1e-3):
        """値の出力を式と比べ、3つの行列が機構の条件を満たすことを、角度の式から独立に確かめる。"""
        owner = str(owner)
        clamped, excess, armAngle, reach, length, lean, camber, compression, scrub = MacPhersonStrut.evaluate(
            travel, arm, top[0], top[1], bump, droop, rest)
        for attribute, expected in (("clampedTravel", clamped), ("excess", excess), ("ballJointX", reach),
                                    ("scrub", scrub), ("strutLength", length), ("compression", compression)):
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), expected, delta=tolerance, msg=attribute)
        for attribute, expected in (("armAngle", armAngle), ("strutAngle", lean), ("camber", camber)):
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), expected, delta=0.02, msg=attribute)
        world = om.MMatrix(cmds.getAttr(base + ".worldMatrix[0]")) if base else om.MMatrix()
        inverse = world.inverse()
        armLocal = _matrix(owner, "armMatrix") * inverse
        knuckle = _matrix(owner, "knuckleMatrix") * inverse
        strut = _matrix(owner, "strutMatrix") * inverse
        ball = om.MPoint() * knuckle
        topPoint = om.MPoint(top[0], top[1], 0.0)
        # アーム: 支点が原点で、先(armLength, 0, 0)がボールジョイント。ボールジョイントは半径armLengthの円周上で、高さが止めた上下動。
        self.assertTrue((om.MPoint() * armLocal).isEquivalent(om.MPoint(), tolerance))
        self.assertTrue((om.MPoint(arm, 0.0, 0.0) * armLocal).isEquivalent(ball, tolerance))
        self.assertAlmostEqual(om.MVector(ball).length(), arm, delta=tolerance)
        self.assertAlmostEqual(ball.y, clamped, delta=tolerance)
        self.assertAlmostEqual(ball.z, 0.0, delta=tolerance)
        self.assertGreater(ball.x, 0.0)
        # ストラット: 上の取り付け点が原点で、(0, -strutLength, 0)がボールジョイント。
        self.assertTrue((om.MPoint() * strut).isEquivalent(topPoint, tolerance))
        measured = cmds.getAttr(owner + ".strutLength")
        self.assertTrue((om.MPoint(0.0, -measured, 0.0) * strut).isEquivalent(ball, tolerance))
        self.assertAlmostEqual((topPoint - ball).length(), measured, delta=tolerance)
        # ナックルは筒に固定: 基準の姿勢で上の取り付け点を向いていたナックル上の向きが、今も取り付け点を向く。
        restBall = om.MPoint(math.sqrt(arm * arm - rest * rest), rest, 0.0)
        self.assertTrue(((topPoint - restBall).normal() * knuckle).isEquivalent((topPoint - ball).normal(), tolerance))
        self.assertAlmostEqual(cmds.getAttr(owner + ".scrub"), ball.x - restBall.x, delta=tolerance)
        # キャンバー(上が外=+Xへ倒れると正)は、ナックルの+Yの傾きと一致する。
        up = om.MVector(0.0, 1.0, 0.0) * knuckle
        self.assertAlmostEqual(math.degrees(math.atan2(up.x, up.y)), camber, delta=0.02)

    def test_rest_pose(self):
        """上下動0ではアームが水平、ナックルは土台と同じ向き、キャンバー・縮み・横への動きが0。"""
        owner = str(MacPhersonStrut.create(self.base).container)
        for attribute in ("armAngle", "camber", "compression", "scrub", "excess", "clampedTravel"):
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), 0.0, places=5, msg=attribute)
        self.assertAlmostEqual(cmds.getAttr(owner + ".strutLength"), math.hypot(1.0, 6.0), places=5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".strutAngle"), math.degrees(math.atan2(1.0, 6.0)), places=3)
        knuckle = _matrix(owner, "knuckleMatrix") * om.MMatrix(cmds.getAttr(self.base + ".worldInverseMatrix[0]"))
        self.assertTrue(knuckle.isEquivalent(om.MTransformationMatrix().setTranslation(
            om.MVector(4.0, 0.0, 0.0), om.MSpace.kTransform).asMatrix(), 1e-5))
        self.check(owner, 0.0, base=self.base)

    def test_travel(self):
        """範囲の中の上下動で、式と幾何の条件に一致する。縮むと上、伸びると下。"""
        owner = str(MacPhersonStrut.create(self.base).container)
        previous = None
        for travel in (-1.5, -1.0, -0.4, 0.0, 0.3, 0.9, 1.5):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                self.check(owner, travel, base=self.base)
                compression = cmds.getAttr(owner + ".compression")
                if previous is not None:
                    self.assertGreater(compression, previous)
                previous = compression
                self.assertLessEqual(cmds.getAttr(owner + ".scrub"), 1e-9)
        # 上へ1: P = (sqrt(15), 1)、ストラット = (3 - sqrt(15), 5)。
        cmds.setAttr(owner + ".travel", 1.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".ballJointX"), math.sqrt(15.0), places=5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".strutLength"), math.hypot(3.0 - math.sqrt(15.0), 5.0), places=5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".armAngle"), math.degrees(math.asin(0.25)), places=3)

    def test_limits_and_excess(self):
        """bump・droop の外は端で止まって excess に超えた量が出て、戻すと元へ戻る。0.98 armLength でも止まる。"""
        owner = str(MacPhersonStrut.create(self.base, bump=1.0, droop=2.0).container)
        for travel, clamped, excess in ((0.5, 0.5, 0.0), (1.0, 1.0, 0.0), (1.8, 1.0, 0.8), (10.0, 1.0, 9.0),
                                        (0.0, 0.0, 0.0), (-2.0, -2.0, 0.0), (-2.6, -2.0, -0.6), (0.2, 0.2, 0.0)):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                self.assertAlmostEqual(cmds.getAttr(owner + ".clampedTravel"), clamped, places=6)
                self.assertAlmostEqual(cmds.getAttr(owner + ".excess"), excess, places=6)
                self.check(owner, travel, bump=1.0, droop=2.0, base=self.base)
        # 限界をアームの長さより大きくしても、アームは真下を向かない。
        cmds.setAttr(owner + ".droop", 50.0)
        cmds.setAttr(owner + ".travel", -30.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".clampedTravel"), -0.98 * 4.0, places=6)
        self.check(owner, -30.0, bump=1.0, droop=50.0, base=self.base)

    def test_edit_parameters(self):
        """生成後にアームの長さ・取り付け点・限界を変えても、条件を満たす。取り付け点が外側でも内側でもよい。"""
        owner = str(MacPhersonStrut.create(None, name="edit").container)
        for arm, top, bump, droop, travel in ((4.0, (3.0, 6.0), 1.5, 1.5, 1.2), (6.0, (5.0, 8.0), 2.0, 3.0, -2.5),
                                              (3.0, (3.5, 5.0), 1.0, 1.0, 0.7), (5.0, (2.0, 7.0), 2.5, 0.5, -3.0),
                                              (2.5, (2.5, 4.0), 0.0, 0.0, 1.0)):
            with self.subTest(arm=arm, top=top, travel=travel):
                cmds.setAttr(owner + ".armLength", arm)
                cmds.setAttr(owner + ".strutTopX", top[0])
                cmds.setAttr(owner + ".strutTopY", top[1])
                cmds.setAttr(owner + ".bump", bump)
                cmds.setAttr(owner + ".droop", droop)
                cmds.setAttr(owner + ".travel", travel)
                self.check(owner, travel, arm=arm, top=top, bump=bump, droop=droop)

    def test_rest_travel(self):
        """基準の姿勢(restTravel)でナックルが土台と同じ向きになり、camber・compression・scrub が0になる。"""
        owner = str(MacPhersonStrut.create(self.base, bump=2.0, droop=3.0, restTravel=-1.5, name="rest").container)
        cmds.setAttr(owner + ".travel", -1.5)
        for attribute in ("camber", "compression", "scrub"):
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), 0.0, places=5, msg=attribute)
        knuckle = _matrix(owner, "knuckleMatrix") * om.MMatrix(cmds.getAttr(self.base + ".worldInverseMatrix[0]"))
        self.assertTrue(om.MVector(1.0, 0.0, 0.0).isEquivalent(om.MVector(1.0, 0.0, 0.0) * knuckle, 1e-5))
        for travel in (-3.0, -1.5, 0.0, 1.0, 2.0):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                self.check(owner, travel, bump=2.0, droop=3.0, rest=-1.5, base=self.base)
        # 生成後に基準の姿勢を変えられる。
        cmds.setAttr(owner + ".restTravel", 0.5)
        self.check(owner, 2.0, bump=2.0, droop=3.0, rest=0.5, base=self.base)

    def test_camber_direction(self):
        """アームが外下がりの車高では、縮むとボールジョイントが外へ出て車輪の上が内へ倒れる(負)。水平を過ぎると戻る。"""
        owner = str(MacPhersonStrut.create(None, armLength=4.0, topX=3.0, topY=6.0, bump=2.0, droop=3.0,
                                           restTravel=-2.0, name="camber").container)
        cmds.setAttr(owner + ".travel", 0.0)
        low = cmds.getAttr(owner + ".camber")
        self.assertLess(low, -1.0)
        self.assertGreater(cmds.getAttr(owner + ".scrub"), 0.1)
        # 式の値: φ = atan2(1, 6)、φ0 = atan2(sqrt(12) - 3, 8)。
        self.assertAlmostEqual(low, math.degrees(math.atan2(math.sqrt(12.0) - 3.0, 8.0) - math.atan2(1.0, 6.0)),
                               places=3)
        cmds.setAttr(owner + ".travel", 2.0)
        self.assertGreater(cmds.getAttr(owner + ".camber"), low)
        cmds.setAttr(owner + ".travel", -3.0)
        self.assertGreater(cmds.getAttr(owner + ".camber"), 0.1)

    def test_ui_units(self):
        """UIの単位がradian・meterでも、内部の値(cm・radian)の計算は変わらず、unitConversionを作らない。"""
        before = set(cmds.ls(type="unitConversion"))
        cmds.currentUnit(angle="rad", linear="m")
        try:
            owner = str(MacPhersonStrut.create(self.base, name="units").container)
            self.assertEqual(set(cmds.ls(type="unitConversion")), before)
            cmds.setAttr(owner + ".travel", 0.01)
            expected = MacPhersonStrut.evaluate(1.0, 4.0, 3.0, 6.0, 1.5, 1.5)
            self.assertAlmostEqual(cmds.getAttr(owner + ".armLength"), 0.04, places=6)
            self.assertAlmostEqual(cmds.getAttr(owner + ".strutLength"), expected[4] / 100.0, places=6)
            self.assertAlmostEqual(cmds.getAttr(owner + ".camber"), math.radians(expected[6]), places=5)
        finally:
            cmds.currentUnit(angle="deg", linear="cm")
        self.assertEqual(set(cmds.ls(type="unitConversion")), before)
        self.check(owner, 1.0, base=self.base)

    def test_base_follow(self):
        """土台の移動・回転に、3つの行列が追従する。"""
        owner = str(MacPhersonStrut.create(self.base).container)
        cmds.setAttr(self.base + ".translate", -4, 3, 6)
        cmds.setAttr(self.base + ".rotate", -70, 10, 130)
        cmds.setAttr(owner + ".travel", -1.2)
        self.check(owner, -1.2, base=self.base)

    def test_invalid_arguments(self):
        """範囲外の長さ・限界、bump以下のtopY、transformでない土台、既存の名前を拒否する。"""
        for kwargs in ({"armLength": 0}, {"armLength": -1}, {"armLength": float("nan")}, {"topX": float("inf")},
                       {"topY": True}, {"bump": -0.1}, {"droop": -1}, {"topY": 1.0, "bump": 1.0},
                       {"restTravel": 4.0}, {"restTravel": -5.0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                MacPhersonStrut.create(self.base, **kwargs)
        with self.assertRaises(ValueError):
            MacPhersonStrut.create("time1")
        self.assertFalse(cmds.objExists("macPhersonStrut"))
        MacPhersonStrut.create(self.base, name="taken")
        with self.assertRaises(ValueError):
            MacPhersonStrut.create(self.base, name="taken")

    def test_undo_removes_graph(self):
        """生成を1回のUndoで取り消せる。"""
        cmds.undoInfo(state=True)
        cmds.flushUndo()
        before = set(cmds.ls())
        MacPhersonStrut.create(self.base, name="undoStrut")
        self.assertTrue(cmds.objExists("undoStrut"))
        cmds.undo()
        self.assertEqual(set(cmds.ls()), before)


if __name__ == "__main__":
    unittest.main()

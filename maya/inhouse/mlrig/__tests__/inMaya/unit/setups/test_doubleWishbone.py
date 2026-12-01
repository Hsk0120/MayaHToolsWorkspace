"""DoubleWishboneの上下のアーム・ナックルの行列を、式と幾何の条件(円周上・棒の長さ・ナックルが剛体)で確認する。"""

import math
import unittest

from maya import cmds
from maya.api import OpenMaya as om

from mlrig.setups import DoubleWishbone


def _matrix(owner, attribute):
    """containerの行列アトリビュートの値。"""
    return om.MMatrix(cmds.getAttr("{}.{}".format(owner, attribute)))


class DoubleWishboneTest(unittest.TestCase):
    """標準ノードの数値評価・幾何の条件・範囲の端・単位・引数検査を確認する。"""

    def setUp(self):
        """移動・回転した土台を作る。"""
        cmds.file(new=True, force=True)
        cmds.currentUnit(angle="deg", linear="cm")
        self.base = cmds.createNode("transform", name="wishboneBase")
        cmds.setAttr(self.base + ".translate", 3, 7, -2)
        cmds.setAttr(self.base + ".rotate", 20, -35, 12)

    def check(self, owner, travel, lower=4.0, upper=3.0, knuckle=3.0, pivot=(1.0, 2.6), bump=1.5, droop=1.5,
              rest=0.0, base=None, tolerance=2e-3):
        """値の出力を式と比べ、3つの行列が機構の条件を満たすことを、角度の式から独立に確かめる。"""
        owner = str(owner)
        expected = DoubleWishbone.evaluate(travel, lower, upper, knuckle, pivot[0], pivot[1], bump, droop, rest)
        for attribute, value in expected.items():
            delta = 0.03 if attribute in ("lowerArmAngle", "upperArmAngle", "knuckleAngle", "camber") else tolerance
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), value, delta=delta, msg=attribute)
        world = om.MMatrix(cmds.getAttr(base + ".worldMatrix[0]")) if base else om.MMatrix()
        inverse = world.inverse()
        lowerArm = _matrix(owner, "lowerArmMatrix") * inverse
        upperArm = _matrix(owner, "upperArmMatrix") * inverse
        knuckleMatrix = _matrix(owner, "knuckleMatrix") * inverse
        ball = om.MPoint() * knuckleMatrix
        pivotPoint = om.MPoint(pivot[0], pivot[1], 0.0)
        joint = om.MPoint(cmds.getAttr(owner + ".upperJointX"), cmds.getAttr(owner + ".upperJointY"), 0.0)
        # ロワアーム: 支点が原点で、先(lowerLength, 0, 0)がロワ側のボールジョイント。半径lowerLengthの円周上で、高さが止めた上下動。
        self.assertTrue((om.MPoint() * lowerArm).isEquivalent(om.MPoint(), tolerance))
        self.assertTrue((om.MPoint(lower, 0.0, 0.0) * lowerArm).isEquivalent(ball, tolerance))
        self.assertAlmostEqual(om.MVector(ball).length(), lower, delta=tolerance)
        self.assertAlmostEqual(ball.y, expected["clampedTravel"], delta=tolerance)
        self.assertAlmostEqual(ball.z, 0.0, delta=tolerance)
        self.assertGreater(ball.x, 0.0)
        # ナックルは剛体: 2つのボールジョイントの間隔が常にknuckleLength。
        self.assertAlmostEqual((joint - ball).length(), knuckle, delta=tolerance)
        # アッパー側のボールジョイントは、P から U を見て右(車輪の側)。
        toPivot, toJoint = pivotPoint - ball, joint - ball
        self.assertLessEqual(toPivot.x * toJoint.y - toPivot.y * toJoint.x, 1e-6)
        # アッパーアーム: 支点が原点で、+Xがアッパー側のボールジョイントを向く。組み立てられる範囲では先が一致する。
        self.assertTrue((om.MPoint() * upperArm).isEquivalent(pivotPoint, tolerance))
        reach = (joint - pivotPoint).length()
        self.assertTrue((om.MPoint(reach, 0.0, 0.0) * upperArm).isEquivalent(joint, tolerance))
        if abs(expected["linkExcess"]) < 1e-9:
            self.assertAlmostEqual(reach, upper, delta=tolerance)
        # 基準の姿勢でアッパー側のボールジョイントを向いていたナックル上の向きが、今もそこを向く。
        restHeight = min(max(rest, -0.98 * lower), 0.98 * lower)
        restX, restJointX, restJointY = DoubleWishbone._solve(restHeight, lower, upper, knuckle, pivot[0],
                                                              pivot[1])[:3]
        restDirection = om.MVector(restJointX - restX, restJointY - restHeight, 0.0).normal()
        self.assertTrue((restDirection * knuckleMatrix).isEquivalent(toJoint.normal(), tolerance))
        self.assertAlmostEqual(cmds.getAttr(owner + ".scrub"), ball.x - restX, delta=tolerance)
        # キャンバー(上が外=+Xへ倒れると正)は、ナックルの+Yの傾きと一致する。
        up = om.MVector(0.0, 1.0, 0.0) * knuckleMatrix
        self.assertAlmostEqual(math.degrees(math.atan2(up.x, up.y)), expected["camber"], delta=0.03)

    def test_rest_pose(self):
        """上下動0ではロワアームが水平、ナックルは土台と同じ向き、キャンバー・横への動き・超過が0。"""
        owner = str(DoubleWishbone.create(self.base).container)
        for attribute in ("lowerArmAngle", "camber", "scrub", "excess", "clampedTravel", "linkExcess"):
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), 0.0, places=4, msg=attribute)
        self.assertAlmostEqual(cmds.getAttr(owner + ".ballJointX"), 4.0, places=5)
        knuckle = _matrix(owner, "knuckleMatrix") * om.MMatrix(cmds.getAttr(self.base + ".worldInverseMatrix[0]"))
        self.assertTrue(knuckle.isEquivalent(om.MTransformationMatrix().setTranslation(
            om.MVector(4.0, 0.0, 0.0), om.MSpace.kTransform).asMatrix(), 1e-4))
        self.check(owner, 0.0, base=self.base)

    def test_travel(self):
        """範囲の中の上下動で、式と幾何の条件に一致する。"""
        owner = str(DoubleWishbone.create(self.base).container)
        for travel in (-1.5, -1.0, -0.4, 0.0, 0.3, 0.9, 1.5):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                self.check(owner, travel, base=self.base)
                self.assertAlmostEqual(cmds.getAttr(owner + ".linkExcess"), 0.0, places=5)

    def test_parallelogram(self):
        """上下のアームが同じ長さで平行(平行四辺形)なら、上下してもナックルが傾かず、キャンバーが変わらない。"""
        owner = str(DoubleWishbone.create(self.base, lowerLength=4.0, upperLength=4.0, knuckleLength=3.0,
                                          upperX=0.0, upperY=3.0, bump=2.0, droop=2.0, name="parallel").container)
        for travel in (-2.0, -0.7, 0.0, 1.1, 2.0):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                self.assertAlmostEqual(cmds.getAttr(owner + ".camber"), 0.0, delta=0.02)
                self.assertAlmostEqual(cmds.getAttr(owner + ".knuckleAngle"), 0.0, delta=0.02)
                self.assertAlmostEqual(cmds.getAttr(owner + ".upperArmAngle"),
                                       cmds.getAttr(owner + ".lowerArmAngle"), delta=0.02)
                self.assertAlmostEqual(cmds.getAttr(owner + ".upperJointY"), travel + 3.0, delta=1e-3)
                self.check(owner, travel, upper=4.0, pivot=(0.0, 3.0), bump=2.0, droop=2.0, base=self.base)

    def test_camber_gain(self):
        """アッパーアームがロワアームより短いと、縮むほど車輪の上が内へ倒れる(負のキャンバー)。"""
        owner = str(DoubleWishbone.create(None, lowerLength=4.0, upperLength=2.5, knuckleLength=3.0, upperX=1.5,
                                          upperY=3.0, bump=1.5, droop=1.5, name="gain").container)
        previous = None
        for travel in (0.0, 0.5, 1.0, 1.5):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                camber = cmds.getAttr(owner + ".camber")
                if previous is not None:
                    self.assertLess(camber, previous - 0.05)
                previous = camber
                self.check(owner, travel, upper=2.5, pivot=(1.5, 3.0))
        self.assertLess(previous, -1.0)

    def test_limits_and_excess(self):
        """bump・droop の外は端で止まって excess に超えた量が出て、戻すと元へ戻る。0.98 lowerLength でも止まる。"""
        owner = str(DoubleWishbone.create(self.base, bump=1.0, droop=2.0).container)
        for travel, clamped, excess in ((0.5, 0.5, 0.0), (1.0, 1.0, 0.0), (1.8, 1.0, 0.8), (10.0, 1.0, 9.0),
                                        (0.0, 0.0, 0.0), (-2.0, -2.0, 0.0), (-2.6, -2.0, -0.6), (0.2, 0.2, 0.0)):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                self.assertAlmostEqual(cmds.getAttr(owner + ".clampedTravel"), clamped, places=6)
                self.assertAlmostEqual(cmds.getAttr(owner + ".excess"), excess, places=5)
                self.check(owner, travel, bump=1.0, droop=2.0, base=self.base)
        cmds.setAttr(owner + ".bump", 50.0)
        cmds.setAttr(owner + ".travel", 30.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".clampedTravel"), 0.98 * 4.0, places=5)
        self.check(owner, 30.0, bump=50.0, droop=2.0, base=self.base)

    def test_link_excess(self):
        """2つの円が届かない・近すぎる配置では距離を端で止め、linkExcess に足りない・余る量が出る。戻すと0へ戻る。"""
        owner = str(DoubleWishbone.create(self.base, bump=1.5, droop=3.9, name="reach").container)
        # 大きく下げると、アッパーアームとナックルを伸ばしきっても届かない(正)。ナックルはアッパーアームの支点を向く。
        cmds.setAttr(owner + ".travel", -3.9)
        far = math.hypot(1.0 - math.sqrt(16.0 - 3.9 * 3.9), 2.6 + 3.9) - 6.0
        self.assertGreater(far, 0.3)
        self.assertAlmostEqual(cmds.getAttr(owner + ".linkExcess"), far, delta=1e-3)
        self.check(owner, -3.9, droop=3.9, base=self.base)
        cmds.setAttr(owner + ".travel", 0.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".linkExcess"), 0.0, places=5)
        self.check(owner, 0.0, droop=3.9, base=self.base)
        # アッパーアームがナックルよりずっと長く、支点がボールジョイントに近すぎる(負)。
        cmds.setAttr(owner + ".upperLength", 5.0)
        cmds.setAttr(owner + ".knuckleLength", 1.0)
        cmds.setAttr(owner + ".upperPivotX", 2.0)
        cmds.setAttr(owner + ".upperPivotY", 1.0)
        near = math.hypot(2.0, 1.0) - 4.0
        self.assertAlmostEqual(cmds.getAttr(owner + ".linkExcess"), near, delta=1e-3)
        self.check(owner, 0.0, upper=5.0, knuckle=1.0, pivot=(2.0, 1.0), droop=3.9, rest=0.0, base=self.base)

    def test_edit_parameters(self):
        """生成後にアームの長さ・支点・限界を変えても、条件を満たす。"""
        owner = str(DoubleWishbone.create(None, name="edit").container)
        for lower, upper, knuckle, pivot, bump, droop, travel in (
                (4.0, 3.0, 3.0, (1.0, 2.6), 1.5, 1.5, 1.2), (6.0, 4.0, 3.5, (1.5, 3.0), 2.0, 3.0, -2.5),
                (3.0, 3.0, 2.0, (0.0, 2.0), 1.0, 1.0, 0.7), (5.0, 2.5, 4.0, (2.0, 4.5), 2.5, 0.5, -3.0),
                (2.5, 2.0, 2.0, (0.5, 2.2), 0.0, 0.0, 1.0)):
            with self.subTest(lower=lower, pivot=pivot, travel=travel):
                for attribute, value in (("lowerLength", lower), ("upperLength", upper), ("knuckleLength", knuckle),
                                         ("upperPivotX", pivot[0]), ("upperPivotY", pivot[1]), ("bump", bump),
                                         ("droop", droop), ("travel", travel)):
                    cmds.setAttr(owner + "." + attribute, value)
                self.check(owner, travel, lower=lower, upper=upper, knuckle=knuckle, pivot=pivot, bump=bump,
                           droop=droop)

    def test_rest_travel(self):
        """基準の姿勢(restTravel)でナックルが土台と同じ向きになり、camber・scrub が0になる。"""
        owner = str(DoubleWishbone.create(self.base, bump=2.0, droop=3.0, restTravel=-1.0, name="rest").container)
        cmds.setAttr(owner + ".travel", -1.0)
        for attribute in ("camber", "scrub"):
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), 0.0, places=4, msg=attribute)
        knuckle = _matrix(owner, "knuckleMatrix") * om.MMatrix(cmds.getAttr(self.base + ".worldInverseMatrix[0]"))
        self.assertTrue(om.MVector(1.0, 0.0, 0.0).isEquivalent(om.MVector(1.0, 0.0, 0.0) * knuckle, 1e-4))
        for travel in (-2.5, -1.0, 0.0, 1.0, 2.0):
            with self.subTest(travel=travel):
                cmds.setAttr(owner + ".travel", travel)
                self.check(owner, travel, bump=2.0, droop=3.0, rest=-1.0, base=self.base)
        # 生成後に基準の姿勢を変えられる。
        cmds.setAttr(owner + ".restTravel", 0.5)
        self.check(owner, 2.0, bump=2.0, droop=3.0, rest=0.5, base=self.base)

    def test_ui_units(self):
        """UIの単位がradian・meterでも、内部の値(cm・radian)の計算は変わらず、unitConversionを作らない。"""
        before = set(cmds.ls(type="unitConversion"))
        cmds.currentUnit(angle="rad", linear="m")
        try:
            owner = str(DoubleWishbone.create(self.base, name="units").container)
            self.assertEqual(set(cmds.ls(type="unitConversion")), before)
            cmds.setAttr(owner + ".travel", 0.01)
            expected = DoubleWishbone.evaluate(1.0, 4.0, 3.0, 3.0, 1.0, 2.6, 1.5, 1.5)
            self.assertAlmostEqual(cmds.getAttr(owner + ".lowerLength"), 0.04, places=6)
            self.assertAlmostEqual(cmds.getAttr(owner + ".upperJointY"), expected["upperJointY"] / 100.0, places=5)
            self.assertAlmostEqual(cmds.getAttr(owner + ".camber"), math.radians(expected["camber"]), places=4)
        finally:
            cmds.currentUnit(angle="deg", linear="cm")
        self.assertEqual(set(cmds.ls(type="unitConversion")), before)
        self.check(owner, 1.0, base=self.base)

    def test_base_follow(self):
        """土台の移動・回転に、3つの行列が追従する。"""
        owner = str(DoubleWishbone.create(self.base).container)
        cmds.setAttr(self.base + ".translate", -4, 3, 6)
        cmds.setAttr(self.base + ".rotate", -70, 10, 130)
        cmds.setAttr(owner + ".travel", -1.2)
        self.check(owner, -1.2, base=self.base)

    def test_invalid_arguments(self):
        """範囲外の長さ・限界、組み立てられない基準の姿勢、transformでない土台、既存の名前を拒否する。"""
        for kwargs in ({"lowerLength": 0}, {"upperLength": -1}, {"knuckleLength": 0}, {"lowerLength": float("nan")},
                       {"upperX": float("inf")}, {"upperY": True}, {"upperLength": "3"}, {"bump": -0.1},
                       {"droop": -1}, {"restTravel": 4.0}, {"restTravel": -5.0}, {"upperY": 12.0},
                       {"upperLength": 6.0, "knuckleLength": 1.0, "upperX": 3.0, "upperY": 1.0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                DoubleWishbone.create(self.base, **kwargs)
        with self.assertRaises(ValueError):
            DoubleWishbone.create("time1")
        self.assertFalse(cmds.objExists("doubleWishbone"))
        DoubleWishbone.create(self.base, name="taken")
        with self.assertRaises(ValueError):
            DoubleWishbone.create(self.base, name="taken")

    def test_undo_removes_graph(self):
        """生成を1回のUndoで取り消せる。"""
        cmds.undoInfo(state=True)
        cmds.flushUndo()
        before = set(cmds.ls())
        DoubleWishbone.create(self.base, name="undoWishbone")
        self.assertTrue(cmds.objExists("undoWishbone"))
        cmds.undo()
        self.assertEqual(set(cmds.ls()), before)


if __name__ == "__main__":
    unittest.main()

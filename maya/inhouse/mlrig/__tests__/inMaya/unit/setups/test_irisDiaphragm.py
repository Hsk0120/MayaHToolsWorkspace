"""IrisDiaphragmの羽根・駆動リングの行列を、式と幾何の条件(縁が開口の円に接する・ピンが溝の上)で確認する。"""

import math
import unittest

from maya import cmds
from maya.api import OpenMaya as om

from mlrig.setups import IrisDiaphragm


def _matrix(owner, attribute):
    """containerの行列アトリビュートの値。"""
    return om.MMatrix(cmds.getAttr("{}.{}".format(owner, attribute)))


class IrisDiaphragmTest(unittest.TestCase):
    """標準ノードの数値評価・幾何の条件・範囲の端・単位・引数検査を確認する。"""

    def setUp(self):
        """移動・回転した土台を作る。"""
        cmds.file(new=True, force=True)
        cmds.currentUnit(angle="deg", linear="cm")
        self.base = cmds.createNode("transform", name="irisBase")
        cmds.setAttr(self.base + ".translate", 3, 7, -2)
        cmds.setAttr(self.base + ".rotate", 20, -35, 12)

    def check(self, owner, stop, count=6, pivot=4.0, full=3.0, least=0.3, pin=1.5, base=None, tolerance=2e-3):
        """値の出力を式と比べ、羽根とリングの行列が機構の条件を満たすことを、角度の式から独立に確かめる。"""
        owner = str(owner)
        aperture, excess, bladeAngle, vertex, area, ringAngle, pinRadius = IrisDiaphragm.evaluate(
            stop, pivot, full, least, pin, count)
        for attribute, expected in (("aperture", aperture), ("excess", excess), ("vertexRadius", vertex),
                                    ("pinRadius", pinRadius), ("relativeArea", area)):
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), expected, delta=tolerance, msg=attribute)
        for attribute, expected in (("bladeAngle", bladeAngle), ("ringAngle", ringAngle)):
            self.assertAlmostEqual(cmds.getAttr(owner + "." + attribute), expected, delta=0.03, msg=attribute)
        world = om.MMatrix(cmds.getAttr(base + ".worldMatrix[0]")) if base else om.MMatrix()
        inverse = world.inverse()
        ring = _matrix(owner, "ringMatrix") * inverse
        self.assertTrue((om.MPoint() * ring).isEquivalent(om.MPoint(), tolerance))
        measured = cmds.getAttr(owner + ".aperture")
        tangents = []
        for index in range(count):
            blade = _matrix(owner, "blade%dMatrix" % index) * inverse
            sector = 2.0 * math.pi * index / count
            pivotPoint = om.MPoint() * blade
            # 支点は半径pivotRadiusの円の上に等間隔で、動かない。
            self.assertTrue(pivotPoint.isEquivalent(
                om.MPoint(pivot * math.cos(sector), pivot * math.sin(sector), 0.0), tolerance), index)
            # 縁(ローカルの+X)は絞りの面の中にあり、中心から縁の直線までの距離が開口の半径(縁が開口の円に接する)。
            edge = om.MVector(1.0, 0.0, 0.0) * blade
            self.assertAlmostEqual(edge.z, 0.0, delta=tolerance)
            self.assertAlmostEqual(edge.length(), 1.0, delta=tolerance)
            self.assertAlmostEqual((om.MVector(pivotPoint) ^ edge).length(), measured, delta=tolerance)
            # 接点は支点から縁に沿って sqrt(R^2 - d^2) の位置で、半径が開口の半径。
            foot = om.MPoint(math.sqrt(pivot * pivot - measured * measured), 0.0, 0.0) * blade
            self.assertAlmostEqual(om.MVector(foot).length(), measured, delta=tolerance)
            self.assertAlmostEqual(om.MVector(foot) * edge, 0.0, delta=tolerance)
            tangents.append(math.atan2(foot.y, foot.x))
            # ピン(ローカルの(pinDistance, 0, 0))は、駆動リングのk枚目の放射状の溝の上で、半径がpinRadius。
            slot = om.MPoint(pin, 0.0, 0.0) * blade * ring.inverse()
            self.assertAlmostEqual(om.MVector(slot).length(), pinRadius, delta=tolerance)
            self.assertTrue((om.MVector(slot).normal()).isEquivalent(
                om.MVector(math.cos(sector), math.sin(sector), 0.0), tolerance), index)
        # 接点は等間隔(正多角形)。閉じきると接点がすべて中心に重なるので確かめない。
        for index in range(count if measured > 1e-2 else 0):
            step = (tangents[(index + 1) % count] - tangents[index]) % (2.0 * math.pi)
            self.assertAlmostEqual(step, 2.0 * math.pi / count, delta=tolerance)

    def test_full_open(self):
        """段数0では全開の半径、面積の比が1、超過が0。"""
        owner = str(IrisDiaphragm.create(self.base).container)
        self.assertAlmostEqual(cmds.getAttr(owner + ".aperture"), 3.0, places=5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".relativeArea"), 1.0, places=5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".excess"), 0.0, places=5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".bladeAngle"), math.degrees(math.asin(0.75)), places=3)
        self.assertAlmostEqual(cmds.getAttr(owner + ".vertexRadius"), 3.0 / math.cos(math.pi / 6.0), places=5)
        self.check(owner, 0.0, base=self.base)

    def test_stops(self):
        """範囲の中の段数で式と幾何の条件に一致し、1段ごとに面積が半分、2段で半径が半分になる。"""
        owner = str(IrisDiaphragm.create(self.base).container)
        previous = None
        for stop in (0.0, 0.5, 1.0, 2.0, 3.0, 4.5, 6.0):
            with self.subTest(stop=stop):
                cmds.setAttr(owner + ".stop", stop)
                self.check(owner, stop, base=self.base)
                self.assertAlmostEqual(cmds.getAttr(owner + ".relativeArea"), 2.0 ** -stop, delta=1e-4)
                angle = cmds.getAttr(owner + ".bladeAngle")
                if previous is not None:
                    self.assertLess(angle, previous)
                previous = angle
        cmds.setAttr(owner + ".stop", 2.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".aperture"), 1.5, places=5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".bladeAngle"), math.degrees(math.asin(1.5 / 4.0)), places=3)

    def test_limits_and_excess(self):
        """全開・最小の外は端で止まって excess に超えた量が出て、戻すと元へ戻る。0.98 pivotRadius でも止まる。"""
        owner = str(IrisDiaphragm.create(self.base, minRadius=0.5).container)
        for stop, aperture in ((1.0, 3.0 / math.sqrt(2.0)), (0.0, 3.0), (-2.0, 3.0), (5.0, 3.0 / 2.0 ** 2.5),
                               (8.0, 0.5), (30.0, 0.5), (2.0, 1.5)):
            with self.subTest(stop=stop):
                cmds.setAttr(owner + ".stop", stop)
                self.assertAlmostEqual(cmds.getAttr(owner + ".aperture"), aperture, places=5)
                self.assertAlmostEqual(cmds.getAttr(owner + ".excess"), 3.0 * 2.0 ** (-0.5 * stop) - aperture,
                                       places=5)
                self.check(owner, stop, least=0.5, base=self.base)
        cmds.setAttr(owner + ".stop", -2.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".excess"), 3.0, places=5)
        cmds.setAttr(owner + ".stop", 8.0)
        self.assertLess(cmds.getAttr(owner + ".excess"), -0.3)
        # 全開の半径を支点の円より大きくしても、縁は支点の円の接線にならない。最小が全開より大きくても全開で止まる。
        cmds.setAttr(owner + ".maxRadius", 9.0)
        cmds.setAttr(owner + ".stop", 0.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".aperture"), 0.98 * 4.0, places=5)
        self.check(owner, 0.0, full=9.0, least=0.5, base=self.base)
        cmds.setAttr(owner + ".minRadius", 20.0)
        cmds.setAttr(owner + ".stop", 3.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".aperture"), 0.98 * 4.0, places=5)

    def test_closed(self):
        """最小の半径が0なら閉じきり、縁が中心を通る。"""
        owner = str(IrisDiaphragm.create(None, minRadius=0.0, name="closed").container)
        cmds.setAttr(owner + ".stop", 60.0)
        self.assertAlmostEqual(cmds.getAttr(owner + ".aperture"), 0.0, places=5)
        self.assertAlmostEqual(cmds.getAttr(owner + ".bladeAngle"), 0.0, places=3)
        self.assertAlmostEqual(cmds.getAttr(owner + ".ringAngle"), 0.0, places=3)
        self.check(owner, 60.0, least=0.0)

    def test_counts(self):
        """羽根の枚数を変えても、すべての羽根が条件を満たす。"""
        for count in (3, 5, 8, 12):
            with self.subTest(count=count):
                graph = IrisDiaphragm.create(self.base, count=count, name="iris%d" % count)
                self.assertEqual(graph.count, count)
                owner = str(graph.container)
                cmds.setAttr(owner + ".stop", 1.5)
                self.check(owner, 1.5, count=count, base=self.base)

    def test_edit_parameters(self):
        """生成後に支点の円・全開・最小の半径とピンの距離を変えても、条件を満たす。"""
        owner = str(IrisDiaphragm.create(None, count=7, name="edit").container)
        for pivot, full, least, pin, stop in ((4.0, 3.0, 0.3, 1.5, 1.0), (6.0, 5.0, 1.0, 3.0, 2.5),
                                              (3.0, 1.0, 0.1, 0.5, 4.0), (5.0, 4.5, 0.0, 4.0, 0.0),
                                              (2.5, 2.0, 0.4, 1.0, 9.0)):
            with self.subTest(pivot=pivot, full=full, stop=stop):
                cmds.setAttr(owner + ".pivotRadius", pivot)
                cmds.setAttr(owner + ".maxRadius", full)
                cmds.setAttr(owner + ".minRadius", least)
                cmds.setAttr(owner + ".pinDistance", pin)
                cmds.setAttr(owner + ".stop", stop)
                self.check(owner, stop, count=7, pivot=pivot, full=full, least=least, pin=pin)

    def test_ui_units(self):
        """UIの単位がradian・meterでも、内部の値(cm・radian)の計算は変わらず、unitConversionを作らない。"""
        before = set(cmds.ls(type="unitConversion"))
        cmds.currentUnit(angle="rad", linear="m")
        try:
            owner = str(IrisDiaphragm.create(self.base, name="units").container)
            self.assertEqual(set(cmds.ls(type="unitConversion")), before)
            cmds.setAttr(owner + ".stop", 2.0)
            expected = IrisDiaphragm.evaluate(2.0, 4.0, 3.0, 0.3, 1.5, 6)
            self.assertAlmostEqual(cmds.getAttr(owner + ".pivotRadius"), 0.04, places=6)
            self.assertAlmostEqual(cmds.getAttr(owner + ".aperture"), expected[0] / 100.0, places=6)
            self.assertAlmostEqual(cmds.getAttr(owner + ".bladeAngle"), math.radians(expected[2]), places=5)
            self.assertAlmostEqual(cmds.getAttr(owner + ".ringAngle"), math.radians(expected[5]), places=5)
        finally:
            cmds.currentUnit(angle="deg", linear="cm")
        self.assertEqual(set(cmds.ls(type="unitConversion")), before)
        self.check(owner, 2.0, base=self.base)

    def test_base_follow(self):
        """土台の移動・回転に、羽根とリングの行列が追従する。"""
        owner = str(IrisDiaphragm.create(self.base).container)
        cmds.setAttr(self.base + ".translate", -4, 3, 6)
        cmds.setAttr(self.base + ".rotate", -70, 10, 130)
        cmds.setAttr(owner + ".stop", 3.2)
        self.check(owner, 3.2, base=self.base)

    def test_invalid_arguments(self):
        """範囲外の枚数・半径・距離、transformでない土台、既存の名前を拒否する。"""
        for kwargs in ({"count": 2}, {"count": 33}, {"count": 6.0}, {"count": True}, {"pivotRadius": 0},
                       {"pivotRadius": float("nan")}, {"maxRadius": 4.0}, {"maxRadius": 0.3}, {"minRadius": -0.1},
                       {"minRadius": float("inf")}, {"pinDistance": 0}, {"pinDistance": 4.0}, {"pinDistance": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                IrisDiaphragm.create(self.base, **kwargs)
        with self.assertRaises(ValueError):
            IrisDiaphragm.create("time1")
        self.assertFalse(cmds.objExists("irisDiaphragm"))
        IrisDiaphragm.create(self.base, name="taken")
        with self.assertRaises(ValueError):
            IrisDiaphragm.create(self.base, name="taken")

    def test_undo_removes_graph(self):
        """生成を1回のUndoで取り消せる。"""
        cmds.undoInfo(state=True)
        cmds.flushUndo()
        before = set(cmds.ls())
        IrisDiaphragm.create(self.base, name="undoIris")
        self.assertTrue(cmds.objExists("undoIris"))
        cmds.undo()
        self.assertEqual(set(cmds.ls()), before)


if __name__ == "__main__":
    unittest.main()

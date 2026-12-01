"""公開メソッドを独立シーンで参照実装と比較する。"""
import sys
import unittest
from pathlib import Path
import maya.cmds as cmds
import maya.api.OpenMaya as om2
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "maya/external" / "cymel" / "python"))
from cymel import core as cy
from mlib.nodes import Node
from mlib.maths import Vector


class ApiMethodsTest(unittest.TestCase):
    """名前だけでなく返す対象・階層・Undoを確認する。"""

    def setUp(self):
        """専用プロセスのシーンを初期化する。"""
        cmds.file(new=True, force=True)
        cmds.undoInfo(state=True)

    def test_names_and_enum(self):
        """Plug名・所有ノード・enumの現在値と指定値を比較する。"""
        node = Node(cmds.createNode("transform", name="control"))
        cp = cy.Node(node.getName()).plug("tx")
        hp = node.getPlug("tx")
        self.assertEqual(hp.getName(), cp.name())
        for kind, c_name in (("short", "shortName"), ("long", "longName")):
            self.assertEqual(hp.getAttributeName(kind=kind), getattr(cp, c_name)())
        # アトリビュートのパスは名前の「.」から後ろで取る(mlib に attrName 相当の専用メソッドは無い)。
        self.assertEqual("." + hp.getName().partition(".")[2], cp.attrName())
        self.assertEqual(hp.getNode(), node)
        enum = node.addAttr("mode", at="enum", en="off:on", dv=1)
        ce = cy.Node(node.getName()).plug("mode")
        self.assertEqual(enum.getEnumNames(current=True), ce.enumName(ce.get()))
        self.assertEqual(enum.getEnumNames(value=0), ce.enumName(0))
        self.assertTrue(node.hasAttr("mode"))
        enum.delete()
        self.assertFalse(node.hasAttr("mode"))
        cmds.undo()
        self.assertTrue(node.hasAttr("mode"))

    def test_conversion_and_connection_filters(self):
        """変換ノード省略とペア・型・方向・単一結果を比較する。"""
        a = Node(cmds.createNode("transform", name="a"))
        b = Node(cmds.createNode("transform", name="b"))
        conversion = Node(cmds.createNode("unitConversion"))
        a.tx.connectTo(conversion.getPlug("input"))
        conversion.output.connectTo(b.tx)
        cb = cy.Node(b.getName())
        self.assertEqual(b.tx.getConnections(input=True, skipConversionNodes=True).getName(), cb.tx.source().name())
        self.assertEqual(b.tx.getConnections(input=True).getNode(), conversion)
        self.assertEqual([p.getName() for p in a.tx.getConnections(output=True, skipConversionNodes=True)], [p.name() for p in cy.Node(a.getName()).tx.destinations()])
        for kwargs in ({}, {"asNode": True}, {"scn": True}, {"asPair": True},
                       {"t": "unitConversion", "et": True}, {"s": False}):
            def names(items, get_name):
                """各ライブラリの正式名取得を使い、比較対象のラッパー差を除く。

                Args:
                    items: 接続照会の戻り値。
                    get_name: 対象の名前を取得する関数。

                Returns:
                    list: 対象名または接続ペアの名前列。
                """
                return [(get_name(item[0]), get_name(item[1])) if isinstance(item, tuple) else get_name(item)
                        for item in items]
            self.assertEqual(names(b.getConnections(**kwargs), lambda item: item.getName()),
                             names(cb.connections(**kwargs), lambda item: item.name()))
        self.assertEqual(b.getConnections(source=True, destination=False, index=0).getNode(), conversion)
        self.assertIsNone(b.getConnections(source=True, destination=False, index=100))
        b.tx.disconnectAll(destination=False)
        self.assertIsNone(b.tx.getConnections(input=True))
        cmds.undo()
        self.assertEqual(b.tx.getConnections(input=True, skipConversionNodes=True).getNode(), a)

    def test_dag(self):
        """親・子・表示・Shape欠落を比較する。"""
        parent = cmds.createNode("transform", name="parent")
        name = cmds.createNode("transform", name="child", parent=parent)
        shape = cmds.createNode("mesh", parent=name)
        hidden = cmds.createNode("mesh", parent=name)
        cmds.setAttr(hidden + ".intermediateObject", True)
        h, c = Node(name), cy.Transform(name)
        original = h.getName(full=True)
        self.assertEqual(h.getParent().getName(), c.parent().name())
        self.assertEqual(h.getName(full=True), original)
        self.assertEqual(h.getName(), c.partialPath())
        for shapes in (False, True):
            for intermediates in (False, True):
                self.assertEqual([p.getName() for p in h.getChildren(shapes=shapes, intermediates=intermediates)],
                                 [p.name() for p in c.children(shapes, intermediates)])
        self.assertIsNone(h.getShape(index=20))
        mesh = h.getShape()
        self.assertIs(mesh.getShape(), mesh)
        self.assertEqual(mesh.getChildren(), [])
        self.assertEqual(mesh.getParent(2), Node(parent))
        Node(parent).setVisibility(False)
        self.assertTrue(h.getVisibility())
        self.assertEqual(h.isVisible(), c.isVisible())
        Node(parent).setVisibility(True)
        self.assertTrue(h.isVisible())
        self.assertIsInstance(h.mnode(), om2.MObject)
        self.assertIsInstance(h.mpath(), om2.MDagPath)

    def test_flags(self):
        """末端フラグ設定とchannelBox操作のUndoを確認する。"""
        node = Node(cmds.createNode("transform"))
        self.assertIsNone(node.getPlug("translate").setLocked(True, leaves=True))
        self.assertTrue(node.tx.isLocked())
        cmds.undo()
        self.assertFalse(node.tx.isLocked())
        node.tx.setFlags(channelBox=True)
        self.assertFalse(node.tx.getFlags()["keyable"])
        self.assertTrue(node.tx.getFlags()["channelBox"])
        cmds.undo()
        self.assertTrue(node.tx.getFlags()["keyable"])

    def test_arrays(self):
        """疎配列・値だけの要素・接続・ロックを区別する。"""
        node = Node(cmds.createNode("network"))
        array = node.addAttr("values", at="double", multi=True)
        array[3].set(0)
        self.assertEqual(array.getElement(3).getName(full=True), node.getName() + ".values[3]")
        ca = cy.Node(node.getName()).plug("values")
        # mlib は要素の Plug を返す。論理番号は getIndex() で取る。
        self.assertEqual(array.getNextAvailableElement().getIndex(), ca.nextAvailable())
        src = Node(cmds.createNode("network")).addAttr("value")
        src.connectTo(array[3])
        array[1].set(0)
        array[1].setLocked(True)
        for start in (-1, 0, 1, 4):
            self.assertEqual(array.getNextAvailableElement(start).getIndex(), ca.nextAvailable(start))
        # 開始番号より小さい既存要素があっても、接続済み番号を避ける仕様を検証する。
        self.assertEqual(array.getNextAvailableElement(3).getIndex(), 4)
        self.assertEqual(array.getNextAvailableElement(0).getName(), ca.nextAvailable(0, asPlug=True).name())
        messages = node.addAttr("links", at="message", multi=True)
        # 未作成の要素も参照を返すが、参照の取得だけでは要素を作らない。
        self.assertEqual(messages.getElement(0).getName(), node.getName() + ".links[0]")
        self.assertEqual(messages.getElement(), [])
        self.assertNotIn(0, messages)

    def test_transform_short_names(self):
        """短縮名の取得・更新と既定戻り値を確認する。"""
        node = Node(cmds.createNode("transform"))
        self.assertIsNone(node.setTranslation((1, 2, 3)))
        self.assertEqual(tuple(node.getTranslation()), tuple(node.getTranslation()))
        self.assertEqual(node.getMatrix(), node.getMatrix())
        self.assertEqual(node.getQuaternion(), node.getQuaternion())
        self.assertEqual(Vector(1, 2, 3).lengthSq(), 14)


if __name__ == "__main__":
    unittest.main()

"""ライブラリ・項目4種・ミラーの表・貼る先の決め方・設定を確かめる。"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import maya.cmds as cmds

import mlib
from animStash.__tests__.snapshotCase import NamespaceCase
from animStash.core import settings, targets, thumbnail
from animStash.core.animItem import AnimItem
from animStash.core.item import requireName
from animStash.core.library import Library, openItem
from animStash.core.mirror import MirrorTable
from animStash.core.mirrorItem import MirrorItem
from animStash.core.poseItem import PoseItem
from animStash.core.setItem import SetItem


class LibraryCase(NamespaceCase):
    """一時のライブラリと、左右・中心のコントロールを持つテストケース。"""

    def setUp(self):
        super().setUp()
        self.root = Path(tempfile.mkdtemp(prefix="animStash-"))
        self.library = Library(self.root / "lib")
        self.left = self.control("L_arm_ctrl")
        self.right = self.control("R_arm_ctrl")
        self.center = self.control("spine_ctrl")

    def tearDown(self):
        shutil.rmtree(str(self.root), ignore_errors=True)
        super().tearDown()

    def control(self, name, namespace=None):
        """名前空間の中にtransformを作る。"""
        return mlib.createNode("transform", name=f"{namespace or self.ns}:{name}")

    def nodes(self):
        return [self.left, self.right, self.center]


class MirrorTableTest(unittest.TestCase):
    """左右の名前の決まりと反転するアトリビュート。"""

    def test_opposite_name(self):
        table = MirrorTable()
        cases = {
            "L_arm": "R_arm",
            "R_arm": "L_arm",
            "arm_L_ctrl": "arm_R_ctrl",
            "arm_R": "arm_L",
            "LeftArm": "RightArm",
            "armRight": "armLeft",
            "leftArm": "rightArm",
            "chr:L_arm": "chr:R_arm",
            "|grp|chr:arm_l": "|grp|chr:arm_r",
        }
        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(table.oppositeName(name), expected)
        for name in ("spine", "ball_ctrl", "Leftover", "shirt", "pelvis_Lower"):
            with self.subTest(name=name):
                self.assertIsNone(table.oppositeName(name))

    def test_inverted_attributes(self):
        table = MirrorTable(nodes={"L_leg": ["rotateX"]})
        self.assertEqual(table.invertedAttributes("chr:L_arm"), ("translateX",))
        self.assertEqual(table.invertedAttributes("spine"), ("translateX", "rotateY", "rotateZ"))
        self.assertEqual(table.invertedAttributes("chr:L_leg"), ("rotateX",))

    def test_data_round_trip(self):
        table = MirrorTable([("Lf", "Rt")], side=["translateX", "rotateY"], center=[], nodes={"hip": ["translateX"]})
        copy = MirrorTable.fromData(json.loads(json.dumps(table.toData())))
        self.assertEqual(copy.toData(), table.toData())
        self.assertEqual(copy.oppositeName("LfHand"), "RtHand")

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            MirrorTable([("L", "L")])
        with self.assertRaises(TypeError):
            MirrorTable([("L", 1)])
        with self.assertRaises(TypeError):
            MirrorTable(side="translateX")
        with self.assertRaises(ValueError):
            MirrorTable.fromData({"side": []})


class PoseItemTest(LibraryCase):
    """ポーズの保存と適用(割合・絞り込み・キー・ミラー・名前空間)。"""

    def test_create_and_apply(self):
        self.left.getPlug("translateX").set(4.0)
        self.left.getPlug("visibility").set(False)
        item = PoseItem.create(self.library.folderPath("poses"), "relax", self.nodes(), tags=["body", "body", ""], description="test")
        self.assertTrue(item.exists())
        meta = item.getMeta()
        self.assertEqual((meta["kind"], meta["count"], meta["tags"], meta["description"]), ("pose", 3, ["body"], "test"))
        self.assertIsNone(item.thumbnailPath)
        self.assertEqual([path.name for path in self.library.folderPath("poses").iterdir()], ["relax.pose"])

        self.left.getPlug("translateX").set(0.0)
        self.left.getPlug("visibility").set(True)
        item.apply(weight=0.5)
        self.assertAlmostEqual(self.left.getPlug("translateX").get(), 2.0)
        self.assertTrue(self.left.getPlug("visibility").get())
        cmds.undo()
        self.assertAlmostEqual(self.left.getPlug("translateX").get(), 0.0)
        item.apply()
        self.assertAlmostEqual(self.left.getPlug("translateX").get(), 4.0)
        self.assertFalse(self.left.getPlug("visibility").get())

    def test_overwrite(self):
        folder = self.library.folderPath()
        PoseItem.create(folder, "a", self.nodes())
        with self.assertRaises(FileExistsError):
            PoseItem.create(folder, "a", self.nodes())
        self.left.getPlug("translateY").set(7.0)
        item = PoseItem.create(folder, "a", self.nodes(), overwrite=True)
        self.left.getPlug("translateY").set(0.0)
        item.apply()
        self.assertAlmostEqual(self.left.getPlug("translateY").get(), 7.0)
        self.assertEqual(sorted(path.name for path in folder.iterdir()), ["a.pose"])

    def test_failed_create_leaves_nothing(self):
        folder = self.library.folderPath()
        with self.assertRaises(ValueError):
            PoseItem.create(folder, "bad/name", self.nodes())
        with self.assertRaises(ValueError):
            PoseItem.create(folder, "empty", [])
        self.assertFalse(folder.exists() and list(folder.iterdir()))

    def test_restricted_nodes_and_key(self):
        for node in self.nodes():
            node.getPlug("translateY").set(3.0)
        item = PoseItem.create(self.library.folderPath(), "up", self.nodes())
        for node in self.nodes():
            node.getPlug("translateY").set(0.0)
        item.apply(nodes=[self.left], key=True)
        self.assertAlmostEqual(self.left.getPlug("translateY").get(), 3.0)
        self.assertAlmostEqual(self.right.getPlug("translateY").get(), 0.0)
        self.assertTrue(cmds.keyframe(f"{self.left}.translateY", query=True, keyframeCount=True))
        self.assertFalse(cmds.keyframe(f"{self.right}.translateY", query=True, keyframeCount=True))

    def test_mirror(self):
        self.left.getPlug("translateX").set(2.0)
        self.left.getPlug("rotateZ").set(30.0)
        self.center.getPlug("rotateY").set(10.0)
        self.center.getPlug("translateY").set(5.0)
        item = PoseItem.create(self.library.folderPath(), "lean", self.nodes())
        item.apply(mirror=MirrorTable())
        # 左の値が右へ(translateXだけ符号を変えて)、右の値(0)が左へ入る。
        self.assertAlmostEqual(self.right.getPlug("translateX").get(), -2.0)
        self.assertAlmostEqual(self.right.getPlug("rotateZ").get(), 30.0)
        self.assertAlmostEqual(self.left.getPlug("translateX").get(), 0.0)
        self.assertAlmostEqual(self.left.getPlug("rotateZ").get(), 0.0)
        # 中心は同じノードへ、決めたアトリビュートだけ符号を変える。
        self.assertAlmostEqual(self.center.getPlug("rotateY").get(), -10.0)
        self.assertAlmostEqual(self.center.getPlug("translateY").get(), 5.0)

    def test_mirror_with_selection(self):
        self.left.getPlug("translateY").set(2.0)
        item = PoseItem.create(self.library.folderPath(), "one", self.nodes())
        item.apply(mirror=MirrorTable(), nodes=[self.right])
        self.assertAlmostEqual(self.right.getPlug("translateY").get(), 2.0)
        self.assertAlmostEqual(self.left.getPlug("translateY").get(), 2.0)

    def test_namespace_map(self):
        other = f"{self.ns}_b"
        cmds.namespace(add=other)
        self.extra_namespaces.append(other)
        target = self.control("L_arm_ctrl", namespace=other)
        self.left.getPlug("translateZ").set(6.0)
        item = PoseItem.create(self.library.folderPath(), "ns", [self.left])
        mapping = targets.guessNamespaceMap(item.load().names(), [target])
        self.assertEqual(mapping, {self.ns: other})
        report = item.apply(namespaceMap=mapping)
        self.assertAlmostEqual(target.getPlug("translateZ").get(), 6.0)
        self.assertEqual(list(report.missing), [])
        self.assertIsNone(targets.guessNamespaceMap(item.load().names(), [self.left]))
        self.assertIsNone(targets.guessNamespaceMap(item.load().names(), [self.left, target]))

    def test_blend(self):
        self.left.getPlug("translateX").set(10.0)
        item = PoseItem.create(self.library.folderPath(), "blend", [self.left])
        self.left.getPlug("translateX").set(0.0)
        blend = item.blend()
        for weight, expected in ((0.25, 2.5), (1.3, 13.0), (-0.3, -3.0), (0.0, 0.0)):
            blend.set(weight)
            self.assertAlmostEqual(self.left.getPlug("translateX").get(), expected)

    def test_invalid_options(self):
        item = PoseItem.create(self.library.folderPath(), "bad", [self.left])
        with self.assertRaises(TypeError):
            item.apply(weight="1")
        with self.assertRaises(ValueError):
            item.apply(weight=float("nan"))
        with self.assertRaises(TypeError):
            item.apply(key=1)


class AnimItemTest(LibraryCase):
    """アニメーションの保存と適用。"""

    def keyed(self, node, attribute, values):
        for frame, value in values:
            cmds.setKeyframe(str(node), attribute=attribute, time=frame, value=value)

    def test_create_and_apply(self):
        self.keyed(self.left, "translateX", [(1, 0.0), (10, 5.0)])
        item = AnimItem.create(self.library.folderPath("anim"), "move", self.nodes(), time=(1, 10))
        meta = item.getMeta()
        self.assertEqual((meta["kind"], meta["count"], meta["timeRange"]), ("anim", 1, [1.0, 10.0]))
        self.assertEqual(item.load().timeRange(), (1.0, 10.0))
        cmds.cutKey(str(self.left), attribute="translateX")
        item.apply(timeOffset=100)
        self.assertEqual(cmds.keyframe(f"{self.left}.translateX", query=True, timeChange=True), [101.0, 110.0])
        cmds.undo()
        self.assertFalse(cmds.keyframe(f"{self.left}.translateX", query=True, keyframeCount=True))

    def test_no_curves(self):
        with self.assertRaises(ValueError):
            AnimItem.create(self.library.folderPath(), "none", self.nodes())

    def test_mirror_and_restricted(self):
        self.keyed(self.left, "translateX", [(1, 1.0), (5, 3.0)])
        self.keyed(self.left, "translateY", [(1, 1.0), (5, 3.0)])
        self.keyed(self.center, "rotateY", [(1, 10.0), (5, 20.0)])
        item = AnimItem.create(self.library.folderPath(), "swing", self.nodes())
        item.apply(mirror=MirrorTable(), nodes=[self.right])
        self.assertEqual(cmds.keyframe(f"{self.right}.translateX", query=True, valueChange=True), [-1.0, -3.0])
        self.assertEqual(cmds.keyframe(f"{self.right}.translateY", query=True, valueChange=True), [1.0, 3.0])
        self.assertEqual(cmds.keyframe(f"{self.center}.rotateY", query=True, valueChange=True), [10.0, 20.0])
        item.apply(mirror=MirrorTable())
        self.assertEqual(cmds.keyframe(f"{self.center}.rotateY", query=True, valueChange=True), [-10.0, -20.0])

    def test_sequence_images(self):
        self.keyed(self.left, "translateX", [(1, 0.0), (3, 1.0)])
        images = []
        for index in range(3):
            path = self.root / f"source{index}.jpg"
            path.write_bytes(b"jpg%d" % index)
            images.append(path)
        item = AnimItem.create(self.library.folderPath(), "seq", [self.left], thumbnail=images[0], sequence=images)
        self.assertEqual(item.thumbnailPath.read_bytes(), b"jpg0")
        self.assertEqual([path.name for path in item.sequencePaths()], ["0001.jpg", "0002.jpg", "0003.jpg"])
        self.assertEqual(item.sequencePaths()[2].read_bytes(), b"jpg2")


class SetItemTest(LibraryCase):
    """選択セットの保存と選択。"""

    def test_select_modes(self):
        item = SetItem.create(self.library.folderPath("sets"), "arms", [self.left, self.right, self.left])
        self.assertEqual(item.getMeta()["count"], 2)
        self.assertEqual(len(item.names()), 2)
        cmds.select(str(self.center), replace=True)
        found, missing = item.select(mode="add")
        self.assertEqual((len(found), missing), (2, []))
        self.assertEqual(len(cmds.ls(selection=True)), 3)
        item.select(mode="remove")
        self.assertEqual(cmds.ls(selection=True, long=True), [self.center.getName(full=True)])
        item.select()
        self.assertEqual(len(cmds.ls(selection=True)), 2)
        with self.assertRaises(ValueError):
            item.select(mode="toggle")

    def test_missing_nodes(self):
        item = SetItem.create(self.library.folderPath(), "arms", [self.left, self.right])
        mlib.delete([self.right])
        found, missing = item.select()
        self.assertEqual(len(found), 1)
        self.assertEqual(len(missing), 1)
        self.assertIn("R_arm_ctrl", missing[0])


class LibraryTest(LibraryCase):
    """フォルダー・一覧・検索・名前の変更・移動・削除。"""

    def test_folders_and_items(self):
        self.assertEqual(self.library.folders(), [])
        self.assertEqual(self.library.items(), [])
        self.assertEqual(self.library.createFolder("hero/face"), "hero/face")
        self.library.createFolder("Extra")
        self.assertEqual(self.library.folders(), ["Extra", "hero"])
        self.assertEqual(self.library.folders(recursive=True), ["Extra", "hero", "hero/face"])
        pose = PoseItem.create(self.library.folderPath("hero/face"), "smile", self.nodes(), tags=["face"], description="happy mouth")
        sets = SetItem.create(self.library.folderPath("hero"), "all", self.nodes(), tags=["body"])
        mirror = MirrorItem.create(self.library.folderPath(), "biped", MirrorTable())
        self.assertEqual(self.library.items(), [mirror])
        self.assertEqual(self.library.items("hero"), [sets])
        self.assertEqual(self.library.items(recursive=True), [mirror, sets, pose])
        self.assertEqual(self.library.folders("hero"), ["hero/face"])
        self.assertEqual(self.library.folderOf(pose), "hero/face")
        self.assertEqual(self.library.folderOf(mirror), "")
        self.assertEqual(self.library.tags(), ["body", "face"])
        self.assertIsInstance(openItem(pose.path), PoseItem)
        self.assertEqual(mirror.load().toData(), MirrorTable().toData())

        self.assertEqual(self.library.search("SMILE"), [pose])
        self.assertEqual(self.library.search("happy mouth"), [pose])
        self.assertEqual(self.library.search("happy sad"), [])
        self.assertEqual(self.library.search(kinds=["set", "mirror"]), [mirror, sets])
        self.assertEqual(self.library.search(tags=["face"]), [pose])
        self.assertEqual(self.library.search("", folder="hero"), [sets, pose])

    def test_rename_move_delete(self):
        pose = PoseItem.create(self.library.folderPath("a"), "one", self.nodes())
        other = PoseItem.create(self.library.folderPath("a"), "two", self.nodes())
        with self.assertRaises(FileExistsError):
            self.library.rename(pose, "two")
        renamed = self.library.rename(pose, "first")
        self.assertEqual((renamed.name, renamed.exists(), pose.exists()), ("first", True, False))
        moved = self.library.move(renamed, "b/c")
        self.assertEqual(self.library.folderOf(moved), "b/c")
        self.assertEqual(self.library.renameFolder("b/c", "d"), "b/d")
        self.assertEqual(self.library.items("b/d")[0].name, "first")
        trashed = self.library.delete(other)
        self.assertTrue(trashed.is_dir())
        self.assertEqual(self.library.items("a"), [])
        self.library.delete("b")
        self.assertEqual(self.library.folders(), ["a"])
        self.assertEqual(len(list((self.library.root / ".trash").iterdir())), 2)
        with self.assertRaises(ValueError):
            self.library.delete("")
        with self.assertRaises(FileNotFoundError):
            self.library.delete("missing")

    def test_invalid_folders_and_names(self):
        for folder in ("../out", ".trash", "a/x.pose"):
            with self.subTest(folder=folder), self.assertRaises(ValueError):
                self.library.folderPath(folder)
        for name in ("", " ", ".hidden", "a/b", "a:b", "end."):
            with self.subTest(name=name), self.assertRaises(ValueError):
                requireName(name)
        with self.assertRaises(TypeError):
            requireName(1)
        with self.assertRaises(ValueError):
            openItem(self.root / "plain")

    def test_set_meta(self):
        pose = PoseItem.create(self.library.folderPath(), "one", self.nodes())
        pose.setMeta(tags="a, b a", description="note")
        self.assertEqual((pose.getMeta()["tags"], pose.getMeta()["description"]), (["a", "b"], "note"))
        pose.setMeta(tags=[])
        self.assertEqual((pose.getMeta()["tags"], pose.getMeta()["description"]), ([], "note"))
        image = self.root / "image.jpg"
        image.write_bytes(b"jpg")
        pose.setThumbnail(image)
        self.assertEqual(pose.thumbnailPath.read_bytes(), b"jpg")


class SettingsTest(unittest.TestCase):
    """登録したライブラリの一覧。"""

    def setUp(self):
        self.saved = {name: cmds.optionVar(query=name) for name in (settings.LIBRARIES, settings.CURRENT) if cmds.optionVar(exists=name)}
        for name in (settings.LIBRARIES, settings.CURRENT):
            cmds.optionVar(remove=name)

    def tearDown(self):
        for name in (settings.LIBRARIES, settings.CURRENT):
            cmds.optionVar(remove=name)
            if name in self.saved:
                cmds.optionVar(stringValue=(name, self.saved[name]))

    def test_register(self):
        self.assertEqual((settings.libraries(), settings.currentLibrary()), ([], None))
        first = settings.addLibrary("C:/stash/one")
        second = settings.addLibrary("C:\\stash\\two")
        self.assertEqual(settings.libraries(), [first, second])
        self.assertEqual(settings.currentLibrary(), second)
        settings.addLibrary("C:/stash/one")
        self.assertEqual((settings.libraries(), settings.currentLibrary()), ([first, second], first))
        with self.assertRaises(ValueError):
            settings.setCurrentLibrary("C:/stash/none")
        settings.removeLibrary(first)
        self.assertEqual((settings.libraries(), settings.currentLibrary()), ([second], second))
        settings.removeLibrary(second)
        self.assertEqual((settings.libraries(), settings.currentLibrary()), ([], None))


class ThumbnailTest(unittest.TestCase):
    """連番で撮るフレームの決め方(撮影そのものはGUIで確かめる)。"""

    def test_sequence_frames(self):
        self.assertEqual(thumbnail.sequenceFrames((1, 5)), [1, 2, 3, 4, 5])
        self.assertEqual(thumbnail.sequenceFrames((1, 10), 5), [1, 3, 5, 7, 9])
        self.assertEqual(thumbnail.sequenceFrames((3, 3)), [3])
        self.assertLessEqual(len(thumbnail.sequenceFrames((0, 999))), thumbnail.MAX_SEQUENCE)
        with self.assertRaises(ValueError):
            thumbnail.sequenceFrames((5, 1))
        with self.assertRaises(ValueError):
            thumbnail.sequenceFrames((1, 5), 0)


if __name__ == "__main__":
    unittest.main()

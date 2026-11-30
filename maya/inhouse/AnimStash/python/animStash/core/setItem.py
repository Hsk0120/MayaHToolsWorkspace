"""選択セットの項目(``.set``)。"""

import json

import mlib
from mlib.json import NameMapping, NodeRef

from .item import Item
from .snapshot.base import nodeData, nodeRef, requireNodes

#: data.json の形式名と版。
FORMAT = "animStash.set"
VERSION = 1

#: 選び方。
MODES = ("replace", "add", "remove")


class SetItem(Item):
    """ノードの組を保存した項目。選ぶ・選択に加える・選択から外すに使う。

    Examples:
        >>> item = SetItem.create(folder, "arm_L", mlib.ls(selection=True))
        >>> found, missing = item.select(mode="add")
    """

    KIND = "set"
    SUFFIX = ".set"

    @classmethod
    def create(cls, folder, name, nodes, *, tags=(), description="", thumbnail=None, overwrite=False):
        """ノードの組を保存して、項目を作る。

        Args:
            folder (str | Path): 項目を置くフォルダー。
            name (str): 項目の名前。
            nodes (Iterable[Node | str]): 保存するノード。
            tags (Iterable[str]): タグ。
            description (str): 説明。
            thumbnail (str | Path | None): サムネイルの画像。既定はNone。
            overwrite (bool): Trueなら、同じ名前の項目を置き換える。既定はFalse。

        Returns:
            SetItem: 作った項目。

        Raises:
            FileExistsError: 同じ名前の項目があり、overwriteがFalseの場合。
            ValueError: 保存するノードが無い場合。
        """
        entries = []
        seen = set()
        for node in requireNodes(nodes):
            full = node.getName(full=True)
            if full not in seen:
                seen.add(full)
                entries.append(nodeData(NodeRef.capture(node)))
        if not entries:
            raise ValueError("No nodes to save.")
        data = {"format": FORMAT, "version": VERSION, "nodes": entries}

        def write(path):
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        return cls._store(folder, name, write, {"count": len(entries)}, tags=tags, description=description, thumbnail=thumbnail, overwrite=overwrite)

    def names(self):
        """保存してあるノードの名前(名前空間つき)を返す。

        Returns:
            list[str]: ノードの名前。

        Raises:
            ValueError: データの形が正しくない場合。
        """
        return [nodeRef(entry).name for entry in self._entries()]

    def resolve(self, *, namespaceMap=None):
        """保存したノードを、今のシーンで探す。

        Args:
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。

        Returns:
            tuple[list[Node], list[str]]: (見つかったノード, 見つからなかった名前)。

        Raises:
            ValueError: データの形が正しくない場合。
        """
        mapping = NameMapping(namespaceMap=namespaceMap)
        found, missing = [], []
        for entry in self._entries():
            ref = nodeRef(entry)
            node = ref.resolve(mapping)
            if node is None:
                missing.append(mapping.convert(ref.name))
            else:
                found.append(node)
        return found, missing

    def select(self, *, mode="replace", namespaceMap=None):
        """保存したノードを選ぶ。

        Args:
            mode (str): ``"replace"`` (選び直す)・``"add"`` (選択に加える)・``"remove"`` (選択から外す)。既定は ``"replace"``。
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。

        Returns:
            tuple[list[Node], list[str]]: (見つかったノード, 見つからなかった名前)。

        Raises:
            ValueError: modeが対応していない値の場合、またはデータの形が正しくない場合。
        """
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}: {mode}")
        found, missing = self.resolve(namespaceMap=namespaceMap)
        if mode == "replace":
            mlib.select(found, replace=True) if found else mlib.select(clear=True)
        elif found:
            mlib.select(found, add=True) if mode == "add" else mlib.select(found, deselect=True)
        return found, missing

    def _entries(self):
        """``data.json`` のノードの参照の並びを返す。"""
        data = self.readData()
        if data.get("format") != FORMAT or not isinstance(data.get("nodes"), list):
            raise ValueError(f"Invalid selection set data: {self.dataPath}")
        return data["nodes"]

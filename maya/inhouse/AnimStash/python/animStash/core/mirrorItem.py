"""ミラーの表の項目(``.mirror``)。"""

import json

from .item import Item
from .mirror import MirrorTable

#: data.json の形式名と版。
FORMAT = "animStash.mirror"
VERSION = 1


class MirrorItem(Item):
    """左右の名前の決まりと、反転するアトリビュートを保存した項目。

    Examples:
        >>> item = MirrorItem.create(folder, "biped", MirrorTable())
        >>> poseItem.apply(mirror=item.load())
    """

    KIND = "mirror"
    SUFFIX = ".mirror"

    @classmethod
    def create(cls, folder, name, table, *, tags=(), description="", thumbnail=None, overwrite=False):
        """ミラーの表を保存して、項目を作る。

        Args:
            folder (str | Path): 項目を置くフォルダー。
            name (str): 項目の名前。
            table (MirrorTable): 保存する表。
            tags (Iterable[str]): タグ。
            description (str): 説明。
            thumbnail (str | Path | None): サムネイルの画像。既定はNone。
            overwrite (bool): Trueなら、同じ名前の項目を置き換える。既定はFalse。

        Returns:
            MirrorItem: 作った項目。

        Raises:
            TypeError: tableがMirrorTableでない場合。
            FileExistsError: 同じ名前の項目があり、overwriteがFalseの場合。
        """
        if not isinstance(table, MirrorTable):
            raise TypeError("table must be a MirrorTable.")
        data = dict(table.toData(), format=FORMAT, version=VERSION)

        def write(path):
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        return cls._store(folder, name, write, {"count": len(table.pairs)}, tags=tags, description=description, thumbnail=thumbnail, overwrite=overwrite)

    def load(self):
        """保存した表を読む。

        Returns:
            MirrorTable: 保存した表。

        Raises:
            ValueError: データの形が正しくない場合。
        """
        data = self.readData()
        if data.get("format") != FORMAT:
            raise ValueError(f"Invalid mirror table data: {self.dataPath}")
        return MirrorTable.fromData(data)

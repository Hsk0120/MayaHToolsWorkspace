"""ポーズの項目(``.pose``)。"""

from . import targets
from .item import Item
from .snapshot import PoseSnapshot


class PoseItem(Item):
    """キーを打てるアトリビュートの値を保存した項目。

    Examples:
        >>> item = PoseItem.create(folder, "relax", mlib.ls(selection=True))
        >>> item.apply(weight=0.5)
    """

    KIND = "pose"
    SUFFIX = ".pose"

    @classmethod
    def create(cls, folder, name, nodes, *, tags=(), description="", thumbnail=None, overwrite=False):
        """ノードの今の値を保存して、項目を作る。

        Args:
            folder (str | Path): 項目を置くフォルダー。
            name (str): 項目の名前。
            nodes (Iterable[Node | str]): 保存するノード。
            tags (Iterable[str]): タグ。
            description (str): 説明。
            thumbnail (str | Path | None): サムネイルの画像。既定はNone。
            overwrite (bool): Trueなら、同じ名前の項目を置き換える。既定はFalse。

        Returns:
            PoseItem: 作った項目。

        Raises:
            FileExistsError: 同じ名前の項目があり、overwriteがFalseの場合。
            ValueError: 保存するノードが無い場合。
        """
        snapshot = PoseSnapshot.capture(nodes)
        count = len(snapshot.names())
        if not count:
            raise ValueError("No nodes to save.")
        return cls._store(folder, name, snapshot.save, {"count": count}, tags=tags, description=description, thumbnail=thumbnail, overwrite=overwrite)

    def load(self):
        """保存したデータを読む。

        Returns:
            PoseSnapshot: 保存したポーズ。
        """
        return PoseSnapshot.load(self.dataPath)

    def apply(self, *, nodes=None, namespaceMap=None, weight=1.0, key=False, mirror=None):
        """ポーズを貼る。1回のUndoにまとめる。

        Args:
            nodes (Iterable[Node | str] | None): 貼る先を絞るノード。Noneは保存した全部。既定はNone。
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。
            weight (float): 今の値から保存した値へ寄せる割合。既定は1.0。
            key (bool): Trueなら、書いたアトリビュートへキーを打つ。既定はFalse。
            mirror (MirrorTable | None): 左右を入れ替えて貼るときの表。既定はNone。

        Returns:
            Report: 適用の結果。
        """
        snapshot, mapping = targets.prepare(self.load(), nodes=nodes, namespaceMap=namespaceMap, mirror=mirror)
        return snapshot.apply(weight=weight, key=key, **mapping)

    def blend(self, *, nodes=None, namespaceMap=None, mirror=None):
        """割合を変えながら試すための用意を返す。

        Args:
            nodes (Iterable[Node | str] | None): 貼る先を絞るノード。既定はNone。
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。
            mirror (MirrorTable | None): 左右を入れ替えて貼るときの表。既定はNone。

        Returns:
            PoseBlend: 今の値を覚えた、書き込みの用意。
        """
        snapshot, mapping = targets.prepare(self.load(), nodes=nodes, namespaceMap=namespaceMap, mirror=mirror)
        return snapshot.blend(**mapping)

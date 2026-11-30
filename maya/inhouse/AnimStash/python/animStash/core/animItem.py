"""アニメーションの項目(``.anim``)。"""

from . import targets
from .item import Item
from .snapshot import AnimationSnapshot


class AnimItem(Item):
    """アニメカーブ(とアニメーションレイヤー)を保存した項目。

    Examples:
        >>> item = AnimItem.create(folder, "walk", mlib.ls(selection=True), time=(1, 24))
        >>> item.apply(mode="insert", timeOffset=100)
    """

    KIND = "anim"
    SUFFIX = ".anim"

    @classmethod
    def create(cls, folder, name, nodes, *, time=None, tags=(), description="", thumbnail=None, sequence=None, overwrite=False):
        """ノードのアニメーションを保存して、項目を作る。

        Args:
            folder (str | Path): 項目を置くフォルダー。
            name (str): 項目の名前。
            nodes (Iterable[Node | str]): 保存するノード。
            time (tuple[float, float] | None): 保存する範囲(開始, 終了)。Noneはすべてのキー。既定はNone。
            tags (Iterable[str]): タグ。
            description (str): 説明。
            thumbnail (str | Path | None): サムネイルの画像。既定はNone。
            sequence (Iterable[str | Path] | None): 連番の画像。既定はNone。
            overwrite (bool): Trueなら、同じ名前の項目を置き換える。既定はFalse。

        Returns:
            AnimItem: 作った項目。

        Raises:
            FileExistsError: 同じ名前の項目があり、overwriteがFalseの場合。
            ValueError: 保存するアニメカーブが無い場合。
        """
        snapshot = AnimationSnapshot.capture(nodes, time=time)
        count = len(snapshot.names())
        if not count:
            raise ValueError("No animation curves to save.")
        meta = {"count": count, "timeRange": None if time is None else [float(time[0]), float(time[1])]}
        return cls._store(folder, name, snapshot.save, meta, tags=tags, description=description, thumbnail=thumbnail, sequence=sequence, overwrite=overwrite)

    def load(self):
        """保存したデータを読む。

        Returns:
            AnimationSnapshot: 保存したアニメーション。
        """
        return AnimationSnapshot.load(self.dataPath)

    def apply(self, *, nodes=None, namespaceMap=None, mode="replace", timeOffset=0, timing="frame", createLayers=True, mirror=None):
        """アニメーションを貼る。1回のUndoにまとめる。

        Args:
            nodes (Iterable[Node | str] | None): 貼る先を絞るノード。Noneは保存した全部。既定はNone。
            namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。
            mode (str): すでにあるキーの扱い(``"replace"``・``"insert"``・``"merge"``)。既定は ``"replace"``。
            timeOffset (float): キーの時刻へ足す量(フレーム)。既定は0。
            timing (str): 保存したときとfpsが違うときの扱い(``"frame"``・``"sec"``)。既定は ``"frame"``。
            createLayers (bool): Trueなら、見つからないアニメーションレイヤーを作る。既定はTrue。
            mirror (MirrorTable | None): 左右を入れ替えて貼るときの表。既定はNone。

        Returns:
            Report: 適用の結果。
        """
        snapshot, mapping = targets.prepare(self.load(), nodes=nodes, namespaceMap=namespaceMap, mirror=mirror)
        return snapshot.apply(mode=mode, timeOffset=timeOffset, timing=timing, createLayers=createLayers, **mapping)

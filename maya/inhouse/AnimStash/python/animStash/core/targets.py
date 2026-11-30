"""貼る先の決め方(選んだノード・名前空間の置き換え・左右の入れ替え)。"""

import mlib


def selectedNodes():
    """今選んでいるノードを返す。

    Returns:
        list[Node]: 選んでいるノード(コンポーネントは含めない)。
    """
    return list(mlib.ls(selection=True, objectsOnly=True))


def namespaceOf(name):
    """名前の名前空間を返す。

    Args:
        name (str): ノードの名前(完全パスでもよい)。

    Returns:
        str: 名前空間(ルートは空の文字列)。
    """
    return name.rpartition("|")[2].rpartition(":")[0]


def guessNamespaceMap(names, nodes):
    """保存した名前の名前空間を、貼る先のノードの名前空間へ対応づける。

    保存した名前と貼る先のどちらも名前空間が1種類のときだけ対応づける。同じ名前空間なら何もしない。

    Args:
        names (Iterable[str]): 保存してあるノードの名前。
        nodes (Iterable[Node]): 貼る先のノード。

    Returns:
        dict[str, str] | None: 名前空間の対応。対応づけないときはNone。
    """
    saved = {namespaceOf(name) for name in names}
    current = {namespaceOf(node.getName()) for node in nodes}
    if len(saved) != 1 or len(current) != 1:
        return None
    source, target = saved.pop(), current.pop()
    return None if source == target else {source: target}


def prepare(snapshot, *, nodes=None, namespaceMap=None, mirror=None):
    """貼る前のデータと、名前の対応づけの指定を用意する。

    Args:
        snapshot (PoseSnapshot | AnimationSnapshot): 保存したデータ。
        nodes (Iterable[Node | str] | None): 貼る先を絞るノード。Noneは絞らない。既定はNone。
        namespaceMap (dict[str, str] | None): 名前空間の対応。既定はNone。
        mirror (MirrorTable | None): 左右を入れ替えて貼るときの表。既定はNone。

    Returns:
        tuple[Snapshot, dict]: (貼るデータ, ``apply`` へ渡す名前の対応づけの指定)。
    """
    mapping = {"nameMap": None, "replace": None, "namespaceMap": namespaceMap}
    if mirror is not None:
        snapshot, mapping["nameMap"] = snapshot.mirrored(mirror)
    if nodes is not None:
        snapshot = snapshot.restricted(nodes, **mapping)
    return snapshot, mapping

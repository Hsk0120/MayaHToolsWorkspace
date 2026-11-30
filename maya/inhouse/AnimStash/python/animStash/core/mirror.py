"""左右の名前の決まりと、左右を入れ替えるときに符号を反転するアトリビュートの表。

Mayaのシーンには触れず、名前の文字列だけを扱う。ポーズ・アニメーションの左右の入れ替えは、
この表を :meth:`PoseSnapshot.mirrored`・:meth:`AnimationSnapshot.mirrored` へ渡して行う。
"""

import re

#: 既定で試す左右の名前の組(左, 右)。
DEFAULT_PAIRS = (("L_", "R_"), ("_L", "_R"), ("Left", "Right"), ("left", "right"), ("lf", "rt"), ("_l", "_r"), ("l_", "r_"))

#: 既定で符号を反転するアトリビュート(左右のコントロール)。
DEFAULT_SIDE = ("translateX",)

#: 既定で符号を反転するアトリビュート(中心のコントロール)。
DEFAULT_CENTER = ("translateX", "rotateY", "rotateZ")


class MirrorTable:
    """左右の名前の組と、反転するアトリビュートの決まりを持つ。

    左右のコントロール(反対側の名前を作れるもの)は ``side``、中心のコントロール(作れないもの)は ``center`` の
    アトリビュートの符号を反転する。``nodes`` にノードの名前(名前空間を除く)を書くと、そのノードだけ別の指定にできる。

    Examples:
        >>> table = MirrorTable()
        >>> table.oppositeName("chr:L_arm_ctrl")
        'chr:R_arm_ctrl'
        >>> table.invertedAttributes("spine_ctrl")
        ('translateX', 'rotateY', 'rotateZ')
    """

    def __init__(self, pairs=DEFAULT_PAIRS, *, side=DEFAULT_SIDE, center=DEFAULT_CENTER, nodes=None):
        """決まりを持たせる。

        Args:
            pairs (Iterable[tuple[str, str]]): 左右の名前の組(左, 右)。先に書いた組から試す。
            side (Iterable[str]): 左右のコントロールで反転するアトリビュートのロング名。
            center (Iterable[str]): 中心のコントロールで反転するアトリビュートのロング名。
            nodes (dict[str, Iterable[str]] | None): ノードごとの指定(名前空間を除いた名前: アトリビュート)。既定はNone。

        Raises:
            TypeError: 型が合わない場合。
            ValueError: 左右の名前の組に、空の文字列か同じ文字列の組がある場合。
        """
        self._pairs = tuple(_require_pair(pair) for pair in pairs)
        self._side = _require_names(side, "side")
        self._center = _require_names(center, "center")
        if nodes is not None and not isinstance(nodes, dict):
            raise TypeError("nodes must be a dict or None.")
        self._nodes = {str(name): _require_names(attrs, "nodes") for name, attrs in (nodes or {}).items()}

    def __repr__(self):
        return f"MirrorTable(pairs={len(self._pairs)}, side={self._side}, center={self._center}, nodes={len(self._nodes)})"

    @property
    def pairs(self):
        """tuple[tuple[str, str], ...]: 左右の名前の組。"""
        return self._pairs

    @property
    def side(self):
        """tuple[str, ...]: 左右のコントロールで反転するアトリビュート。"""
        return self._side

    @property
    def center(self):
        """tuple[str, ...]: 中心のコントロールで反転するアトリビュート。"""
        return self._center

    @property
    def nodes(self):
        """dict[str, tuple[str, ...]]: ノードごとの指定。"""
        return dict(self._nodes)

    @classmethod
    def fromData(cls, data):
        """ファイルの辞書から作る。

        Args:
            data (dict): :meth:`toData` の形の辞書。

        Returns:
            MirrorTable: 新しいインスタンス。

        Raises:
            ValueError: 辞書の形が正しくない場合。
        """
        if not isinstance(data, dict) or not isinstance(data.get("pairs"), list):
            raise ValueError("Mirror table data requires a 'pairs' list.")
        try:
            return cls(data["pairs"], side=data.get("side", DEFAULT_SIDE), center=data.get("center", DEFAULT_CENTER), nodes=data.get("nodes"))
        except TypeError as error:
            raise ValueError(f"Invalid mirror table data: {error}") from error

    def toData(self):
        """ファイルに書く辞書を返す。

        Returns:
            dict: ``pairs``・``side``・``center``・``nodes``。
        """
        return {
            "pairs": [list(pair) for pair in self._pairs],
            "side": list(self._side),
            "center": list(self._center),
            "nodes": {name: list(attrs) for name, attrs in sorted(self._nodes.items())},
        }

    def oppositeName(self, name):
        """名前の左右を入れ替えた名前を返す。名前空間とDAGパスはそのまま保つ。

        Args:
            name (str): ノードの名前(短い名前・名前空間つき・完全パスのどれでもよい)。

        Returns:
            str | None: 反対側の名前。左右の目印が無ければNone。
        """
        head, _, short = name.rpartition("|")
        namespace, _, base = short.rpartition(":")
        for left, right in self._pairs:
            for this, other in ((left, right), (right, left)):
                replaced = _swap(base, this, other)
                if replaced != base:
                    path = f"{head}|" if head else ""
                    prefix = f"{namespace}:" if namespace else ""
                    return f"{path}{prefix}{replaced}"
        return None

    def invertedAttributes(self, name):
        """ノードで符号を反転するアトリビュートのロング名を返す。

        Args:
            name (str): ノードの名前(名前空間つきでもよい)。

        Returns:
            tuple[str, ...]: アトリビュートのロング名。
        """
        base = name.rpartition("|")[2].rpartition(":")[2]
        if base in self._nodes:
            return self._nodes[base]
        return self._center if self.oppositeName(base) is None else self._side


def _require_pair(pair):
    """左右の名前の組を確かめて、tupleで返す。"""
    try:
        left, right = pair
    except (TypeError, ValueError):
        raise TypeError("Each pair must be a (left, right) pair of strings.") from None
    if not isinstance(left, str) or not isinstance(right, str):
        raise TypeError("Each pair must be a (left, right) pair of strings.")
    if not left or not right or left == right:
        raise ValueError(f"Left and right must be different, non-empty strings: {left}, {right}")
    return (left, right)


def _require_names(names, label):
    """アトリビュート名の並びを確かめて、tupleで返す。"""
    if isinstance(names, str):
        raise TypeError(f"{label} must be a sequence of attribute names.")
    try:
        result = tuple(names)
    except TypeError:
        raise TypeError(f"{label} must be a sequence of attribute names.") from None
    if not all(isinstance(name, str) and name for name in result):
        raise TypeError(f"{label} must contain non-empty attribute names.")
    return result


def _swap(base, this, other):
    """名前の中の左右の目印を1か所だけ入れ替える。目印が無ければ元の名前を返す。"""
    if "_" in this:
        # 前後が区切り(名前の端か、英数字以外)のときだけ目印とみなす。
        if this.startswith("_"):
            return re.sub(re.escape(this) + r"(?![A-Za-z0-9])", other, base, count=1)
        return re.sub(r"(?<![A-Za-z0-9])" + re.escape(this), other, base, count=1)
    if this[0].isupper():
        # キャメルケースの単語(armLeft・LeftArm)。直後に小文字が続くものは別の単語として扱わない。
        return re.sub(re.escape(this) + r"(?![a-z])", other, base, count=1)
    return re.sub(r"(?<![A-Za-z])" + re.escape(this) + r"(?![a-z])", other, base, count=1)

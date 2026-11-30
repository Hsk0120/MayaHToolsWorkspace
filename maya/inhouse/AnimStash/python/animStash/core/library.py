"""ライブラリ(根のフォルダー)の中のフォルダーと項目を扱う。

ライブラリはふつうのフォルダーで、その下のフォルダーが分類、拡張子つきのフォルダー(``.pose``・``.anim``・
``.set``・``.mirror``)が項目になる。削除した項目・フォルダーは、ライブラリの ``.trash`` へ移す(消さない)。
``.`` で始まるフォルダーは一覧に出さない。
"""

import datetime
import shutil
from pathlib import Path

from .animItem import AnimItem
from .item import Item, requireName
from .mirrorItem import MirrorItem
from .poseItem import PoseItem
from .setItem import SetItem

#: 項目の種類(フォルダーの拡張子: クラス)。
ITEM_CLASSES = {cls.SUFFIX: cls for cls in (PoseItem, AnimItem, SetItem, MirrorItem)}

#: 削除したものを移すフォルダーの名前。
TRASH = ".trash"


class Library:
    """ライブラリの根のフォルダー。

    Examples:
        >>> library = Library("D:/animStash/projectA")
        >>> library.createFolder("hero/face")
        >>> [item.name for item in library.search("smile", kinds=["pose"])]
    """

    def __init__(self, root):
        """根のフォルダーを指す。フォルダーが無ければ、最初に書き込むときに作る。

        Args:
            root (str | Path): 根のフォルダー。
        """
        self._root = Path(root)

    def __repr__(self):
        return f"Library({str(self._root)!r})"

    @property
    def root(self):
        """Path: 根のフォルダー。"""
        return self._root

    @property
    def name(self):
        """str: 根のフォルダーの名前。"""
        return self._root.name or str(self._root)

    def folderPath(self, folder=""):
        """ライブラリの中のフォルダーの、実際のパスを返す。

        Args:
            folder (str): 根からの相対パス(``"hero/face"``)。空は根。

        Returns:
            Path: フォルダーのパス。

        Raises:
            ValueError: 根の外を指す場合、または項目・``.`` で始まるフォルダーを含む場合。
        """
        parts = [part for part in str(folder).replace("\\", "/").split("/") if part]
        for part in parts:
            if part == ".." or part.startswith(".") or Path(part).suffix in ITEM_CLASSES:
                raise ValueError(f"Invalid folder: {folder}")
        return self._root.joinpath(*parts)

    def folders(self, parent="", *, recursive=False):
        """フォルダーの相対パスを返す。

        Args:
            parent (str): 親のフォルダー(根からの相対パス)。空は根。
            recursive (bool): Trueなら、下のフォルダーもすべて返す。既定はFalse。

        Returns:
            list[str]: 根からの相対パス(``/`` 区切り)。名前の順。
        """
        base = self.folderPath(parent)
        result = []
        if not base.is_dir():
            return result
        for child in sorted(base.iterdir(), key=lambda path: path.name.lower()):
            if not _is_folder(child):
                continue
            relative = f"{parent}/{child.name}" if parent else child.name
            result.append(relative)
            if recursive:
                result.extend(self.folders(relative, recursive=True))
        return result

    def items(self, folder="", *, recursive=False):
        """フォルダーの中の項目を返す。

        Args:
            folder (str): フォルダー(根からの相対パス)。空は根。
            recursive (bool): Trueなら、下のフォルダーの項目も返す。既定はFalse。

        Returns:
            list[Item]: 項目。名前の順。
        """
        base = self.folderPath(folder)
        result = []
        if not base.is_dir():
            return result
        for child in sorted(base.iterdir(), key=lambda path: path.name.lower()):
            if not child.is_dir():
                continue
            if child.suffix in ITEM_CLASSES:
                item = ITEM_CLASSES[child.suffix](child)
                if item.exists():
                    result.append(item)
            elif recursive and _is_folder(child):
                result.extend(self.items(f"{folder}/{child.name}" if folder else child.name, recursive=True))
        return result

    def search(self, text="", *, kinds=None, tags=None, folder=""):
        """名前・説明・タグで項目を探す(下のフォルダーも探す)。

        Args:
            text (str): 探す言葉。空白で区切ると、すべてを含む項目だけを返す。大文字と小文字は区別しない。
            kinds (Iterable[str] | None): 種類(``"pose"``・``"anim"``・``"set"``・``"mirror"``)で絞る。Noneは絞らない。既定はNone。
            tags (Iterable[str] | None): すべてのタグを持つ項目だけに絞る。Noneは絞らない。既定はNone。
            folder (str): 探し始めるフォルダー。空は根。

        Returns:
            list[Item]: 見つかった項目。
        """
        words = str(text).lower().split()
        kinds = None if kinds is None else set(kinds)
        wanted = None if tags is None else {str(tag).lower() for tag in tags}
        result = []
        for item in self.items(folder, recursive=True):
            if kinds is not None and item.kind not in kinds:
                continue
            if not words and wanted is None:
                result.append(item)
                continue
            meta = item.getMeta()
            item_tags = {str(tag).lower() for tag in meta.get("tags", ())}
            if wanted is not None and not wanted <= item_tags:
                continue
            haystack = " ".join([item.name, str(meta.get("description", "")), *item_tags]).lower()
            if all(word in haystack for word in words):
                result.append(item)
        return result

    def tags(self):
        """ライブラリの項目に付いているタグを、重なりを除いて返す。

        Returns:
            list[str]: タグ。名前の順。
        """
        found = set()
        for item in self.items(recursive=True):
            found.update(str(tag) for tag in item.getMeta().get("tags", ()))
        return sorted(found, key=str.lower)

    def folderOf(self, item):
        """項目が入っているフォルダーの相対パスを返す。

        Args:
            item (Item): 項目。

        Returns:
            str: 根からの相対パス(``/`` 区切り)。根なら空。

        Raises:
            ValueError: 項目がこのライブラリの中に無い場合。
        """
        try:
            relative = item.path.parent.resolve().relative_to(self._root.resolve())
        except ValueError:
            raise ValueError(f"Item is not in this library: {item.path}") from None
        return relative.as_posix() if relative.parts else ""

    def createFolder(self, folder):
        """フォルダーを作る(すでにあれば何もしない)。

        Args:
            folder (str): 作るフォルダー(根からの相対パス)。

        Returns:
            str: 作ったフォルダーの相対パス。

        Raises:
            ValueError: 名前が使えない場合。
        """
        parts = [requireName(part) for part in str(folder).replace("\\", "/").split("/") if part]
        if not parts:
            raise ValueError("Folder name is empty.")
        relative = "/".join(parts)
        self.folderPath(relative).mkdir(parents=True, exist_ok=True)
        return relative

    def renameFolder(self, folder, name):
        """フォルダーの名前を変える。

        Args:
            folder (str): フォルダー(根からの相対パス)。
            name (str): 新しい名前。

        Returns:
            str: 変えた後の相対パス。

        Raises:
            ValueError: 根を指す場合、または名前が使えない場合。
            FileExistsError: 同じ名前のフォルダーがある場合。
        """
        source = self.folderPath(folder)
        if source == self._root:
            raise ValueError("The library root cannot be renamed.")
        parent = str(folder).replace("\\", "/").strip("/").rpartition("/")[0]
        relative = f"{parent}/{requireName(name)}" if parent else requireName(name)
        destination = self.folderPath(relative)
        if destination.exists():
            raise FileExistsError(f"Folder already exists: {destination}")
        shutil.move(str(source), str(destination))
        return relative

    def rename(self, item, name):
        """項目の名前を変える。

        Args:
            item (Item): 項目。
            name (str): 新しい名前。

        Returns:
            Item: 名前を変えた項目。

        Raises:
            ValueError: 名前が使えない場合。
            FileExistsError: 同じ名前の項目がある場合。
        """
        destination = item.path.with_name(f"{requireName(name)}{item.SUFFIX}")
        if destination.exists():
            raise FileExistsError(f"Item already exists: {destination}")
        shutil.move(str(item.path), str(destination))
        return type(item)(destination)

    def move(self, item, folder):
        """項目を別のフォルダーへ移す。

        Args:
            item (Item): 項目。
            folder (str): 移す先のフォルダー(根からの相対パス)。

        Returns:
            Item: 移した項目。

        Raises:
            FileExistsError: 移す先に同じ名前の項目がある場合。
        """
        target = self.folderPath(folder)
        destination = target / item.path.name
        if destination.exists():
            raise FileExistsError(f"Item already exists: {destination}")
        target.mkdir(parents=True, exist_ok=True)
        shutil.move(str(item.path), str(destination))
        return type(item)(destination)

    def delete(self, target):
        """項目かフォルダーを、ライブラリの ``.trash`` へ移す。

        Args:
            target (Item | str): 項目、またはフォルダーの相対パス。

        Returns:
            Path: 移した先のパス。

        Raises:
            ValueError: 根を指す場合。
            FileNotFoundError: 対象が無い場合。
        """
        source = target.path if isinstance(target, Item) else self.folderPath(target)
        if source == self._root:
            raise ValueError("The library root cannot be deleted.")
        if not source.exists():
            raise FileNotFoundError(str(source))
        trash = self._root / TRASH
        trash.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        destination = trash / f"{stamp}-{source.name}"
        shutil.move(str(source), str(destination))
        return destination


def openItem(path):
    """フォルダーの拡張子から、種類に合う項目を作る。

    Args:
        path (str | Path): 項目のフォルダー。

    Returns:
        Item: 項目。

    Raises:
        ValueError: 項目の拡張子でない場合。
    """
    path = Path(path)
    if path.suffix not in ITEM_CLASSES:
        raise ValueError(f"Not an item folder: {path.name}")
    return ITEM_CLASSES[path.suffix](path)


def _is_folder(path):
    """一覧に出すフォルダー(項目でなく、``.`` で始まらないフォルダー)かを返す。"""
    return path.is_dir() and not path.name.startswith(".") and path.suffix not in ITEM_CLASSES

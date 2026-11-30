"""ライブラリの項目(フォルダー1つ = 項目1つ)の基底クラス。

項目のフォルダーには ``data.json`` (中身)・``meta.json`` (説明)・``thumbnail.jpg`` (1枚の画像)・
``sequence/0001.jpg`` … (連番の画像。アニメーションだけ)を置く。フォルダーの拡張子で種類を見分ける
(``.pose``・``.anim``・``.set``・``.mirror``)。
"""

import datetime
import getpass
import json
import os
import shutil
import uuid
from pathlib import Path

import maya.cmds as cmds

#: meta.json の版。
META_VERSION = 1

#: 名前に使えない文字。
_FORBIDDEN = '<>:"/\\|?*'


class Item:
    """ライブラリの項目。それぞれの種類が ``KIND``・``SUFFIX`` と ``create`` を書く。"""

    #: 種類の名前(``"pose"`` など)。
    KIND = None

    #: フォルダーの拡張子(``".pose"`` など)。
    SUFFIX = None

    def __init__(self, path):
        """項目のフォルダーを指す。フォルダーの中身は、使うときに読む。

        Args:
            path (str | Path): 項目のフォルダー。

        Raises:
            ValueError: フォルダーの拡張子が種類と合わない場合。
        """
        self._path = Path(path)
        if self._path.suffix != self.SUFFIX:
            raise ValueError(f"{type(self).__name__} requires a '{self.SUFFIX}' folder: {self._path.name}")

    def __repr__(self):
        return f"{type(self).__name__}({str(self._path)!r})"

    def __eq__(self, other):
        return isinstance(other, Item) and self._path == other._path

    def __hash__(self):
        return hash(self._path)

    @property
    def path(self):
        """Path: 項目のフォルダー。"""
        return self._path

    @property
    def name(self):
        """str: 項目の名前(拡張子なし)。"""
        return self._path.stem

    @property
    def kind(self):
        """str: 種類の名前。"""
        return self.KIND

    @property
    def dataPath(self):
        """Path: ``data.json`` のパス。"""
        return self._path / "data.json"

    @property
    def metaPath(self):
        """Path: ``meta.json`` のパス。"""
        return self._path / "meta.json"

    @property
    def thumbnailPath(self):
        """Path | None: サムネイルのパス。無ければNone。"""
        path = self._path / "thumbnail.jpg"
        return path if path.is_file() else None

    def sequencePaths(self):
        """連番の画像のパスを、番号の順に返す。

        Returns:
            list[Path]: 画像のパス。連番が無ければ空。
        """
        folder = self._path / "sequence"
        return sorted(folder.glob("*.jpg")) if folder.is_dir() else []

    def exists(self):
        """項目のフォルダーと ``data.json`` があるかを返す。

        Returns:
            bool: あればTrue。
        """
        return self.dataPath.is_file()

    def getMeta(self):
        """``meta.json`` の内容を返す。

        Returns:
            dict: 説明の辞書。ファイルが無いか読めなければ空の辞書。
        """
        try:
            data = json.loads(self.metaPath.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def setMeta(self, *, tags=None, description=None):
        """タグと説明を書き換える。

        Args:
            tags (Iterable[str] | None): 新しいタグ。Noneは変えない。既定はNone。
            description (str | None): 新しい説明。Noneは変えない。既定はNone。
        """
        meta = self.getMeta()
        if tags is not None:
            meta["tags"] = _tags(tags)
        if description is not None:
            meta["description"] = str(description)
        _write_json(self.metaPath, meta)

    def setThumbnail(self, image):
        """サムネイルを入れ替える。

        Args:
            image (str | Path): 新しい画像(jpg)のパス。
        """
        shutil.copyfile(str(image), str(self._path / "thumbnail.jpg"))

    def readData(self):
        """``data.json`` を辞書で返す。

        Returns:
            dict: 中身。

        Raises:
            ValueError: ファイルが読めないか、JSONの辞書でない場合。
        """
        try:
            data = json.loads(self.dataPath.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise ValueError(f"Cannot read {self.dataPath}: {error}") from error
        if not isinstance(data, dict):
            raise ValueError(f"Invalid item data: {self.dataPath}")
        return data

    @classmethod
    def _store(cls, folder, name, write, meta, *, tags=(), description="", thumbnail=None, sequence=None, overwrite=False):
        """項目を一時のフォルダーへ書いてから入れ替える(途中で失敗しても、壊れた項目を残さない)。

        Args:
            folder (str | Path): 項目を置くフォルダー。
            name (str): 項目の名前。
            write (Callable[[Path], None]): ``data.json`` のパスを受け取って書く関数。
            meta (dict): 種類ごとの説明(対象の数・範囲など)。
            tags (Iterable[str]): タグ。
            description (str): 説明。
            thumbnail (str | Path | None): サムネイルの画像。既定はNone。
            sequence (Iterable[str | Path] | None): 連番の画像。既定はNone。
            overwrite (bool): Trueなら、同じ名前の項目を置き換える。既定はFalse。

        Returns:
            Item: 作った項目。

        Raises:
            ValueError: 名前が使えない場合。
            FileExistsError: 同じ名前の項目があり、overwriteがFalseの場合。
        """
        name = requireName(name)
        folder = Path(folder)
        destination = folder / f"{name}{cls.SUFFIX}"
        if destination.exists() and not overwrite:
            raise FileExistsError(f"Item already exists: {destination}")
        folder.mkdir(parents=True, exist_ok=True)
        temporary = folder / f".tmp-{uuid.uuid4().hex}"
        temporary.mkdir()
        try:
            write(temporary / "data.json")
            info = {
                "kind": cls.KIND,
                "version": META_VERSION,
                "author": getpass.getuser(),
                "created": datetime.datetime.now().replace(microsecond=0).isoformat(),
                "mayaVersion": cmds.about(version=True),
                "scene": cmds.file(query=True, sceneName=True) or "",
                "tags": _tags(tags),
                "description": str(description),
            }
            info.update(meta)
            _write_json(temporary / "meta.json", info)
            if thumbnail is not None:
                shutil.copyfile(str(thumbnail), str(temporary / "thumbnail.jpg"))
            images = list(sequence or ())
            if images:
                (temporary / "sequence").mkdir()
                for index, image in enumerate(images, 1):
                    shutil.copyfile(str(image), str(temporary / "sequence" / f"{index:04d}.jpg"))
            old = None
            if destination.exists():
                old = folder / f".tmp-{uuid.uuid4().hex}"
                os.rename(str(destination), str(old))
            try:
                os.rename(str(temporary), str(destination))
            except OSError:
                if old is not None:
                    os.rename(str(old), str(destination))
                raise
            if old is not None:
                shutil.rmtree(str(old), ignore_errors=True)
        except BaseException:
            shutil.rmtree(str(temporary), ignore_errors=True)
            raise
        return cls(destination)


def requireName(name):
    """項目・フォルダーの名前を確かめて返す。

    Args:
        name (str): 名前。

    Returns:
        str: 前後の空白を除いた名前。

    Raises:
        TypeError: 文字列でない場合。
        ValueError: 空・``.`` で始まる・ファイル名に使えない文字を含む場合。
    """
    if not isinstance(name, str):
        raise TypeError("name must be a string.")
    name = name.strip()
    if not name or name.startswith(".") or name.endswith(".") or any(character in _FORBIDDEN for character in name):
        raise ValueError(f"Invalid name: {name}")
    return name


def _tags(tags):
    """タグの並びを、空と重なりを除いたlistにする。"""
    if isinstance(tags, str):
        tags = tags.replace(",", " ").split()
    result = []
    for tag in tags:
        tag = str(tag).strip()
        if tag and tag not in result:
            result.append(tag)
    return result


def _write_json(path, data):
    """辞書をUTF-8のJSONで書く。"""
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

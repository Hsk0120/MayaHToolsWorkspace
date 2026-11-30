"""登録したライブラリ(根のフォルダー)の一覧と、今使っているライブラリを覚える。

Mayaのプリファレンス(optionVar)へ保存する。mlibはoptionVarを扱わないので、``maya.cmds`` を使う。
"""

import json
import os

import maya.cmds as cmds

#: 登録したライブラリの一覧(JSONのlist)を入れるoptionVar。
LIBRARIES = "animStashLibraries"

#: 今使っているライブラリを入れるoptionVar。
CURRENT = "animStashCurrentLibrary"


def libraries():
    """登録したライブラリのフォルダーを返す。

    Returns:
        list[str]: 根のフォルダーのパス(登録した順)。
    """
    if not cmds.optionVar(exists=LIBRARIES):
        return []
    try:
        value = json.loads(cmds.optionVar(query=LIBRARIES))
    except ValueError:
        return []
    return [str(path) for path in value] if isinstance(value, list) else []


def addLibrary(path):
    """ライブラリを登録して、今使うライブラリにする(登録済みなら、今使うライブラリにするだけ)。

    Args:
        path (str | Path): 根のフォルダー。

    Returns:
        str: 登録したパス。
    """
    path = _normalize(path)
    paths = libraries()
    if path not in paths:
        paths.append(path)
        cmds.optionVar(stringValue=(LIBRARIES, json.dumps(paths)))
    setCurrentLibrary(path)
    return path


def removeLibrary(path):
    """ライブラリの登録を外す(フォルダーは消さない)。

    Args:
        path (str | Path): 根のフォルダー。
    """
    path = _normalize(path)
    paths = [item for item in libraries() if item != path]
    cmds.optionVar(stringValue=(LIBRARIES, json.dumps(paths)))
    if currentLibrary() == path:
        if paths:
            setCurrentLibrary(paths[0])
        else:
            cmds.optionVar(remove=CURRENT)


def currentLibrary():
    """今使っているライブラリのフォルダーを返す。

    Returns:
        str | None: 根のフォルダー。登録が無ければNone。
    """
    paths = libraries()
    if cmds.optionVar(exists=CURRENT):
        current = cmds.optionVar(query=CURRENT)
        if current in paths:
            return current
    return paths[0] if paths else None


def setCurrentLibrary(path):
    """今使うライブラリを変える。

    Args:
        path (str | Path): 登録してある根のフォルダー。

    Raises:
        ValueError: 登録していないフォルダーの場合。
    """
    path = _normalize(path)
    if path not in libraries():
        raise ValueError(f"Library is not registered: {path}")
    cmds.optionVar(stringValue=(CURRENT, path))


def _normalize(path):
    """パスを、区切りを ``/`` にそろえた絶対パスにする。"""
    return os.path.abspath(str(path)).replace("\\", "/")

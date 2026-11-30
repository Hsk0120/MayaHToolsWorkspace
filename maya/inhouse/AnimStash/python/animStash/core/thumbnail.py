"""サムネイル(1枚・連番)を、ビューポートのプレイブラストで撮る。

画像はjpgで、指定したフォルダーへ書く。選択のハイライトやHUDは写さない。
ビューポートが無い環境(mayapyなど)では撮れないことがあり、そのときはRuntimeErrorにする。
"""

import shutil
import uuid
from pathlib import Path

import maya.cmds as cmds
from mlib.common import Time

#: 既定の画像の大きさ(幅, 高さ)。
DEFAULT_SIZE = (256, 256)

#: 連番の最大の枚数(長い範囲は、この枚数に収まるように間を空ける)。
MAX_SEQUENCE = 60


def capture(path, *, frame=None, size=DEFAULT_SIZE):
    """1枚のサムネイルを撮る。

    Args:
        path (str | Path): 書き出す画像(jpg)のパス。
        frame (float | None): 撮るフレーム。Noneは現在の時刻。既定はNone。
        size (tuple[int, int]): 画像の大きさ(幅, 高さ)。

    Returns:
        Path: 書き出した画像のパス。

    Raises:
        RuntimeError: 撮れなかった場合。
    """
    path = Path(path)
    frame = Time.getCurrent() if frame is None else frame
    images = _playblast(path.parent, [frame], size)
    if not images:
        raise RuntimeError("Could not capture a thumbnail.")
    if images[0] != path:
        shutil.move(str(images[0]), str(path))
    return path


def captureSequence(folder, time, *, size=DEFAULT_SIZE, maximum=MAX_SEQUENCE):
    """範囲の連番を撮る。

    Args:
        folder (str | Path): 書き出すフォルダー。
        time (tuple[float, float]): 範囲(開始, 終了)。
        size (tuple[int, int]): 画像の大きさ(幅, 高さ)。
        maximum (int): 最大の枚数。範囲が長いときは、この枚数に収まるように間を空ける。

    Returns:
        list[Path]: 書き出した画像のパス(時刻の順)。

    Raises:
        ValueError: 範囲の終了が開始より前の場合、またはmaximumが1未満の場合。
        RuntimeError: 撮れなかった場合。
    """
    images = _playblast(Path(folder), sequenceFrames(time, maximum), size)
    if not images:
        raise RuntimeError("Could not capture a thumbnail sequence.")
    return images


def sequenceFrames(time, maximum=MAX_SEQUENCE):
    """連番で撮るフレームを返す。

    Args:
        time (tuple[float, float]): 範囲(開始, 終了)。
        maximum (int): 最大の枚数。

    Returns:
        list[int]: 撮るフレーム(開始から、同じ間隔で)。

    Raises:
        ValueError: 範囲の終了が開始より前の場合、またはmaximumが1未満の場合。
    """
    start, end = int(round(time[0])), int(round(time[1]))
    if end < start:
        raise ValueError(f"The end of the range is before the start: {start}, {end}")
    if maximum < 1:
        raise ValueError("maximum must be 1 or more.")
    count = end - start + 1
    step = 1 if count <= maximum else -(-count // maximum)
    return list(range(start, end + 1, step))


def _playblast(folder, frames, size):
    """フレームごとの画像を書き出して、時刻の順のパスを返す。"""
    folder.mkdir(parents=True, exist_ok=True)
    prefix = f"blast-{uuid.uuid4().hex}"
    selection = cmds.ls(selection=True, long=True) or []
    current = Time.getCurrent()
    try:
        # 選択のハイライトが写らないように、撮る間だけ選択を外す。
        cmds.select(clear=True)
        try:
            cmds.playblast(
                frame=[float(frame) for frame in frames],
                format="image",
                compression="jpg",
                filename=str(folder / prefix),
                framePadding=4,
                widthHeight=[int(size[0]), int(size[1])],
                percent=100,
                quality=90,
                viewer=False,
                showOrnaments=False,
                offScreen=True,
                forceOverwrite=True,
            )
        except RuntimeError as error:
            raise RuntimeError(f"Playblast failed: {error}") from error
    finally:
        Time.setCurrent(current)
        if selection:
            cmds.select(selection, replace=True)
    return sorted(folder.glob(f"{prefix}.*.jpg"))

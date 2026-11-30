"""AnimStash: ポーズ・アニメーション・選択セット・ミラーの表を、フォルダーのライブラリへ保存して使い回す。

処理は :mod:`animStash.core` (mlibを使い、Qtを使わない)、画面は :mod:`animStash.ui` (PySide)に分ける。
"""

#: パッケージの版番号。
__version__ = "1.0.0"


def show():
    """窓を表示する。

    Returns:
        str: workspaceControlの名前。
    """
    # 画面はMaya GUIだけで使うため、処理だけを使う場合にQtを読み込まないよう呼出し時に読み込む。
    from .ui import window

    return window.show()


def toggle():
    """窓の表示・非表示を切り替える。

    Returns:
        bool: 表示したらTrue。
    """
    # showと同じ理由で、画面は呼出し時に読み込む。
    from .ui import window

    return window.toggle()

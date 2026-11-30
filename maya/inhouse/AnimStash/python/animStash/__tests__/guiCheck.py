"""使い捨てのMaya GUIでAnimStashの窓を開き、保存・一覧・適用・サムネイルの撮影を確かめて画像を残す。

mlibの ``runGui.run_version`` のsuiteとして実行する(作業中のMaya GUIでは実行しない)::

    python maya\\inhouse\\AnimStash\\python\\animStash\\__tests__\\run_gui.py --versions 2027
"""

import json
import os
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
PYTHON = os.path.dirname(os.path.dirname(HERE))


def main(output_dir=None, finished=None):
    """窓を開いて確かめ、結果を ``result.json`` へ書いてfinishedを呼ぶ。

    Args:
        output_dir (str | Path | None): 結果と画像の保存先。
        finished (Callable | None): 結果の辞書を受け取る終了処理。
    """
    import maya.cmds as cmds
    import maya.utils

    output = Path(output_dir or os.path.join(HERE, "_output"))
    output.mkdir(parents=True, exist_ok=True)
    result = {"status": "error", "checks": {}, "screenshots": []}
    work = Path(tempfile.mkdtemp(prefix="animStashGui-", dir=str(output)))

    def finish():
        (output / "result.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
        shutil.rmtree(str(work), ignore_errors=True)
        if finished is not None:
            finished(result)

    def check():
        checks = result["checks"]
        try:
            import mlib
            from animStash.core import settings
            from animStash.core.library import Library
            from animStash.core.mirror import MirrorTable
            from animStash.core.mirrorItem import MirrorItem
            from animStash.ui import window
            from animStash.ui.qt import QtCore, QtWidgets
            from animStash.ui.saveDialog import SaveDialog

            def settle():
                for _ in range(3):
                    cmds.flushIdleQueue()
                    QtWidgets.QApplication.processEvents()

            # 画像に実際の利用者名が写らないように、作った人の名前を決まった名前にする。
            os.environ["LOGNAME"] = "artist"
            saved = {name: cmds.optionVar(query=name) for name in (settings.LIBRARIES, settings.CURRENT) if cmds.optionVar(exists=name)}
            settings.addLibrary(str(work / "lib"))
            widget = window._window["widget"]
            widget.reloadLibraries()
            settle()
            checks["control_exists"] = bool(cmds.workspaceControl(window.CONTROL, exists=True))
            checks["library_listed"] = widget.libraries.count() >= 1 and widget._library is not None

            left = mlib.createNode("transform", name="L_arm_ctrl")
            right = mlib.createNode("transform", name="R_arm_ctrl")
            cube = cmds.polyCube(name="shape_geo")[0]
            cmds.parent(cube, str(left))
            cmds.setKeyframe(str(left), attribute="translateX", time=1, value=0.0)
            cmds.setKeyframe(str(left), attribute="translateX", time=8, value=4.0)
            cmds.playbackOptions(minTime=1, maxTime=8)
            cmds.currentTime(8)
            cmds.viewFit(all=True)
            cmds.select([str(left), str(right)], replace=True)

            # 保存の画面: 開いたときにサムネイルを撮り、名前を入れて保存する。
            library = widget._library
            library.createFolder("body")
            widget.browser.refresh("body")
            for kind, name in (("pose", "reach"), ("anim", "move"), ("set", "arms")):
                dialog = SaveDialog(library, "body", kind, widget)
                dialog.name.setText(name)
                dialog.tags.setText("gui test")
                checks[f"{kind}_thumbnail_captured"] = dialog._thumbnail is not None
                dialog._save()
                checks[f"{kind}_saved"] = dialog.item is not None and dialog.item.exists()
                dialog.close()
            dialog = SaveDialog(library, "", "mirror", widget)
            dialog.name.setText("biped")
            dialog._save()
            checks["mirror_saved"] = isinstance(dialog.item, MirrorItem) and dialog.item.load().toData() == MirrorTable().toData()
            dialog.close()
            widget.browser.refresh("body")
            settle()
            items = {item.name: item for item in library.items("body")}
            checks["grid_count"] = widget.browser.grid.count()
            checks["thumbnail_file"] = items["reach"].thumbnailPath is not None
            checks["sequence_files"] = len(items["move"].sequencePaths())
            checks["no_capture_leftovers"] = not any((library.root / ".capture").glob("*"))

            # 検索と種類の絞り込み。
            widget.search.setText("reach")
            settle()
            checks["search_count"] = widget.browser.grid.count()
            widget.search.setText("")
            widget.kind.setCurrentIndex(widget.kind.findData("anim"))
            settle()
            checks["kind_count"] = widget.browser.grid.count()
            widget.kind.setCurrentIndex(0)
            settle()

            # ポーズ: ブレンドのスライダーとApply。
            widget.browser.refreshItems(items["reach"])
            settle()
            preview = widget.preview
            checks["preview_title"] = preview.title.text()
            widget.status.setText("")
            settle()
            widget.grab().save(str(output / "animStash_pose.png"))
            result["screenshots"].append(str(output / "animStash_pose.png"))
            cmds.cutKey(str(left), attribute="translateX")
            left.getPlug("translateX").set(0.0)
            preview.blendSlider.setSliderDown(True)
            preview._blend_start()
            preview.blendSlider.setValue(50)
            preview._blend_end()
            preview.blendSlider.setSliderDown(False)
            checks["blend_half"] = round(left.getPlug("translateX").get(), 3)
            cmds.undo()
            checks["blend_undo"] = round(left.getPlug("translateX").get(), 3)
            preview.blendSlider.setValue(100)
            preview.mirror.setChecked(True)
            preview._apply_pose()
            checks["mirror_right"] = round(right.getPlug("translateX").get(), 3)
            preview.mirror.setChecked(False)

            # アニメーション: 現在の時刻から貼る。
            widget.browser.refreshItems(items["move"])
            settle()
            cmds.currentTime(20)
            preview._apply_anim()
            checks["anim_times"] = cmds.keyframe(f"{left}.translateX", query=True, timeChange=True)

            # 選択セット。
            cmds.select(clear=True)
            widget.browser.refreshItems(items["arms"])
            settle()
            preview._select("replace")
            checks["set_selected"] = len(cmds.ls(selection=True))
            checks["status"] = widget.status.text()

            widget.grab().save(str(output / "animStash.png"))
            result["screenshots"].append(str(output / "animStash.png"))
            window.toggle()
            checks["toggle_hides"] = not cmds.workspaceControl(window.CONTROL, exists=True)
            for name in (settings.LIBRARIES, settings.CURRENT):
                cmds.optionVar(remove=name)
                if name in saved:
                    cmds.optionVar(stringValue=(name, saved[name]))

            expected = {
                "control_exists": True,
                "library_listed": True,
                "pose_thumbnail_captured": True,
                "anim_thumbnail_captured": True,
                "set_thumbnail_captured": True,
                "pose_saved": True,
                "anim_saved": True,
                "set_saved": True,
                "mirror_saved": True,
                "grid_count": 3,
                "thumbnail_file": True,
                "sequence_files": 8,
                "no_capture_leftovers": True,
                "search_count": 1,
                "kind_count": 1,
                "preview_title": "reach",
                "blend_half": 2.0,
                "blend_undo": 0.0,
                "mirror_right": -4.0,
                "anim_times": [20.0, 27.0],
                "set_selected": 2,
                "toggle_hides": True,
            }
            failed = [name for name, value in expected.items() if checks.get(name) != value]
            result["failed"] = failed
            result["status"] = "passed" if not failed else "failed"
            del QtCore
        except Exception:
            result["error"] = traceback.format_exc()
        finish()

    try:
        if PYTHON not in sys.path:
            sys.path.insert(0, PYTHON)
        import animStash

        animStash.show()
        maya.utils.executeDeferred(lambda: cmds.evalDeferred(check, lowestPriority=True))
    except Exception:
        result["error"] = traceback.format_exc()
        finish()


if __name__ == "__main__":
    main()

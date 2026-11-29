"""MacPhersonStrutのサスペンション(ロワアーム・ストラット・ナックル)を専用Maya GUIで録画する検証デモ。

新規シーンを作るため、作業中のMayaへは送らない。専用GUIで ``main()`` を実行するか、
``python tools/demo_macpherson_strut.py --launch`` で使い捨ての隔離GUIを起動して録画する。
"""

import argparse
import json
import math
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARM = 4.0
TOP_Y = 6.0
BUMP = 1.5
DROOP = 2.0
REST = -0.8
FRAMES = 456
# (フレーム, travel, strutTopX, その区間の段階名)。区間の間は線形に補間する。
KEYS = [
    (0, REST, 3.0, "1 RIDE HEIGHT: travel = restTravel = -0.8, camber = 0"),
    (24, REST, 3.0, "2 BUMP: THE ARM SWINGS UP, THE STRUT SHORTENS, THE KNUCKLE TILTS WITH THE STRUT"),
    (72, 1.5, 3.0, "3 REBOUND: THE STRUT EXTENDS"),
    (120, -2.0, 3.0, "4 BACK TO THE RIDE HEIGHT"),
    (156, REST, 3.0, "5 PAST THE BUMP LIMIT (1.5): STOPS, POSITIVE EXCESS"),
    (204, 2.6, 3.0, "6 BACK INSIDE THE RANGE"),
    (240, 1.0, 3.0, "7 PAST THE DROOP LIMIT (-2.0): STOPS, NEGATIVE EXCESS"),
    (288, -3.2, 3.0, "8 BACK TO THE RIDE HEIGHT"),
    (324, REST, 3.0, "9 MOVE THE TOP MOUNT INBOARD (strutTopX 3 -> 1.5), THEN BUMP: MORE CAMBER CHANGE"),
    (360, REST, 1.5, "9 MOVE THE TOP MOUNT INBOARD (strutTopX 3 -> 1.5), THEN BUMP: MORE CAMBER CHANGE"),
    (396, 1.5, 1.5, "10 BACK TO THE FIRST STATE"),
    (444, REST, 3.0, "11 RIDE HEIGHT"),
    (FRAMES, REST, 3.0, "11 RIDE HEIGHT"),
]


def parameters(frame):
    """フレームの(travel, strutTopX, 段階名)を返す。"""
    for start, end in zip(KEYS, KEYS[1:]):
        if frame <= end[0]:
            weight = (frame - start[0]) / float(end[0] - start[0])
            return start[1] + (end[1] - start[1]) * weight, start[2] + (end[2] - start[2]) * weight, start[3]
    return KEYS[-1][1], KEYS[-1][2], KEYS[-1][3]


def _shader(name, color, transparency=0.0):
    """単色のlambertを作る。"""
    from maya import cmds
    shader = cmds.shadingNode("lambert", asShader=True, name=name)
    cmds.setAttr(shader + ".color", *color, type="double3")
    cmds.setAttr(shader + ".transparency", transparency, transparency, transparency, type="double3")
    group = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name=name + "SG")
    cmds.connectAttr(shader + ".outColor", group + ".surfaceShader")
    return group


def _follow(role, owner):
    """行列の出力に追従するtransformを作る。"""
    from maya import cmds
    node = cmds.createNode("transform", name="output_{}_GRP".format(role))
    owner.getPlug(role + "Matrix").connectTo(node + ".offsetParentMatrix")
    return node


def _box(name, parent, group, size, translate):
    """parentの下に、大きさと位置を指定した箱を作る。"""
    from maya import cmds
    box = cmds.polyCube(name=name, width=size[0], height=size[1], depth=size[2])[0]
    cmds.parent(box, parent, relative=True)
    cmds.setAttr(box + ".translate", *translate)
    cmds.sets(box, edit=True, forceElement=group)
    return box


def buildScene():
    """検証シーンを作り、(panel, 部品の辞書, container, HUD値, HUD名)を返す。"""
    from maya import cmds
    from mlrig.setups import MacPhersonStrut
    cmds.file(new=True, force=True)
    cmds.currentUnit(angle="deg", linear="cm", time="film")
    base = cmds.createNode("transform", name="armPivot_GRP")
    graph = MacPhersonStrut.create(base, armLength=ARM, topX=3.0, topY=TOP_Y, bump=BUMP, droop=DROOP,
                                   restTravel=REST, name="macPhersonStrut")
    owner = graph.container
    green = _shader("armGreen", (0.1, 0.7, 0.2))
    blue = _shader("knuckleBlue", (0.15, 0.4, 1.0))
    yellow = _shader("strutYellow", (1.0, 0.85, 0.1))
    orange = _shader("rodOrange", (1.0, 0.45, 0.05))
    white = _shader("fixedWhite", (0.95, 0.95, 0.95))
    red = _shader("inputRed", (0.9, 0.12, 0.1), transparency=0.4)
    # 緑=ロワアーム、黄=ストラットの上の筒、橙=ストラットの下のロッド(ボールジョイントから上へ)、青=ナックルと車輪(いずれも出力)、
    # 白=車体に固定の点(アームの支点・上の取り付け点)、赤(半透明)=入力のtravelの高さ(止める前)。
    scene = {"arm": _follow("arm", owner), "knuckle": _follow("knuckle", owner), "strut": _follow("strut", owner)}
    _box("arm_GEO", scene["arm"], green, (ARM, 0.3, 0.6), (ARM / 2.0, 0.0, 0.0))
    _box("strutTube_GEO", scene["strut"], yellow, (0.7, 3.2, 0.7), (0.0, -1.6, 0.0))
    # ロッドは筒の子で、-strutLength の位置(ボールジョイント)から上へ伸びる。
    rod = cmds.createNode("transform", name="strutRod_GRP", parent=scene["strut"])
    negate = cmds.createNode("multiplyDivide", name="strutRodNegate")
    cmds.connectAttr(str(owner) + ".strutLength", negate + ".input1X")
    cmds.setAttr(negate + ".input2X", -1.0)
    cmds.connectAttr(negate + ".outputX", rod + ".translateY")
    _box("strutRod_GEO", rod, orange, (0.3, 4.6, 0.3), (0.0, 2.3, 0.2))
    # ナックルは基準の姿勢で土台と同じ向き。車輪はその外側に、軸をXにして付ける。
    _box("knuckle_GEO", scene["knuckle"], blue, (0.9, 1.6, 0.5), (0.35, 0.6, -0.1))
    wheel = cmds.polyCylinder(name="wheel_GEO", axis=(1, 0, 0), height=1.2, radius=2.6, subdivisionsX=40)[0]
    cmds.parent(wheel, scene["knuckle"], relative=True)
    cmds.setAttr(wheel + ".translate", 1.5, 0.6, 0.0)
    cmds.sets(wheel, edit=True, forceElement=blue)
    for name, position in (("armPivot_GEO", (0.0, 0.0, 0.5)), ("strutTop_GEO", (3.0, TOP_Y, 0.5))):
        mark = cmds.polySphere(name=name, radius=0.28)[0]
        cmds.setAttr(mark + ".translate", *position)
        cmds.sets(mark, edit=True, forceElement=white)
        scene[name] = mark
    ring = cmds.polyTorus(name="inputTravel_GEO", axis=(0, 0, 1), radius=0.35, sectionRadius=0.07)[0]
    cmds.setAttr(ring + ".translate", ARM, REST, 0.7)
    cmds.sets(ring, edit=True, forceElement=red)
    scene["ring"] = ring
    camera, camera_shape = cmds.camera(name="strutCamera", orthographic=True)
    # 車の前(Zの正の側)から、サスペンション全体を見る位置に固定する。左のHUDの文字と重ならないように、絵を右へ寄せる。
    cmds.setAttr(camera + ".translate", -4.4, 0.8, 40.0)
    cmds.setAttr(camera_shape + ".orthographicWidth", 24.6)
    window = cmds.window("macPhersonStrutValidationWindow", title="MacPhersonStrut - lower arm, strut and knuckle",
                         widthHeight=(1280, 760))
    pane = cmds.paneLayout(configuration="single")
    panel = cmds.modelPanel("macPhersonStrutValidationPanel", parent=pane, camera=camera, menuBarVisible=False)
    cmds.modelEditor(panel, edit=True, displayAppearance="smoothShaded", displayLights="default", grid=False,
                     selectionHiliteDisplay=False, cameras=False, joints=False, headsUpDisplay=True,
                     manipulators=False, locators=False)
    cmds.showWindow(window)
    # 初回起動の隔離環境では寸法が縮むことがあるため、表示後に指定し直す。
    cmds.window(window, edit=True, widthHeight=(1280, 760), topLeftCorner=(40, 40))
    cmds.refresh(force=True)
    cmds.setFocus(panel)
    cmds.select(clear=True)
    values = [""] * 9
    names = ["macPhersonStrutHUD{}".format(i) for i in range(len(values))]
    for existing in cmds.headsUpDisplay(listHeadsUpDisplays=True) or []:
        if cmds.headsUpDisplay(existing, query=True, section=True) in (0, 5):
            cmds.headsUpDisplay(existing, remove=True)
    for i, hud in enumerate(names):
        if cmds.headsUpDisplay(hud, exists=True):
            cmds.headsUpDisplay(hud, remove=True)
        cmds.headsUpDisplay(hud, section=0 if i < 2 else 5, block=(1 - i) if i < 2 else (len(values) - 1 - i),
                            blockSize="large", dataFontSize="large", command=lambda row=i: values[row])
    return panel, scene, owner, values, names


def evaluate_frame(frame, scene, owner, values, names):
    """入力を更新し、DG出力を独立計算・機構の条件と比較した診断を返す。"""
    from maya import cmds
    from maya.api import OpenMaya as om
    from mlrig.setups import MacPhersonStrut
    travel, topX, stage = parameters(frame)
    owner.getPlug("travel").set(travel)
    owner.getPlug("strutTopX").set(topX)
    # 赤の輪は入力のtravelそのまま(止める前)の高さ。白の球は上の取り付け点。
    cmds.setAttr(scene["ring"] + ".translateY", travel)
    cmds.setAttr(scene["strutTop_GEO"] + ".translateX", topX)
    clamped, excess, armAngle, reach, length, lean, camber, compression, scrub = MacPhersonStrut.evaluate(
        travel, ARM, topX, TOP_Y, BUMP, DROOP, REST)
    expected = {"clampedTravel": clamped, "excess": excess, "ballJointX": reach, "scrub": scrub,
                "strutLength": length, "compression": compression, "armAngle": armAngle, "strutAngle": lean,
                "camber": camber}
    dg = {attr: owner.getPlug(attr).get() for attr in expected}
    value_error = max(abs(dg[attr] - expected[attr]) for attr in (
        "clampedTravel", "excess", "ballJointX", "scrub", "strutLength", "compression"))
    angle_error = max(abs(dg[attr] - expected[attr]) for attr in ("armAngle", "strutAngle", "camber"))
    # 機構の条件(角度の式から独立): アームの先・ストラットの下端がボールジョイント(ナックルの原点)に一致し、
    # 基準の姿勢で上の取り付け点を向いていたナックル上の向きが、今も取り付け点を向く(筒に固定)。
    matrices = {key: om.MMatrix(cmds.getAttr(scene[key] + ".worldMatrix[0]")) for key in ("arm", "knuckle", "strut")}
    ball = om.MPoint() * matrices["knuckle"]
    top = om.MPoint(topX, TOP_Y, 0.0)
    joint_error = max((om.MPoint(ARM, 0, 0) * matrices["arm"] - ball).length(),
                      (om.MPoint(0, -dg["strutLength"], 0) * matrices["strut"] - ball).length(),
                      abs(om.MVector(ball).length() - ARM), abs(ball.y - clamped))
    rest_ball = om.MPoint(math.sqrt(ARM * ARM - REST * REST), REST, 0.0)
    rigid_error = ((top - rest_ball).normal() * matrices["knuckle"] - (top - ball).normal()).length()
    values[:] = [
        "GREEN = lower arm  YELLOW/ORANGE = strut tube/rod  BLUE = knuckle + wheel (outputs)   WHITE = fixed on the body"
        "   RED ring = input travel",
        "STAGE: " + stage,
        "fixed: armLength a = 4 cm   strutTopY = 6 cm   bump = 1.5 cm   droop = 2 cm   restTravel t0 = -0.8 cm   front view",
        "t = clamp(travel, -droop, bump)   excess = travel - t   P = (sqrt(a^2 - t^2), t)   L = |T - P|"
        "   phi = atan2(-(Tx - Px), Ty - t)",
        "armAngle = atan2(t, Px)   camber = phi0 - phi (+ = wheel top leans out)   compression = L0 - L   scrub = Px - P0x",
        "INPUT travel = {:+5.2f} cm   strutTopX = {:4.2f} cm".format(travel, topX),
        "OUTPUT t = {:+5.2f} cm  excess = {:+5.2f} cm  Px = {:5.3f} cm  scrub = {:+6.3f} cm  L = {:5.3f} cm  compression = {:+6.3f} cm"
        .format(dg["clampedTravel"], dg["excess"], dg["ballJointX"], dg["scrub"], dg["strutLength"],
                dg["compression"]),
        "OUTPUT armAngle = {:+6.2f} deg  strutAngle phi = {:+6.2f} deg  camber = {:+6.2f} deg".format(
            dg["armAngle"], dg["strutAngle"], dg["camber"]),
        "CHECK |DG - formula| lengths {:.5f} cm  angles {:.5f} deg  |arm tip, strut end - ball joint| {:.5f} cm"
        "  knuckle fixed to strut {:.5f}".format(value_error, angle_error, joint_error, rigid_error),
    ]
    for hud in names:
        cmds.headsUpDisplay(hud, refresh=True)
    ok = value_error < 2e-3 and angle_error < 0.05 and joint_error < 5e-3 and rigid_error < 2e-3
    return {"frame": frame, "presentation_stage": stage, "travel": travel, "strutTopX": topX, "dg": dg,
            "expected": expected, "value_error": value_error, "angle_error_degrees": angle_error,
            "joint_error": joint_error, "rigid_error": rigid_error, "ok": ok}


def main(output_dir=None, finished=None):
    """検証シーンを作って録画し、シーンと最新ポインタを保存する。

    Args:
        output_dir (str | Path | None): 使い捨てGUIランナーの結果フォルダ。
        finished (callable | None): ランナーへ終了を伝える関数。
    """
    from maya import cmds
    sys.path.insert(0, str(ROOT / "tools"))
    from verification_video import recordVideo
    result = {"status": "error"}
    try:
        panel, scene, owner, values, names = buildScene()
        ffmpeg = os.environ.get("MAYA_VERIFICATION_FFMPEG") or shutil.which("ffmpeg")
        folder = recordVideo("MacPhersonStrut: マクファーソン・ストラット", FRAMES, 24, panel,
                             lambda frame: evaluate_frame(frame, scene, owner, values, names),
                             ffmpeg=ffmpeg, width=1280, height=720)
        record = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        cmds.file(rename=str(folder / "macpherson-strut.ma"))
        cmds.file(save=True, type="mayaAscii")
        (ROOT / ".maya-output/verification/latest-macpherson-strut.json").write_text(
            json.dumps({"folder": str(folder)}, ensure_ascii=False), encoding="utf-8")
        failed = [f["frame"] for f in record["frames"] if f.get("ok") is not True]
        result = {"status": "passed" if record["ok"] else "failed", "folder": str(folder), "failed_frames": failed[:50]}
    except BaseException:
        import traceback
        result = {"status": "error", "error": traceback.format_exc()}
    if output_dir is not None:
        Path(output_dir, "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if finished is not None:
        finished(result)
    return result


def launch():
    """使い捨ての隔離Maya 2027 GUIを起動して録画する。作業中のMayaには触れない。"""
    from datetime import datetime
    sys.path.insert(0, str(ROOT / "tools"))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "maya/inhouse/mlib/__tests__"))
    from runGui import run_version
    directory = ROOT / ".maya-output/verification-gui" / datetime.now().strftime("macpherson-strut-%Y%m%d-%H%M%S")
    environment = {"PYTHONPATH": os.pathsep.join([str(ROOT / "maya/inhouse"), str(ROOT / "tools")])}
    ffmpeg = os.environ.get("MAYA_VERIFICATION_FFMPEG") or shutil.which("ffmpeg")
    if ffmpeg:
        environment["MAYA_VERIFICATION_FFMPEG"] = ffmpeg
    install = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Autodesk"
    result = run_version("2027", directory, install, 900, suite_path=Path(__file__).resolve(), environment=environment)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("status") == "passed" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--launch", action="store_true", help="使い捨ての隔離GUIを起動して録画する")
    if parser.parse_args().launch:
        sys.exit(launch())
    main()

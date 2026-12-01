"""DoubleWishboneのサスペンション(ロワアーム・アッパーアーム・ナックル)を専用Maya GUIで録画する検証デモ。

新規シーンを作るため、作業中のMayaへは送らない。専用GUIで ``main()`` を実行するか、
``python tools/demo_double_wishbone.py --launch`` で使い捨ての隔離GUIを起動して録画する。
"""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOWER = 4.0
KNUCKLE = 3.0
BUMP = 1.5
DROOP = 2.0
REST = -0.5
FRAMES = 612
SHORT = (3.0, 1.0, 2.6)
EQUAL = (4.0, 0.0, 3.0)
HIGH = (3.0, 1.0, 4.2)
# (フレーム, travel, (upperLength, upperPivotX, upperPivotY), その区間の段階名)。区間の間は線形に補間する。
KEYS = [
    (0, REST, SHORT, "1 RIDE HEIGHT: travel = restTravel = -0.5, camber = 0"),
    (24, REST, SHORT, "2 BUMP: BOTH ARMS SWING UP, THE SHORT UPPER ARM PULLS THE WHEEL TOP IN (NEGATIVE CAMBER)"),
    (72, 1.5, SHORT, "3 REBOUND: BOTH ARMS SWING DOWN"),
    (120, -2.0, SHORT, "4 BACK TO THE RIDE HEIGHT"),
    (156, REST, SHORT, "5 PAST THE BUMP LIMIT (1.5): STOPS, POSITIVE EXCESS"),
    (204, 2.6, SHORT, "6 BACK INSIDE THE RANGE"),
    (240, 1.0, SHORT, "7 PAST THE DROOP LIMIT (-2.0): STOPS, NEGATIVE EXCESS"),
    (288, -3.2, SHORT, "8 BACK TO THE DROOP LIMIT"),
    (312, -2.0, SHORT, "9 RAISE THE UPPER PIVOT (Uy 2.6 -> 4.2): THE ARM CANNOT REACH THE KNUCKLE, linkExcess > 0"),
    (348, -2.0, HIGH, "10 LOWER THE UPPER PIVOT AGAIN: THE ARM REACHES THE KNUCKLE, linkExcess = 0"),
    (384, -2.0, SHORT, "11 BACK TO THE RIDE HEIGHT"),
    (408, REST, SHORT, "12 MAKE THE UPPER ARM EQUAL AND PARALLEL (b = 4, U = (0, 3)): A PARALLELOGRAM"),
    (444, REST, EQUAL, "13 PARALLELOGRAM, BUMP: THE KNUCKLE DOES NOT TILT, camber STAYS 0"),
    (492, 1.5, EQUAL, "14 PARALLELOGRAM, REBOUND: camber STAYS 0"),
    (540, -2.0, EQUAL, "15 BACK TO THE RIDE HEIGHT"),
    (564, REST, EQUAL, "16 BACK TO THE SHORT UPPER ARM"),
    (600, REST, SHORT, "17 RIDE HEIGHT"),
    (FRAMES, REST, SHORT, "17 RIDE HEIGHT"),
]


def parameters(frame):
    """フレームの(travel, upperLength, upperPivotX, upperPivotY, 段階名)を返す。"""
    for start, end in zip(KEYS, KEYS[1:]):
        if frame <= end[0]:
            weight = (frame - start[0]) / float(end[0] - start[0])
            mixed = [a + (b - a) * weight for a, b in zip((start[1],) + start[2], (end[1],) + end[2])]
            return mixed[0], mixed[1], mixed[2], mixed[3], start[3]
    return (KEYS[-1][1],) + KEYS[-1][2] + (KEYS[-1][3],)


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
    from mlrig.setups import DoubleWishbone
    cmds.file(new=True, force=True)
    cmds.currentUnit(angle="deg", linear="cm", time="film")
    base = cmds.createNode("transform", name="lowerArmPivot_GRP")
    graph = DoubleWishbone.create(base, lowerLength=LOWER, upperLength=SHORT[0], knuckleLength=KNUCKLE,
                                  upperX=SHORT[1], upperY=SHORT[2], bump=BUMP, droop=DROOP, restTravel=REST,
                                  name="doubleWishbone")
    owner = graph.container
    name = str(owner)
    green = _shader("lowerGreen", (0.1, 0.7, 0.2))
    yellow = _shader("upperYellow", (1.0, 0.85, 0.1))
    blue = _shader("knuckleBlue", (0.15, 0.4, 1.0))
    cyan = _shader("barCyan", (0.1, 0.85, 0.9))
    white = _shader("fixedWhite", (0.95, 0.95, 0.95))
    red = _shader("inputRed", (0.9, 0.12, 0.1), transparency=0.4)
    # 緑=ロワアーム、黄=アッパーアーム、青=ナックルに固定の車輪とハブ(knuckleMatrix)、水色=2つのボールジョイントを結ぶ棒
    # (ballJointX・clampedTravel・knuckleAngle から置く。先がアッパーアームの先に届く)。いずれも出力。
    # 白=車体に固定の点(2本のアームの支点)、赤(半透明)=入力のtravelの高さ(止める前)。
    scene = {"lowerArm": _follow("lowerArm", owner), "upperArm": _follow("upperArm", owner),
             "knuckle": _follow("knuckle", owner)}
    _box("lowerArm_GEO", scene["lowerArm"], green, (LOWER, 0.3, 0.6), (LOWER / 2.0, 0.0, 0.0))
    # アッパーアームは長さ(upperLength)が変わるので、長さ1の箱をscaleXで伸ばす。
    stretch = cmds.createNode("transform", name="upperArmStretch_GRP", parent=scene["upperArm"])
    cmds.connectAttr(name + ".upperLength", stretch + ".scaleX")
    _box("upperArm_GEO", stretch, yellow, (1.0, 0.3, 0.6), (0.5, 0.0, 0.0))
    bar = cmds.createNode("transform", name="knuckleBar_GRP")
    cmds.connectAttr(name + ".ballJointX", bar + ".translateX")
    cmds.connectAttr(name + ".clampedTravel", bar + ".translateY")
    cmds.connectAttr(name + ".knuckleAngle", bar + ".rotateZ")
    _box("knuckleBar_GEO", bar, cyan, (0.35, KNUCKLE, 0.35), (0.0, KNUCKLE / 2.0, 0.45))
    scene["bar"] = bar
    # 車輪とハブはナックルの子。基準の姿勢で土台と同じ向き(車輪がまっすぐ立つ)。
    _box("hub_GEO", scene["knuckle"], blue, (1.3, 0.5, 0.5), (0.65, 1.5, -0.1))
    wheel = cmds.polyCylinder(name="wheel_GEO", axis=(1, 0, 0), height=1.2, radius=2.6, subdivisionsX=40)[0]
    cmds.parent(wheel, scene["knuckle"], relative=True)
    cmds.setAttr(wheel + ".translate", 1.8, 1.5, 0.0)
    cmds.sets(wheel, edit=True, forceElement=blue)
    for mark, position in (("lowerPivot_GEO", (0.0, 0.0, 0.5)), ("upperPivot_GEO", (SHORT[1], SHORT[2], 0.5))):
        sphere = cmds.polySphere(name=mark, radius=0.28)[0]
        cmds.setAttr(sphere + ".translate", *position)
        cmds.sets(sphere, edit=True, forceElement=white)
        scene[mark] = sphere
    ring = cmds.polyTorus(name="inputTravel_GEO", axis=(0, 0, 1), radius=0.35, sectionRadius=0.07)[0]
    cmds.setAttr(ring + ".translate", LOWER, REST, 0.9)
    cmds.sets(ring, edit=True, forceElement=red)
    scene["ring"] = ring
    camera, camera_shape = cmds.camera(name="wishboneCamera", orthographic=True)
    # 車の前(Zの正の側)から、サスペンション全体を見る位置に固定する。左のHUDの文字と重ならないように、絵を右へ寄せる。
    cmds.setAttr(camera + ".translate", -4.6, 0.6, 40.0)
    cmds.setAttr(camera_shape + ".orthographicWidth", 25.0)
    window = cmds.window("doubleWishboneValidationWindow", title="DoubleWishbone - upper arm, lower arm and knuckle",
                         widthHeight=(1280, 760))
    pane = cmds.paneLayout(configuration="single")
    panel = cmds.modelPanel("doubleWishboneValidationPanel", parent=pane, camera=camera, menuBarVisible=False)
    cmds.modelEditor(panel, edit=True, displayAppearance="smoothShaded", displayLights="default", grid=False,
                     selectionHiliteDisplay=False, cameras=False, joints=False, headsUpDisplay=True,
                     manipulators=False, locators=False)
    cmds.showWindow(window)
    # 初回起動の隔離環境では寸法が縮むことがあるため、表示後に指定し直す。
    cmds.window(window, edit=True, widthHeight=(1280, 760), topLeftCorner=(40, 40))
    cmds.refresh(force=True)
    cmds.setFocus(panel)
    cmds.select(clear=True)
    values = [""] * 10
    names = ["doubleWishboneHUD{}".format(i) for i in range(len(values))]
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
    from mlrig.setups import DoubleWishbone
    travel, upper, pivotX, pivotY, stage = parameters(frame)
    for attribute, value in (("travel", travel), ("upperLength", upper), ("upperPivotX", pivotX),
                             ("upperPivotY", pivotY)):
        owner.getPlug(attribute).set(value)
    # 赤の輪は入力のtravelそのまま(止める前)の高さ。白の球はアッパーアームの支点。
    cmds.setAttr(scene["ring"] + ".translateY", travel)
    cmds.setAttr(scene["upperPivot_GEO"] + ".translateX", pivotX)
    cmds.setAttr(scene["upperPivot_GEO"] + ".translateY", pivotY)
    expected = DoubleWishbone.evaluate(travel, LOWER, upper, KNUCKLE, pivotX, pivotY, BUMP, DROOP, REST)
    dg = {attr: owner.getPlug(attr).get() for attr in expected}
    angles = ("lowerArmAngle", "upperArmAngle", "knuckleAngle", "camber")
    value_error = max(abs(dg[attr] - expected[attr]) for attr in expected if attr not in angles)
    angle_error = max(abs(dg[attr] - expected[attr]) for attr in angles)
    # 機構の条件(角度の式から独立): ロワアームの先がロワ側のボールジョイント(ナックルの原点)に一致し、水色の棒の先
    # (ナックルの長さだけ先)がアッパー側のボールジョイントに一致し、組み立てられる範囲ではアッパーアームの先もそこに一致する。
    # 基準の姿勢でアッパー側のボールジョイントを向いていたナックル上の向きが、今もそこを向く(剛体)。
    matrices = {key: om.MMatrix(cmds.getAttr(scene[key] + ".worldMatrix[0]"))
                for key in ("lowerArm", "upperArm", "knuckle", "bar")}
    ball = om.MPoint() * matrices["knuckle"]
    joint = om.MPoint(dg["upperJointX"], dg["upperJointY"], 0.0)
    pivot = om.MPoint(pivotX, pivotY, 0.0)
    joint_error = max((om.MPoint(LOWER, 0, 0) * matrices["lowerArm"] - ball).length(),
                      (om.MPoint(0, KNUCKLE, 0) * matrices["bar"] - joint).length(),
                      abs(om.MVector(ball).length() - LOWER), abs(ball.y - dg["clampedTravel"]),
                      abs((joint - ball).length() - KNUCKLE))
    upper_gap = (om.MPoint(upper, 0, 0) * matrices["upperArm"] - joint).length()
    # 届かないときは、アッパーアームの先と Q の間が linkExcess だけ空く。
    upper_error = abs(upper_gap - abs(dg["linkExcess"]))
    aim_error = ((om.MVector(1, 0, 0) * matrices["upperArm"]) - (joint - pivot).normal()).length()
    rest_height = max(-0.98 * LOWER, min(0.98 * LOWER, REST))
    rest = DoubleWishbone._solve(rest_height, LOWER, upper, KNUCKLE, pivotX, pivotY)
    rest_direction = om.MVector(rest[1] - rest[0], rest[2] - rest_height, 0.0).normal()
    rigid_error = (rest_direction * matrices["knuckle"] - (joint - ball).normal()).length()
    values[:] = [
        "GREEN = lower arm  YELLOW = upper arm  BLUE = wheel on the knuckle  CYAN = knuckle bar P-Q (outputs)"
        "   WHITE = pivots on the body   RED ring = input travel",
        "STAGE: " + stage,
        "fixed: lowerLength a = 4 cm   knuckleLength c = 3 cm   bump = 1.5 cm   droop = 2 cm   restTravel t0 = -0.5 cm"
        "   front view",
        "t = clamp(travel, -droop, bump)   excess = travel - t   P = (sqrt(a^2 - t^2), t)   d = |U - P|"
        "   d' = clamp(d, |b - c|, b + c)",
        "m = (d'^2 + c^2 - b^2) / (2 d')   h = sqrt(c^2 - m^2)   e = (U - P) / d   Q = P + m e + h (ey, -ex)",
        "phi = atan2(-(Qx - Px), Qy - Py)   camber = phi0 - phi (+ = wheel top leans out)   linkExcess = d - d'",
        "INPUT travel = {:+5.2f} cm   upperLength b = {:4.2f} cm   upper pivot U = ({:4.2f}, {:4.2f}) cm".format(
            travel, upper, pivotX, pivotY),
        "OUTPUT t = {:+5.2f} cm  excess = {:+5.2f} cm  Px = {:5.3f} cm  scrub = {:+6.3f} cm  Q = ({:5.3f}, {:+6.3f}) cm"
        "  linkExcess = {:+6.3f} cm".format(dg["clampedTravel"], dg["excess"], dg["ballJointX"], dg["scrub"],
                                             dg["upperJointX"], dg["upperJointY"], dg["linkExcess"]),
        "OUTPUT lowerArmAngle = {:+6.2f} deg  upperArmAngle = {:+6.2f} deg  knuckleAngle phi = {:+6.2f} deg"
        "  camber = {:+6.2f} deg".format(dg["lowerArmAngle"], dg["upperArmAngle"], dg["knuckleAngle"], dg["camber"]),
        "CHECK |DG - formula| lengths {:.5f} cm  angles {:.5f} deg  |arm tips - ball joints| {:.5f} cm"
        "  knuckle rigid {:.5f}".format(value_error, angle_error, max(joint_error, upper_error), rigid_error),
    ]
    for hud in names:
        cmds.headsUpDisplay(hud, refresh=True)
    ok = (value_error < 3e-3 and angle_error < 0.05 and joint_error < 5e-3 and upper_error < 5e-3
          and aim_error < 2e-3 and rigid_error < 2e-3)
    return {"frame": frame, "presentation_stage": stage, "travel": travel, "upperLength": upper,
            "upperPivotX": pivotX, "upperPivotY": pivotY, "dg": dg, "expected": expected,
            "value_error": value_error, "angle_error_degrees": angle_error, "joint_error": joint_error,
            "upper_error": upper_error, "aim_error": aim_error, "rigid_error": rigid_error, "ok": ok}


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
        folder = recordVideo("DoubleWishbone: ダブルウィッシュボーン", FRAMES, 24, panel,
                             lambda frame: evaluate_frame(frame, scene, owner, values, names),
                             ffmpeg=ffmpeg, width=1280, height=720)
        record = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        cmds.file(rename=str(folder / "double-wishbone.ma"))
        cmds.file(save=True, type="mayaAscii")
        (ROOT / ".maya-output/verification/latest-double-wishbone.json").write_text(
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
    directory = ROOT / ".maya-output/verification-gui" / datetime.now().strftime("double-wishbone-%Y%m%d-%H%M%S")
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

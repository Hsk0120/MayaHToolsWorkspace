"""TieRodSteeringの舵(ラック・タイロッド・ナックル)とバンプステアを専用Maya GUIで録画する検証デモ。

新規シーンを作るため、作業中のMayaへは送らない。専用GUIで ``main()`` を実行するか、
``python tools/demo_tie_rod_steering.py --launch`` で使い捨ての隔離GUIを起動して録画する。
"""

import argparse
import json
import math
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARM = (0.0, 1.5, 0.0)
RACK = (-4.0, 1.5)
LIMIT = 1.0
HIGH = 1.0
FRAMES = 684
# (フレーム, rack, travel, rackPivotY, タイロッドを縮める量, その区間の段階名)。区間の間は線形に補間する。
KEYS = [
    (0, 0.0, 0.0, 0.0, 0.0, "1 STRAIGHT AHEAD: rack = 0, travel = 0, steerAngle = 0"),
    (24, 0.0, 0.0, 0.0, 0.0, "2 RACK OUT (+X): THE TIE ROD PUSHES THE ARM, THE WHEEL FRONT TURNS OUT (+)"),
    (72, 1.0, 0.0, 0.0, 0.0, "3 RACK IN (-X): THE TIE ROD PULLS THE ARM, THE WHEEL FRONT TURNS IN (-)"),
    (120, -1.0, 0.0, 0.0, 0.0, "4 BACK TO STRAIGHT AHEAD"),
    (156, 0.0, 0.0, 0.0, 0.0, "5 PAST THE RACK LIMIT (+1.0): STOPS, POSITIVE rackExcess"),
    (192, 1.8, 0.0, 0.0, 0.0, "6 PAST THE RACK LIMIT (-1.0): STOPS, NEGATIVE rackExcess"),
    (228, -1.8, 0.0, 0.0, 0.0, "7 BACK INSIDE THE RANGE"),
    (252, 0.0, 0.0, 0.0, 0.0, "8 RAISE THE RACK END (rackPivotY 0 -> 1): THE TIE ROD IS NOW INCLINED"),
    (276, 0.0, 0.0, HIGH, 0.0, "9 WHEEL UP, RACK FIXED: THE ROD LEVELS OUT AND PUSHES THE ARM (BUMP STEER +)"),
    (312, 0.0, 1.2, HIGH, 0.0, "10 WHEEL DOWN, RACK FIXED: THE ROD PULLS THE ARM (BUMP STEER -)"),
    (360, 0.0, -1.2, HIGH, 0.0, "11 BACK TO THE RIDE HEIGHT"),
    (384, 0.0, 0.0, HIGH, 0.0, "12 STEER (rack 0.6) AND MOVE THE WHEEL UP: bumpSteer = steer - steer(travel = 0)"),
    (420, 0.6, 1.2, HIGH, 0.0, "13 WHEEL DOWN WITH THE SAME RACK"),
    (468, 0.6, -1.2, HIGH, 0.0, "14 BACK TO STRAIGHT AHEAD"),
    (504, 0.0, 0.0, HIGH, 0.0, "15 LOWER THE RACK END TO THE ARM HEIGHT (rackPivotY 1 -> 0): LEVEL TIE ROD"),
    (528, 0.0, 0.0, 0.0, 0.0, "16 LEVEL ROD, WHEEL UP: ONLY A SMALL BUMP STEER"),
    (564, 0.0, 1.2, 0.0, 0.0, "17 LEVEL ROD, WHEEL DOWN: THE SAME SMALL BUMP STEER (SAME SIGN)"),
    (600, 0.0, -1.2, 0.0, 0.0, "18 BACK TO THE RIDE HEIGHT"),
    (624, 0.0, 0.0, 0.0, 0.0, "19 SHORTEN THE TIE ROD (4.0 -> 2.2): IT CANNOT REACH THE ARM, excess > 0"),
    (648, 0.0, 0.0, 0.0, 1.8, "20 RESTORE THE LENGTH: THE ROD REACHES THE ARM, excess = 0"),
    (672, 0.0, 0.0, 0.0, 0.0, "21 STRAIGHT AHEAD"),
    (FRAMES, 0.0, 0.0, 0.0, 0.0, "21 STRAIGHT AHEAD"),
]


def parameters(frame):
    """フレームの(rack, travel, rackPivotY, tieRodLength, 段階名)を返す。"""
    for start, end in zip(KEYS, KEYS[1:]):
        if frame <= end[0]:
            weight = (frame - start[0]) / float(end[0] - start[0])
            rack, travel, height, shorten = [a + (b - a) * weight for a, b in zip(start[1:5], end[1:5])]
            break
    else:
        rack, travel, height, shorten = KEYS[-1][1:5]
        start = KEYS[-1]
    # タイロッドの長さは、その高さで基準の姿勢の舵が0になる長さ(から縮める量を引いた値)。
    length = math.sqrt((RACK[0] - ARM[0]) ** 2 + (height - ARM[2]) ** 2 + (RACK[1] - ARM[1]) ** 2) - shorten
    return rack, travel, height, length, start[5]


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
    if parent:
        cmds.parent(box, parent, relative=True)
    cmds.setAttr(box + ".translate", *translate)
    cmds.sets(box, edit=True, forceElement=group)
    return box


def buildScene():
    """検証シーンを作り、(panel, 部品の辞書, container, HUD値, HUD名)を返す。"""
    from maya import cmds
    from mlrig.setups import TieRodSteering
    cmds.file(new=True, force=True)
    cmds.currentUnit(angle="deg", linear="cm", time="film")
    base = cmds.createNode("transform", name="kingpin_GRP")
    graph = TieRodSteering.create(base, armX=ARM[0], armZ=ARM[1], armHeight=ARM[2], rackX=RACK[0], rackY=0.0,
                                  rackZ=RACK[1], rackLimit=LIMIT, name="tieRodSteering")
    owner = graph.container
    name = str(owner)
    green = _shader("rackGreen", (0.1, 0.7, 0.2))
    yellow = _shader("rodYellow", (1.0, 0.85, 0.1))
    blue = _shader("knuckleBlue", (0.15, 0.4, 1.0), transparency=0.35)
    solid = _shader("armBlue", (0.1, 0.25, 0.9))
    cyan = _shader("outerCyan", (0.1, 0.85, 0.9))
    white = _shader("fixedWhite", (0.95, 0.95, 0.95))
    red = _shader("inputRed", (0.9, 0.12, 0.1), transparency=0.4)
    # 青=ナックルに固定のステアリングアームと車輪(knuckleMatrix)、黄=タイロッド(tieRodMatrix)、緑=ラック(innerMatrix)、
    # 水色=タイロッドの外側の端(outerMatrix)。いずれも出力。
    # 白=車体に固定のキングピン軸とラックの案内、赤(半透明)=入力のrackの位置(止める前)。
    scene = {role: _follow(role, owner) for role in ("knuckle", "outer", "inner", "tieRod")}
    _box("steeringArm_GEO", scene["knuckle"], solid, (0.35, 0.3, ARM[1]), (0.0, 0.0, ARM[1] / 2.0))
    _box("hub_GEO", scene["knuckle"], solid, (1.6, 0.4, 0.4), (0.8, 0.0, 0.0))
    wheel = cmds.polyCylinder(name="wheel_GEO", axis=(1, 0, 0), height=1.0, radius=1.9, subdivisionsX=40)[0]
    cmds.parent(wheel, scene["knuckle"], relative=True)
    cmds.setAttr(wheel + ".translate", 2.1, 0.0, 0.0)
    cmds.sets(wheel, edit=True, forceElement=blue)
    # 車輪の前を示す印(前が外へ向くと舵が正)。
    _box("wheelFront_GEO", scene["knuckle"], cyan, (1.1, 0.25, 0.5), (2.1, 0.0, 1.8))
    # タイロッドは長さ(tieRodLength)が変わるので、長さ1の箱をscaleXで伸ばす。
    stretch = cmds.createNode("transform", name="tieRodStretch_GRP", parent=scene["tieRod"])
    cmds.connectAttr(name + ".tieRodLength", stretch + ".scaleX")
    _box("tieRod_GEO", stretch, yellow, (1.0, 0.22, 0.22), (0.5, 0.0, 0.0))
    _box("rack_GEO", scene["inner"], green, (3.0, 0.35, 0.35), (-1.5, 0.0, 0.0))
    for parent, mark, group in ((scene["outer"], "outerEnd_GEO", cyan), (scene["inner"], "innerEnd_GEO", green)):
        sphere = cmds.polySphere(name=mark, radius=0.26)[0]
        cmds.parent(sphere, parent, relative=True)
        cmds.sets(sphere, edit=True, forceElement=group)
    axis = cmds.polyCylinder(name="kingpinAxis_GEO", axis=(0, 1, 0), height=6.5, radius=0.08)[0]
    cmds.sets(axis, edit=True, forceElement=white)
    guide = _box("rackGuide_GEO", None, white, (2.2, 0.6, 0.6), (RACK[0] - 3.4, 0.0, RACK[1]))
    scene["guide"] = guide
    ring = cmds.polyTorus(name="inputRack_GEO", axis=(1, 0, 0), radius=0.42, sectionRadius=0.07)[0]
    cmds.setAttr(ring + ".translate", RACK[0], 0.0, RACK[1])
    cmds.sets(ring, edit=True, forceElement=red)
    scene["ring"] = ring
    camera, camera_shape = cmds.camera(name="steeringCamera", focalLength=60)
    # 車の前・斜め上から、舵(Y軸まわり)と上下動の両方が見える位置に固定する。左のHUDの文字と重ならないように、絵を右へ寄せる。
    cmds.viewPlace(camera_shape, eyePoint=(-0.5, 17.0, 24.0), lookAt=(-3.0, -2.9, 0.8), upDirection=(0, 1, 0))
    window = cmds.window("tieRodSteeringValidationWindow", title="TieRodSteering - rack, tie rod and steering arm",
                         widthHeight=(1280, 760))
    pane = cmds.paneLayout(configuration="single")
    panel = cmds.modelPanel("tieRodSteeringValidationPanel", parent=pane, camera=camera, menuBarVisible=False)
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
    names = ["tieRodSteeringHUD{}".format(i) for i in range(len(values))]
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
    from mlrig.setups import TieRodSteering
    rack, travel, height, length, stage = parameters(frame)
    for attribute, value in (("rack", rack), ("travel", travel), ("rackPivotY", height), ("tieRodLength", length)):
        owner.getPlug(attribute).set(value)
    # 赤の輪は入力のrackそのまま(止める前)の位置。白の箱はラックの案内。
    cmds.setAttr(scene["ring"] + ".translateX", RACK[0] + rack)
    cmds.setAttr(scene["ring"] + ".translateY", height)
    cmds.setAttr(scene["guide"] + ".translateY", height)
    expected = TieRodSteering.evaluate(rack, travel, 0.0, ARM[0], ARM[1], ARM[2], RACK[0], height, RACK[1], length,
                                       LIMIT)
    dg = {attr: owner.getPlug(attr).get() for attr in expected}
    angles = ("steerAngle", "bumpSteer")
    value_error = max(abs(dg[attr] - expected[attr]) for attr in expected if attr not in angles)
    angle_error = max(abs(dg[attr] - expected[attr]) for attr in angles)
    # 機構の条件(角度の式から独立): アームの先(ナックルの(armX, armHeight, armZ))が外側の端に一致し、内側の端が
    # (rackX + 止めたrack, rackPivotY, rackZ)にあり、両端の距離が tieRodLength + excess で、タイロッドの先
    # (長さだけ先)と外側の端の間が |excess| だけ空く(届く範囲では一致する)。
    matrices = {key: om.MMatrix(cmds.getAttr(scene[key] + ".worldMatrix[0]"))
                for key in ("knuckle", "outer", "inner", "tieRod")}
    outer = om.MPoint() * matrices["outer"]
    inner = om.MPoint() * matrices["inner"]
    arm_error = (om.MPoint(ARM[0], ARM[2], ARM[1]) * matrices["knuckle"] - outer).length()
    inner_error = (inner - om.MPoint(RACK[0] + dg["clampedRack"], height, RACK[1])).length()
    rod_error = abs((outer - inner).length() - (length + dg["excess"]))
    tip_error = abs((om.MPoint(length, 0, 0) * matrices["tieRod"] - outer).length() - abs(dg["excess"]))
    cosine = TieRodSteering._solve(dg["clampedRack"], travel, 0.0, ARM[0], ARM[1], ARM[2], RACK[0], height, RACK[1],
                                   length, 1.0)[2]
    values[:] = [
        "BLUE = steering arm + wheel on the knuckle  YELLOW = tie rod  GREEN = rack  CYAN = rod outer end, wheel front"
        " (outputs)   WHITE = kingpin axis, rack guide   RED ring = input rack",
        "STAGE: " + stage,
        "fixed: arm end S = (0, 0, 1.5) cm on the knuckle (s = 1.5)   rack end T0 = (-4, rackPivotY, 1.5) cm"
        "   rackLimit = 1 cm   scrub = 0",
        "rack' = clamp(rack, -rackLimit, rackLimit)   rackExcess = rack - rack'   dx = rackX + rack'   dz = rackZ"
        "   dy = rackPivotY - travel - armHeight",
        "rho = sqrt(dx^2 + dz^2)   c = (s^2 + rho^2 + dy^2 - L^2) / (2 s rho)   c' = clamp(c, -1, 1)"
        "   beta = atan2(dx armZ - dz armX, dz armZ + dx armX)",
        "steerAngle = beta + acos(c') (about +Y, + = wheel front out)   bumpSteer = steer - steer(travel = 0)"
        "   excess = |S - T| - L",
        "INPUT rack = {:+5.2f} cm   travel = {:+5.2f} cm   rackPivotY = {:4.2f} cm   tieRodLength L = {:5.3f} cm".format(
            rack, travel, height, length),
        "OUTPUT rack' = {:+5.2f} cm   rackExcess = {:+5.2f} cm   c = {:+6.3f}   excess = {:+6.3f} cm".format(
            dg["clampedRack"], dg["rackExcess"], cosine, dg["excess"]),
        "OUTPUT steerAngle = {:+7.2f} deg   bumpSteer = {:+6.2f} deg".format(dg["steerAngle"], dg["bumpSteer"]),
        "CHECK |DG - formula| lengths {:.5f} cm  angles {:.5f} deg  | |S - T| - (L + excess) | {:.5f} cm"
        "  arm end {:.5f} cm  rod tip {:.5f} cm".format(value_error, angle_error, rod_error,
                                                       max(arm_error, inner_error), tip_error),
    ]
    for hud in names:
        cmds.headsUpDisplay(hud, refresh=True)
    ok = (value_error < 3e-3 and angle_error < 0.05 and arm_error < 5e-3 and inner_error < 5e-3
          and rod_error < 5e-3 and tip_error < 5e-3)
    return {"frame": frame, "presentation_stage": stage, "rack": rack, "travel": travel, "rackPivotY": height,
            "tieRodLength": length, "dg": dg, "expected": expected, "value_error": value_error,
            "angle_error_degrees": angle_error, "arm_error": arm_error, "inner_error": inner_error,
            "rod_error": rod_error, "tip_error": tip_error, "ok": ok}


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
        folder = recordVideo("TieRodSteering: タイロッドの舵とバンプステア", FRAMES, 24, panel,
                             lambda frame: evaluate_frame(frame, scene, owner, values, names),
                             ffmpeg=ffmpeg, width=1280, height=720)
        record = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        cmds.file(rename=str(folder / "tie-rod-steering.ma"))
        cmds.file(save=True, type="mayaAscii")
        (ROOT / ".maya-output/verification/latest-tie-rod-steering.json").write_text(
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
    directory = ROOT / ".maya-output/verification-gui" / datetime.now().strftime("tie-rod-steering-%Y%m%d-%H%M%S")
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

"""IrisDiaphragmの絞り(羽根・駆動リング)を専用Maya GUIで録画する検証デモ。

新規シーンを作るため、作業中のMayaへは送らない。専用GUIで ``main()`` を実行するか、
``python tools/demo_iris_diaphragm.py --launch`` で使い捨ての隔離GUIを起動して録画する。
"""

import argparse
import json
import math
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COUNT = 6
PIVOT = 4.0
FULL = 3.0
LEAST = 0.3
PIN = 1.5
FRAMES = 384
# (フレーム, stop, その区間の段階名)。区間の間は線形に補間する。
KEYS = [
    (0, 0.0, "1 FULL OPEN: stop = 0, aperture = maxRadius"),
    (24, 0.0, "2 CLOSE 2 STOPS: AREA 1/4, RADIUS 1/2. EVERY BLADE EDGE STAYS TANGENT TO THE ORANGE CIRCLE"),
    (72, 2.0, "3 CLOSE TO 4 STOPS: THE PINS SLIDE IN THE SLOTS AND TURN THE RING"),
    (120, 4.0, "4 CLOSE TO 6 STOPS"),
    (168, 6.0, "5 PAST THE MINIMUM (0.3 cm): STOPS, NEGATIVE EXCESS"),
    (216, 9.0, "6 BACK INSIDE THE RANGE"),
    (252, 3.0, "7 PAST FULL OPEN (3 cm): STOPS, POSITIVE EXCESS"),
    (300, -1.0, "8 BACK TO FULL OPEN"),
    (348, 0.0, "9 FULL OPEN"),
    (FRAMES, 0.0, "9 FULL OPEN"),
]


def parameters(frame):
    """フレームの(stop, 段階名)を返す。"""
    for start, end in zip(KEYS, KEYS[1:]):
        if frame <= end[0]:
            weight = (frame - start[0]) / float(end[0] - start[0])
            return start[1] + (end[1] - start[1]) * weight, start[2]
    return KEYS[-1][1], KEYS[-1][2]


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


def _shape(created, parent, group, translate):
    """作った形状をparentの下へ置き、色を付ける。"""
    from maya import cmds
    node = created[0]
    if parent:
        node = cmds.parent(node, parent, relative=True)[0]
    cmds.setAttr(node + ".translate", *translate)
    cmds.sets(node, edit=True, forceElement=group)
    return created


def buildScene():
    """検証シーンを作り、(panel, 部品の辞書, container, HUD値, HUD名)を返す。"""
    from maya import cmds
    from mlrig.setups import IrisDiaphragm
    cmds.file(new=True, force=True)
    cmds.currentUnit(angle="deg", linear="cm", time="film")
    base = cmds.createNode("transform", name="irisCenter_GRP")
    graph = IrisDiaphragm.create(base, count=COUNT, pivotRadius=PIVOT, maxRadius=FULL, minRadius=LEAST,
                                 pinDistance=PIN, name="irisDiaphragm")
    owner = graph.container
    blues = [_shader("bladeBlue", (0.12, 0.35, 0.95)), _shader("bladeLightBlue", (0.35, 0.6, 1.0))]
    green = _shader("ringGreen", (0.1, 0.7, 0.2))
    yellow = _shader("pinYellow", (1.0, 0.85, 0.1))
    white = _shader("pivotWhite", (0.95, 0.95, 0.95))
    orange = _shader("apertureOrange", (1.0, 0.45, 0.05))
    red = _shader("inputRed", (0.9, 0.12, 0.1))
    # 青(濃淡を交互)=羽根、緑=駆動リングと放射状の溝、黄=羽根のピン、白=支点(いずれも出力に追従)、
    # 橙=出力の開口の円(半径aperture)、赤=入力の段数が求める半径の円(止める前)。
    scene = {"blades": [], "ring": _follow("ring", owner)}
    for index in range(COUNT):
        blade = _follow("blade%d" % index, owner)
        scene["blades"].append(blade)
        # 縁はローカルの+X(y = 0)、板は縁から+Y(中心と反対の側)。重なりが見えるように少しずつZをずらす。
        _shape(cmds.polyCube(name="blade%d_GEO" % index, width=5.6, height=2.3, depth=0.02), blade,
               blues[index % 2], (2.5, 1.15, 0.02 * index))
        _shape(cmds.polySphere(name="pin%d_GEO" % index, radius=0.16), blade, yellow, (PIN, 0.0, 0.9))
        _shape(cmds.polySphere(name="pivot%d_GEO" % index, radius=0.2), blade, white, (0.0, 0.0, 0.9))
        # k枚目の溝は、リングのローカルで+Xから 360 k / count 度の放射線(半径2.3〜3.5)。
        slot = cmds.createNode("transform", name="slot%d_GRP" % index, parent=scene["ring"])
        cmds.setAttr(slot + ".rotateZ", 360.0 * index / COUNT)
        _shape(cmds.polyCube(name="slot%d_GEO" % index, width=1.2, height=0.1, depth=0.02), slot, green,
               (2.9, 0.0, 0.7))
    _shape(cmds.polyTorus(name="ring_GEO", axis=(0, 0, 1), radius=5.0, sectionRadius=0.12,
                         subdivisionsAxis=72), scene["ring"], green,
           (0.0, 0.0, 0.3))
    _shape(cmds.polyCube(name="ringMark_GEO", width=0.7, height=0.25, depth=0.1), scene["ring"], green,
           (5.45, 0.0, 0.3))
    circle = _shape(cmds.polyTorus(name="aperture_GEO", axis=(0, 0, 1), radius=FULL, sectionRadius=0.05,
                                   subdivisionsAxis=72), None, orange, (0.0, 0.0, 0.5))
    cmds.connectAttr(str(owner) + ".aperture", circle[1] + ".radius")
    request = _shape(cmds.polyTorus(name="request_GEO", axis=(0, 0, 1), radius=FULL, sectionRadius=0.03,
                                    subdivisionsAxis=72), None, red, (0.0, 0.0, 0.6))
    scene["request"] = request[1]
    camera, camera_shape = cmds.camera(name="irisCamera", orthographic=True)
    # 光軸(Zの正の側)から見る位置に固定する。左のHUDの文字と重ならないように、絵を右上へ寄せる。
    cmds.setAttr(camera + ".translate", -7.6, -1.6, 40.0)
    cmds.setAttr(camera_shape + ".orthographicWidth", 28.0)
    window = cmds.window("irisDiaphragmValidationWindow", title="IrisDiaphragm - aperture blades and the drive ring",
                         widthHeight=(1280, 760))
    pane = cmds.paneLayout(configuration="single")
    panel = cmds.modelPanel("irisDiaphragmValidationPanel", parent=pane, camera=camera, menuBarVisible=False)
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
    names = ["irisDiaphragmHUD{}".format(i) for i in range(len(values))]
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
    from mlrig.setups import IrisDiaphragm
    stop, stage = parameters(frame)
    owner.getPlug("stop").set(stop)
    raw = FULL * 2.0 ** (-0.5 * stop)
    # 赤の円は、段数が求める半径そのまま(止める前)。
    cmds.setAttr(scene["request"] + ".radius", raw)
    aperture, excess, bladeAngle, vertex, area, ringAngle, pinRadius = IrisDiaphragm.evaluate(
        stop, PIVOT, FULL, LEAST, PIN, COUNT)
    expected = {"aperture": aperture, "excess": excess, "vertexRadius": vertex, "pinRadius": pinRadius,
                "relativeArea": area, "bladeAngle": bladeAngle, "ringAngle": ringAngle}
    dg = {attr: owner.getPlug(attr).get() for attr in expected}
    value_error = max(abs(dg[attr] - expected[attr]) for attr in (
        "aperture", "excess", "vertexRadius", "pinRadius", "relativeArea"))
    angle_error = max(abs(dg[attr] - expected[attr]) for attr in ("bladeAngle", "ringAngle"))
    # 機構の条件(角度の式から独立): 中心からすべての羽根の縁の直線までの距離が開口の半径(縁が開口の円に接する)で、
    # ピン(羽根のローカルの(pinDistance, 0, 0))が駆動リングの放射状の溝の線の上にある。
    ring_inverse = om.MMatrix(cmds.getAttr(scene["ring"] + ".worldMatrix[0]")).inverse()
    tangent_error = slot_error = 0.0
    for index, blade in enumerate(scene["blades"]):
        matrix = om.MMatrix(cmds.getAttr(blade + ".worldMatrix[0]"))
        edge = om.MVector(1.0, 0.0, 0.0) * matrix
        tangent_error = max(tangent_error, abs((om.MVector(om.MPoint() * matrix) ^ edge).length() - dg["aperture"]))
        sector = 2.0 * math.pi * index / COUNT
        pin = om.MVector(om.MPoint(PIN, 0.0, 0.0) * matrix * ring_inverse)
        slot_error = max(slot_error, (pin ^ om.MVector(math.cos(sector), math.sin(sector), 0.0)).length())
    values[:] = [
        "BLUE = blades   GREEN = drive ring + slots   YELLOW = pins   WHITE = pivots (outputs)",
        "STAGE: " + stage,
        "ORANGE circle = aperture d (output)   RED circle = requested radius raw (input, before the limits)",
        "fixed: 6 blades   pivotRadius R = 4 cm   maxRadius = 3 cm   minRadius = 0.3 cm   pinDistance b = 1.5 cm",
        "raw = maxRadius * 2^(-stop/2)   d = clamp(raw, minRadius, maxRadius)   excess = raw - d",
        "phi = asin(d / R)   area = (d / maxRadius)^2   psi = atan2(-b d, R^2 - b sqrt(R^2 - d^2))",
        "INPUT stop = {:+5.2f}   raw = {:5.3f} cm   (2^-stop = {:6.4f})".format(stop, raw, 2.0 ** -stop),
        "OUTPUT d = {:5.3f} cm  excess = {:+6.3f} cm  area = {:6.4f}  phi = {:5.2f} deg  psi = {:+6.2f} deg".format(
            dg["aperture"], dg["excess"], dg["relativeArea"], dg["bladeAngle"], dg["ringAngle"]),
        "CHECK |DG - formula| {:.5f} cm {:.5f} deg  |edge to center - d| {:.5f} cm  pin off slot {:.5f} cm".format(
            value_error, angle_error, tangent_error, slot_error),
    ]
    for hud in names:
        cmds.headsUpDisplay(hud, refresh=True)
    ok = value_error < 2e-3 and angle_error < 0.05 and tangent_error < 5e-3 and slot_error < 5e-3
    return {"frame": frame, "presentation_stage": stage, "stop": stop, "raw": raw, "dg": dg, "expected": expected,
            "value_error": value_error, "angle_error_degrees": angle_error, "tangent_error": tangent_error,
            "slot_error": slot_error, "ok": ok}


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
        folder = recordVideo("IrisDiaphragm: 絞り羽根", FRAMES, 24, panel,
                             lambda frame: evaluate_frame(frame, scene, owner, values, names),
                             ffmpeg=ffmpeg, width=1280, height=720)
        record = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        cmds.file(rename=str(folder / "iris-diaphragm.ma"))
        cmds.file(save=True, type="mayaAscii")
        (ROOT / ".maya-output/verification/latest-iris-diaphragm.json").write_text(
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
    directory = ROOT / ".maya-output/verification-gui" / datetime.now().strftime("iris-diaphragm-%Y%m%d-%H%M%S")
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

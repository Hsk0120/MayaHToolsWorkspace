"""BellCrank(プッシュロッドとベルクランク)のクランクの角度・ダンパーの縮み・モーションレシオを専用Maya GUIで録画する検証デモ。

新規シーンを作るため、作業中のMayaへは送らない。専用GUIで ``main()`` を実行するか、
``python tools/demo_bell_crank.py --launch`` で使い捨ての隔離GUIを起動して録画する。
"""

import argparse
import json
import math
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IN = (2.0, 0.0)
OUT = (0.0, 2.0)
ROD = (3.0, -4.0)
DAMPER = (-4.0, 2.0)
LENGTH = math.sqrt(17.0)
REST = 4.0
LIMITS = (1.0, 1.0)
FRAMES = 396
# (フレーム, travel, その区間の段階名)。区間の間は線形に補間する。
KEYS = [
    (0, 0.0, "1 REST: travel = 0, crankAngle = 0, compression = 0, motionRatio = 1"),
    (24, 0.0, "2 ROD END UP (BUMP): THE PUSHROD TURNS THE CRANK, THE OTHER ARM SHORTENS THE DAMPER"),
    (72, 0.9, "3 FARTHER UP, PAST maxCompression (1 cm): compressionExcess > 0 (THE CRANK IS NOT STOPPED)"),
    (108, 1.6, "4 BACK TO REST: compressionExcess = 0"),
    (156, 0.0, "5 ROD END DOWN (DROOP): THE CRANK TURNS THE OTHER WAY, THE DAMPER EXTENDS (compression < 0)"),
    (204, -0.8, "6 FARTHER DOWN, PAST maxExtension (1 cm): compressionExcess < 0, motionRatio GROWS NEAR THE DEAD POINT"),
    (240, -1.25, "7 TOO FAR DOWN: THE PUSHROD CANNOT REACH THE ARM, rodExcess > 0, motionRatio = 0"),
    (288, -1.9, "8 BACK TO REST: THE PUSHROD REACHES THE ARM AGAIN, rodExcess = 0"),
    (348, 0.0, "9 REST"),
    (FRAMES, 0.0, "9 REST"),
]


def parameters(frame):
    """フレームの(travel, 段階名)を返す。"""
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


def _follow(name, plug):
    """行列の出力に追従するtransformを作る。"""
    from maya import cmds
    node = cmds.createNode("transform", name="output_{}_GRP".format(name))
    plug.connectTo(node + ".offsetParentMatrix")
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
    from mlrig.setups import BellCrank
    cmds.file(new=True, force=True)
    cmds.currentUnit(angle="deg", linear="cm", time="film")
    base = cmds.createNode("transform", name="rockerPivot_GRP")
    graph = BellCrank.create(base, inX=IN[0], inY=IN[1], outX=OUT[0], outY=OUT[1], rodX=ROD[0], rodY=ROD[1],
                             damperX=DAMPER[0], damperY=DAMPER[1], maxCompression=LIMITS[0],
                             maxExtension=LIMITS[1], name="bellCrank")
    owner = graph.container
    blue = _shader("crankBlue", (0.05, 0.15, 0.8))
    yellow = _shader("rodYellow", (1.0, 0.85, 0.1))
    orange = _shader("damperOrange", (1.0, 0.5, 0.1))
    green = _shader("mountGreen", (0.1, 0.7, 0.2))
    cyan = _shader("tipCyan", (0.1, 0.85, 0.9))
    white = _shader("fixedWhite", (0.95, 0.95, 0.95))
    purple = _shader("pistonPurple", (0.7, 0.25, 0.9))
    red = _shader("inputRed", (0.9, 0.12, 0.1), transparency=0.4)
    # 青=クランクの2本の腕(crankMatrix)、水色=腕の先(rodEndMatrix・damperEndMatrix)、紫=ダンパーのロッド
    # (damperMatrix の子で、translateX = damperLength)、黄=プッシュロッド(rodMatrix)、橙=ダンパーの筒(damperMatrix)、
    # 緑=プッシュロッドのサスペンション側の端(rodMatrixの原点)。いずれも出力。
    # 白=車体に固定の支点とダンパーの端、赤(半透明)=入力のプッシュロッドの端の高さ(travel)。
    scene = {}
    for role in ("crank", "rodEnd", "damperEnd", "rod", "damper"):
        scene[role] = _follow(role, owner.getPlug(role + "Matrix"))
    _box("crankIn_GEO", scene["crank"], blue, (math.hypot(*IN), 0.34, 0.3), (IN[0] / 2.0, IN[1] / 2.0, 0.0))
    _box("crankOut_GEO", scene["crank"], blue, (0.34, math.hypot(*OUT), 0.3), (OUT[0] / 2.0, OUT[1] / 2.0, 0.0))
    _box("rod_GEO", scene["rod"], yellow, (LENGTH, 0.16, 0.16), (LENGTH / 2.0, 0.0, 0.0))
    _box("damperBody_GEO", scene["damper"], orange, (3.0, 0.5, 0.5), (1.5, 0.0, 0.0))
    scene["piston"] = cmds.createNode("transform", name="damperRod_GRP", parent=scene["damper"])
    owner.getPlug("damperLength").connectTo(scene["piston"] + ".translateX")
    _box("damperRod_GEO", scene["piston"], purple, (3.0, 0.2, 0.2), (-1.5, 0.0, 0.0))
    for parent, mark, group in ((scene["rodEnd"], "rodEnd_GEO", cyan), (scene["damperEnd"], "damperEnd_GEO", cyan),
                                (scene["rod"], "rodMount_GEO", green)):
        sphere = cmds.polySphere(name=mark, radius=0.24)[0]
        cmds.parent(sphere, parent, relative=True)
        cmds.sets(sphere, edit=True, forceElement=group)
    _box("pivot_GEO", None, white, (0.7, 0.7, 0.16), (0.0, 0.0, -0.3))
    _box("damperMount_GEO", None, white, (0.9, 0.9, 0.16), (DAMPER[0], DAMPER[1], -0.4))
    scene["input"] = _box("inputHeight_GEO", None, red, (2.4, 0.16, 1.4), (ROD[0], ROD[1] - 0.3, 0.0))
    camera, camera_shape = cmds.camera(name="crankCamera", focalLength=38)
    # 機構の面(XY)を正面から見る位置に固定する。上下のHUDの文字と重ならないように、絵を画面の中央の帯へ収める。
    cmds.viewPlace(camera_shape, eyePoint=(-0.5, -0.15, 48.0), lookAt=(-0.5, -0.15, 0.0), upDirection=(0, 1, 0))
    window = cmds.window("bellCrankValidationWindow", title="BellCrank - pushrod, rocker and damper",
                         widthHeight=(1280, 760))
    pane = cmds.paneLayout(configuration="single")
    panel = cmds.modelPanel("bellCrankValidationPanel", parent=pane, camera=camera, menuBarVisible=False)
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
    names = ["bellCrankHUD{}".format(i) for i in range(len(values))]
    for existing in cmds.headsUpDisplay(listHeadsUpDisplays=True) or []:
        if cmds.headsUpDisplay(existing, query=True, section=True) in (0, 5):
            cmds.headsUpDisplay(existing, remove=True)
    for i, hud in enumerate(names):
        if cmds.headsUpDisplay(hud, exists=True):
            cmds.headsUpDisplay(hud, remove=True)
        # 上(section 0)に色の説明・段階・固定値・式の6行、下(section 5)に入力・出力・判定の4行。
        cmds.headsUpDisplay(hud, section=0 if i < 6 else 5, block=i if i < 6 else (len(values) - 1 - i),
                            blockSize="large", dataFontSize="large", command=lambda row=i: values[row])
    return panel, scene, owner, values, names


def _evaluate(travel):
    """式(Python版)の値を返す。"""
    from mlrig.setups import BellCrank
    return BellCrank.evaluate(travel, IN[0], IN[1], OUT[0], OUT[1], ROD[0], ROD[1], DAMPER[0], DAMPER[1], LENGTH, REST,
                              LIMITS[0], LIMITS[1])


def evaluate_frame(frame, scene, owner, values, names):
    """入力を更新し、DG出力を独立計算・機構の条件と比較した診断を返す。"""
    from maya import cmds
    from maya.api import OpenMaya as om
    travel, stage = parameters(frame)
    owner.getPlug("travel").set(travel)
    # 赤の板は入力のプッシュロッドの端の高さそのまま(緑の球がその上に乗る)。
    cmds.setAttr(scene["input"] + ".translateY", ROD[1] + travel - 0.3)
    expected = _evaluate(travel)
    dg = {attr: owner.getPlug(attr).get() for attr in expected}
    lengths = ("rodExcess", "damperLength", "compression", "compressionExcess")
    value_error = max(abs(dg[attr] - expected[attr]) for attr in lengths)
    angle_error = abs(dg["crankAngle"] - expected["crankAngle"])
    ratio_error = abs(dg["motionRatio"] - expected["motionRatio"]) / max(1.0, abs(expected["motionRatio"]))
    # motionRatio は縮みの上下動に対する微分。届く範囲では、式の縮みの中心差分と一致する(式の導出の確認)。
    step = 1e-6
    ahead, behind = _evaluate(travel + step), _evaluate(travel - step)
    slope_error = 0.0
    if max(abs(item["rodExcess"]) for item in (ahead, behind, expected)) < 1e-9 and abs(expected["motionRatio"]) < 20.0:
        slope = (ahead["compression"] - behind["compression"]) / (2.0 * step)
        slope_error = abs(expected["motionRatio"] - slope) / max(1.0, abs(slope))
    # 機構の条件(角度の式から独立): 腕の先(クランクの A0・B0)が rodEndMatrix・damperEndMatrix に一致し、ロッドの端が
    # (rodX, rodY + travel)にあり、両端の距離が rodLength + rodExcess で、ロッドの先(長さだけ先)と腕の先の間が
    # |rodExcess| だけ空く(届く範囲では一致する)。ダンパーのロッドの先(damperLength だけ先)が腕の先に一致する。
    matrices = {role: om.MMatrix(cmds.getAttr(node + ".worldMatrix[0]")) for role, node in scene.items()
                if role != "input"}
    rod_end = om.MPoint() * matrices["rodEnd"]
    damper_end = om.MPoint() * matrices["damperEnd"]
    mount = om.MPoint() * matrices["rod"]
    arm_error = max((om.MPoint(IN[0], IN[1], 0.0) * matrices["crank"] - rod_end).length(),
                    (om.MPoint(OUT[0], OUT[1], 0.0) * matrices["crank"] - damper_end).length())
    mount_error = (mount - om.MPoint(ROD[0], ROD[1] + travel, 0.0)).length()
    rod_error = abs((rod_end - mount).length() - (LENGTH + dg["rodExcess"]))
    tip_error = abs((om.MPoint(LENGTH, 0, 0) * matrices["rod"] - rod_end).length() - abs(dg["rodExcess"]))
    damper_error = max((om.MPoint() * matrices["piston"] - damper_end).length(),
                       abs((damper_end - om.MPoint(DAMPER[0], DAMPER[1], 0.0)).length() - dg["damperLength"]))
    values[:] = [
        "BLUE = crank (2 arms)  CYAN = arm ends  YELLOW = pushrod  ORANGE = damper body  PURPLE = damper rod"
        "  GREEN = pushrod end P (outputs)   WHITE = fixed pivot, damper mount D   RED = input height of P",
        "STAGE: " + stage,
        "fixed: arm ends A0 = (2, 0), B0 = (0, 2) cm   P0 = (3, -4) cm   D = (-4, 2) cm   rodLength L = 4.123 cm"
        "   restLength = 4 cm   maxCompression = maxExtension = 1 cm",
        "h = rodY + travel   rho = |(rodX, h)|   c = (s^2 + rho^2 - L^2) / (2 s rho)   c' = clamp(c, -1, 1)"
        "   crankAngle = atan2(inX h - inY rodX, inX rodX + inY h) + acos(c')",
        "A = Rz(angle) A0   B = Rz(angle) B0   damperLength = |B - D|   compression = restLength - damperLength"
        "   rodExcess = |A - P| - L",
        "compressionExcess = compression - clamp(compression, -maxExtension, maxCompression)"
        "   motionRatio = d compression / d travel = -(Dx By - Dy Bx) / damperLength * (Ay - h) / (rodX Ay - h Ax)",
        "INPUT travel = {:+5.2f} cm".format(travel),
        "OUTPUT crankAngle = {:+7.2f} deg   damperLength = {:6.3f} cm   compression = {:+6.3f} cm"
        "   compressionExcess = {:+6.3f} cm".format(
            dg["crankAngle"], dg["damperLength"], dg["compression"], dg["compressionExcess"]),
        "OUTPUT motionRatio = {:+7.3f}   rodExcess = {:+6.3f} cm".format(dg["motionRatio"], dg["rodExcess"]),
        "CHECK |DG - formula| lengths {:.5f} cm  angle {:.5f} deg  ratio {:.5f}  | ratio - d compression / d travel | {:.6f}"
        "  | |A - P| - (L + rodExcess) | {:.5f} cm  ends {:.5f} cm".format(
            value_error, angle_error, ratio_error, slope_error, rod_error,
            max(arm_error, mount_error, tip_error, damper_error)),
    ]
    for hud in names:
        cmds.headsUpDisplay(hud, refresh=True)
    ok = (value_error < 3e-3 and angle_error < 0.05 and ratio_error < 0.02 and slope_error < 1e-3
          and arm_error < 5e-3 and mount_error < 5e-3 and rod_error < 5e-3 and tip_error < 5e-3
          and damper_error < 5e-3)
    return {"frame": frame, "presentation_stage": stage, "travel": travel, "dg": dg, "expected": expected,
            "value_error": value_error, "angle_error_degrees": angle_error, "ratio_error": ratio_error,
            "slope_error": slope_error, "arm_error": arm_error, "mount_error": mount_error, "rod_error": rod_error,
            "tip_error": tip_error, "damper_error": damper_error, "ok": ok}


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
        folder = recordVideo("BellCrank: プッシュロッドとベルクランク", FRAMES, 24, panel,
                             lambda frame: evaluate_frame(frame, scene, owner, values, names),
                             ffmpeg=ffmpeg, width=1280, height=720)
        record = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        cmds.file(rename=str(folder / "bell-crank.ma"))
        cmds.file(save=True, type="mayaAscii")
        (ROOT / ".maya-output/verification/latest-bell-crank.json").write_text(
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
    directory = ROOT / ".maya-output/verification-gui" / datetime.now().strftime("bell-crank-%Y%m%d-%H%M%S")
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

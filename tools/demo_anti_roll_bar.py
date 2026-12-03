"""AntiRollBar(スタビライザー)の腕の角度・棒のねじれ・リンクを専用Maya GUIで録画する検証デモ。

新規シーンを作るため、作業中のMayaへは送らない。専用GUIで ``main()`` を実行するか、
``python tools/demo_anti_roll_bar.py --launch`` で使い捨ての隔離GUIを起動して録画する。
"""

import argparse
import json
import math
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HALF = 4.0
ARM = (0.0, -2.0)
MOUNT = (0.0, -1.5, -2.0)
LINK = 1.5
LIMIT = 30.0
COUNT = 9
FRAMES = 516
# (フレーム, leftTravel, rightTravel, その区間の段階名)。区間の間は線形に補間する。
KEYS = [
    (0, 0.0, 0.0, "1 RIDE HEIGHT: leftTravel = rightTravel = 0, both arms level, twist = 0"),
    (24, 0.0, 0.0, "2 BOTH WHEELS UP (HEAVE): THE LINKS PUSH BOTH ARMS UP, THE BAR ONLY TURNS, twist = 0"),
    (72, 1.0, 1.0, "3 BOTH WHEELS DOWN: THE BAR TURNS THE OTHER WAY, STILL NO TWIST"),
    (120, -1.0, -1.0, "4 BACK TO THE RIDE HEIGHT"),
    (156, 0.0, 0.0, "5 ROLL (LEFT UP, RIGHT DOWN): THE ARMS TURN OPPOSITE WAYS, THE BAR TWISTS UP TO maxTwist"),
    (204, 0.55, -0.55, "6 MORE ROLL, PAST maxTwist (30 deg): twistExcess > 0 (THE ARMS ARE NOT STOPPED)"),
    (240, 1.0, -1.0, "7 ROLL THE OTHER WAY (LEFT DOWN, RIGHT UP): NEGATIVE twist AND twistExcess"),
    (300, -1.0, 1.0, "8 BACK INSIDE THE RANGE: twistExcess = 0"),
    (336, 0.0, 0.0, "9 ONE WHEEL ONLY (LEFT UP): ONLY THE LEFT ARM TURNS, THE BAR TWISTS ALONG ITS LENGTH"),
    (372, 1.0, 0.0, "10 LEFT WHEEL BACK DOWN"),
    (408, 0.0, 0.0, "11 RIGHT WHEEL FAR DOWN: THE LINK CANNOT REACH THE ARM, rightExcess > 0"),
    (444, 0.0, -2.2, "12 BACK TO THE RIDE HEIGHT: THE LINK REACHES THE ARM AGAIN, rightExcess = 0"),
    (492, 0.0, 0.0, "13 RIDE HEIGHT"),
    (FRAMES, 0.0, 0.0, "13 RIDE HEIGHT"),
]


def parameters(frame):
    """フレームの(leftTravel, rightTravel, 段階名)を返す。"""
    for start, end in zip(KEYS, KEYS[1:]):
        if frame <= end[0]:
            weight = (frame - start[0]) / float(end[0] - start[0])
            return (start[1] + (end[1] - start[1]) * weight, start[2] + (end[2] - start[2]) * weight, start[3])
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
    from mlrig.setups import AntiRollBar
    cmds.file(new=True, force=True)
    cmds.currentUnit(angle="deg", linear="cm", time="film")
    base = cmds.createNode("transform", name="barCenter_GRP")
    graph = AntiRollBar.create(base, halfWidth=HALF, armY=ARM[0], armZ=ARM[1], mountX=MOUNT[0], mountY=MOUNT[1],
                               mountZ=MOUNT[2], maxTwist=LIMIT, count=COUNT, name="antiRollBar")
    owner = graph.container
    blue = _shader("barBlue", (0.15, 0.4, 1.0))
    dark = _shader("armBlue", (0.08, 0.2, 0.75))
    yellow = _shader("linkYellow", (1.0, 0.85, 0.1))
    green = _shader("mountGreen", (0.1, 0.7, 0.2))
    cyan = _shader("tipCyan", (0.1, 0.85, 0.9))
    white = _shader("fixedWhite", (0.95, 0.95, 0.95))
    red = _shader("inputRed", (0.9, 0.12, 0.1), transparency=0.4)
    # 青=棒の途中(barMatrix。上へ出た節でねじれが見える)と左右の腕(armMatrix)、水色=腕の先(tipMatrix)、
    # 黄=リンク(linkMatrix)、緑=リンクのサスペンション側の端(linkMatrixの原点)。いずれも出力。
    # 白=車体に固定のブッシュ、赤(半透明)=入力の車輪の高さ(leftTravel・rightTravel)。
    scene = {}
    step = 2.0 * HALF / (COUNT - 1)
    for index in range(COUNT):
        section = _follow("bar{}".format(index), owner.getPlug("barMatrix")[index])
        scene["bar{}".format(index)] = section
        _box("bar{}_GEO".format(index), section, blue, (step * 0.92, 0.3, 0.3), (0.0, 0.0, 0.0))
        _box("barFin{}_GEO".format(index), section, cyan, (0.12, 0.9, 0.12), (0.0, 0.55, 0.0))
    for side, sign in (("left", 1.0), ("right", -1.0)):
        for role in ("Arm", "Tip", "Link"):
            scene[side + role] = _follow(side + role, owner.getPlug(side + role + "Matrix"))
        _box(side + "Arm_GEO", scene[side + "Arm"], dark, (0.3, 0.3, abs(ARM[1])), (0.0, 0.0, ARM[1] / 2.0))
        _box(side + "Link_GEO", scene[side + "Link"], yellow, (LINK, 0.16, 0.16), (LINK / 2.0, 0.0, 0.0))
        for parent, mark, group in ((scene[side + "Tip"], "TipEnd_GEO", cyan), (scene[side + "Link"], "MountEnd_GEO", green)):
            sphere = cmds.polySphere(name=side + mark, radius=0.22)[0]
            cmds.parent(sphere, parent, relative=True)
            cmds.sets(sphere, edit=True, forceElement=group)
        _box(side + "Bushing_GEO", None, white, (0.5, 0.75, 0.75), (sign * HALF * 0.6, 0.0, 0.0))
        scene[side + "Input"] = _box(side + "InputWheel_GEO", None, red, (2.2, 0.18, 1.6),
                                     (sign * (HALF + MOUNT[0] + 1.25), MOUNT[1], MOUNT[2]))
    camera, camera_shape = cmds.camera(name="barCamera", focalLength=38)
    # 車の後ろ・斜め上から、腕(後ろ向き)の上下と棒のねじれが見える位置に固定する。上下のHUDの文字と重ならないように、
    # 絵を画面の中央の帯へ小さめに収める(左の車輪 +X が画面の左)。
    cmds.viewPlace(camera_shape, eyePoint=(9.0, 6.5, -20.0), lookAt=(2.2, 0.15, -1.0), upDirection=(0, 1, 0))
    window = cmds.window("antiRollBarValidationWindow", title="AntiRollBar - bar, two arms and drop links",
                         widthHeight=(1280, 760))
    pane = cmds.paneLayout(configuration="single")
    panel = cmds.modelPanel("antiRollBarValidationPanel", parent=pane, camera=camera, menuBarVisible=False)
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
    names = ["antiRollBarHUD{}".format(i) for i in range(len(values))]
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


def evaluate_frame(frame, scene, owner, values, names):
    """入力を更新し、DG出力を独立計算・機構の条件と比較した診断を返す。"""
    from maya import cmds
    from maya.api import OpenMaya as om
    from mlrig.setups import AntiRollBar
    left, right, stage = parameters(frame)
    owner.getPlug("leftTravel").set(left)
    owner.getPlug("rightTravel").set(right)
    # 赤の板は入力の車輪の高さそのまま。
    cmds.setAttr(scene["leftInput"] + ".translateY", MOUNT[1] + left)
    cmds.setAttr(scene["rightInput"] + ".translateY", MOUNT[1] + right)
    expected = AntiRollBar.evaluate(left, right, ARM[0], ARM[1], MOUNT[0], MOUNT[1], MOUNT[2], LINK, LIMIT)
    dg = {attr: owner.getPlug(attr).get() for attr in expected}
    lengths = ("leftExcess", "rightExcess")
    value_error = max(abs(dg[attr] - expected[attr]) for attr in lengths)
    angle_error = max(abs(dg[attr] - expected[attr]) for attr in expected if attr not in lengths)
    # 機構の条件(角度の式から独立): 腕の先(腕の(0, armY, armZ))が tipMatrix に一致し、リンクの端が
    # (±(halfWidth + mountX), mountY + travel, mountZ)にあり、両端の距離が linkLength + excess で、リンクの先
    # (長さだけ先)と腕の先の間が |excess| だけ空く(届く範囲では一致する)。
    arm_error = mount_error = rod_error = tip_error = 0.0
    for side, sign, travel in (("left", 1.0, left), ("right", -1.0, right)):
        matrices = {role: om.MMatrix(cmds.getAttr(scene[side + role] + ".worldMatrix[0]"))
                    for role in ("Arm", "Tip", "Link")}
        tip = om.MPoint() * matrices["Tip"]
        mount = om.MPoint() * matrices["Link"]
        arm_error = max(arm_error, (om.MPoint(0.0, ARM[0], ARM[1]) * matrices["Arm"] - tip).length())
        mount_error = max(mount_error, (mount - om.MPoint(sign * (HALF + MOUNT[0]), MOUNT[1] + travel,
                                                          MOUNT[2])).length())
        rod_error = max(rod_error, abs((tip - mount).length() - (LINK + dg[side + "Excess"])))
        tip_error = max(tip_error, abs((om.MPoint(LINK, 0, 0) * matrices["Link"] - tip).length()
                                       - abs(dg[side + "Excess"])))
    # 棒の途中: 上向きの節の角度が、右の角度から左の角度へ線形に変わる。
    bar_error = 0.0
    for index in range(COUNT):
        ratio = index / float(COUNT - 1)
        up = om.MVector(0, 1, 0) * om.MMatrix(cmds.getAttr(scene["bar{}".format(index)] + ".worldMatrix[0]"))
        wanted = math.radians((1.0 - ratio) * dg["rightAngle"] + ratio * dg["leftAngle"])
        bar_error = max(bar_error, abs(math.degrees(math.atan2(
            math.sin(math.atan2(up.z, up.y) - wanted), math.cos(math.atan2(up.z, up.y) - wanted)))))
    values[:] = [
        "BLUE = bar sections + arms  CYAN = fins on the bar (twist), arm ends  YELLOW = drop links"
        "  GREEN = link ends on the suspension (outputs)   WHITE = bushings   RED = input wheel heights",
        "STAGE: " + stage,
        "fixed: arm end = (0, 0, -2) cm on the arm (s = 2)   link end M0 = (0, -1.5, -2) cm   linkLength L = 1.5 cm"
        "   halfWidth = 4 cm   maxTwist = 30 deg",
        "each side: h = mountY + travel   rho = sqrt(h^2 + mountZ^2)   c = (s^2 + rho^2 + mountX^2 - L^2) / (2 s rho)"
        "   c' = clamp(c, -1, 1)",
        "beta = atan2(armY mountZ - armZ h, armY h + armZ mountZ)   angle = beta + acos(c') (about +X, + = arm end up)"
        "   excess = |arm end - M| - L",
        "twist = leftAngle - rightAngle   barAngle = (leftAngle + rightAngle) / 2"
        "   twistExcess = twist - clamp(twist, -maxTwist, maxTwist)",
        "INPUT leftTravel = {:+5.2f} cm   rightTravel = {:+5.2f} cm".format(left, right),
        "OUTPUT leftAngle = {:+7.2f} deg   rightAngle = {:+7.2f} deg   barAngle = {:+7.2f} deg"
        "   leftExcess = {:+6.3f} cm   rightExcess = {:+6.3f} cm".format(
            dg["leftAngle"], dg["rightAngle"], dg["barAngle"], dg["leftExcess"], dg["rightExcess"]),
        "OUTPUT twist = {:+7.2f} deg   twistExcess = {:+7.2f} deg".format(dg["twist"], dg["twistExcess"]),
        "CHECK |DG - formula| lengths {:.5f} cm  angles {:.5f} deg  | |tip - M| - (L + excess) | {:.5f} cm"
        "  arm end {:.5f} cm  link tip {:.5f} cm  bar {:.4f} deg".format(
            value_error, angle_error, rod_error, max(arm_error, mount_error), tip_error, bar_error),
    ]
    for hud in names:
        cmds.headsUpDisplay(hud, refresh=True)
    ok = (value_error < 3e-3 and angle_error < 0.05 and arm_error < 5e-3 and mount_error < 5e-3
          and rod_error < 5e-3 and tip_error < 5e-3 and bar_error < 0.05)
    return {"frame": frame, "presentation_stage": stage, "leftTravel": left, "rightTravel": right, "dg": dg,
            "expected": expected, "value_error": value_error, "angle_error_degrees": angle_error,
            "arm_error": arm_error, "mount_error": mount_error, "rod_error": rod_error, "tip_error": tip_error,
            "bar_error_degrees": bar_error, "ok": ok}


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
        folder = recordVideo("AntiRollBar: スタビライザーの腕とねじれ", FRAMES, 24, panel,
                             lambda frame: evaluate_frame(frame, scene, owner, values, names),
                             ffmpeg=ffmpeg, width=1280, height=720)
        record = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        cmds.file(rename=str(folder / "anti-roll-bar.ma"))
        cmds.file(save=True, type="mayaAscii")
        (ROOT / ".maya-output/verification/latest-anti-roll-bar.json").write_text(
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
    directory = ROOT / ".maya-output/verification-gui" / datetime.now().strftime("anti-roll-bar-%Y%m%d-%H%M%S")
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

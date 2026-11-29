マクファーソン・ストラット(MacPhersonStrut)
=============================================

``mlrig.setups.MacPhersonStrut`` は、乗用車の前輪に多いマクファーソン・ストラット式サスペンションを、
車輪の上下動 ``travel`` 1つで動かします。ロワアーム(車体側の支点のまわりに回る腕)、ストラット(車体側の上の取り付け点から
ボールジョイントを向いて伸び縮みするダンパー)、ナックル(ストラットの筒に固定され、車輪を支える部品)のワールド行列と、
ストラットの長さ・縮み、キャンバー(車輪の傾き)の変化、車輪の横への動きを出力します。
車輪を上下させても、アームの先とストラットの下端がボールジョイントから離れません。
Maya標準ノードのみで構築し、エクスプレッション・独自プラグイン・フレームごとのPythonは使いません。

.. code-block:: python

   from mlrig.setups import MacPhersonStrut

   graph = MacPhersonStrut.create("armPivot_L", armLength=4.0, topX=3.0, topY=6.0, bump=1.5, droop=1.5,
                                  restTravel=-0.5, name="frontSuspension_L")
   owner = graph.container
   # ワールド直下(または親の変換がidentity)でTRSがidentityのtransformの、offsetParentMatrixへ接続する
   owner.getPlug("armMatrix").connectTo("lowerArm_L.offsetParentMatrix")
   owner.getPlug("knuckleMatrix").connectTo("knuckle_L.offsetParentMatrix")   # 車輪はナックルの子にする
   owner.getPlug("strutMatrix").connectTo("strutUpper_L.offsetParentMatrix")
   # ストラットの下の筒は、上の筒の子にして translateY へ -strutLength を入れるとボールジョイントに届く
   owner.getPlug("travel").set(1.0)    # 車輪が1cm上がる(縮む)

車輪の回転は :doc:`wheel_roll` 、舵は :doc:`ackermann_steering` 、ばねは :doc:`coil_spring` (両端をストラットの
上の取り付け点とナックル側の受け皿に置く)、ドライブシャフトは :doc:`tripod_joint` ・ :doc:`constant_velocity_joint` と
組み合わせます。両端が互いを向くだけのシリンダーは :doc:`piston` 、上下2本のアームを持つ形(ダブルウィッシュボーン)は
:doc:`four_bar_linkage` で組めます。

引数
----

* ``base``: 土台のtransform。原点がロワアームの車体側の支点、+Xが車輪の側、+Yが上、Zがアームの回転軸(車の前後)です。
  Noneならワールド原点。
* ``armLength``: ロワアームの長さ ``a`` (支点からボールジョイントまで。cm)。既定は4。
* ``topX`` ・ ``topY``: ストラットの上の取り付け点 ``T`` の位置(土台の空間。cm)。既定は(3, 6)。
* ``bump``: 上への上下動の限界(cm)。既定は1.5。
* ``droop``: 下への上下動の限界(cm)。既定は1.5。
* ``restTravel``: 基準の姿勢(車高)の上下動 ``t0`` (cm)。この姿勢でナックルが土台と同じ向きになり、
  ``camber`` ・ ``compression`` ・ ``scrub`` が0になります。既定は0(アームが水平)。

``travel`` ・ ``armLength`` ・ ``strutTopX`` ・ ``strutTopY`` ・ ``bump`` ・ ``droop`` ・ ``restTravel`` はcontainerの
アトリビュートとして、生成後も変更・アニメーションできます。

計算式
------

土台の空間で、ロワアームの支点 ``O = (0, 0)`` 、ストラットの上の取り付け点 ``T = (Tx, Ty)`` とします。
``travel`` はボールジョイントの高さ(アームが水平の高さが0、上が正)です。

1. 止めた上下動 ``t = clamp(travel, -min(droop, 0.98 a), min(bump, 0.98 a))`` 、超えた量 ``excess = travel - t``
2. ボールジョイント ``P = (sqrt(a² - t²), t)`` (半径 ``a`` の円の上で、高さが ``t`` の点)
3. アームの角度 ``θ = atan2(t, P.x)``
4. ストラットの長さ ``L = |T - P|`` 、傾き ``φ = atan2(-(Tx - P.x), Ty - t)`` (+Yから、Z軸まわり。上が内へ倒れると正)
5. 基準の姿勢 ``P0 = (sqrt(a² - t0²), t0)`` でも同じ式で ``L0`` ・ ``φ0`` を求める
6. ``compression = L0 - L`` (縮むと正)、 ``camber = φ0 - φ`` (車輪の上が外(+X)へ倒れると正)、
   ``scrub = P.x - P0.x`` (ボールジョイントが外へ動くと正)
7. 出力(行ベクトル規約): ``arm = R_z(θ) · base`` 、 ``knuckle = R_z(φ - φ0) · T(P.x, t, 0) · base`` 、
   ``strut = R_z(φ) · T(Tx, Ty, 0) · base``

ナックルはストラットの筒に固定されているので、ストラットの傾きの変化 ``φ - φ0`` だけ回ります。
アームが外下がりの車高(``restTravel < 0``)では、縮むとボールジョイントが外へ出て、車輪の上が内へ倒れます(負のキャンバー)。
アームが水平を過ぎるとボールジョイントが内へ戻り、キャンバーも戻ります。車輪を真上・真下へだけ動かすことはできず、
傾きか横への動きが必ず付きます(この形式の性質です)。

出力
----

* ``armMatrix``: ロワアームのワールド行列。原点が支点、ローカル ``(armLength, 0, 0)`` がボールジョイントです。
* ``knuckleMatrix``: ナックルのワールド行列。原点がボールジョイントで、基準の姿勢のとき土台と同じ向きです。
* ``strutMatrix``: ストラットのワールド行列。原点が上の取り付け点で、ローカル ``(0, -strutLength, 0)`` がボールジョイントです。
* ``clampedTravel``: 限界で止めた上下動。 ``excess``: 超えた量(上へ超えると正、下へ超えると負、範囲内は0)。
* ``ballJointX``: ボールジョイントのX。 ``scrub``: 基準の姿勢からの横への動き。
* ``strutLength``: ストラットの長さ ``L`` 。 ``compression``: 基準の姿勢からの縮み。
* ``armAngle``: アームの角度 ``θ`` 。 ``strutAngle``: ストラットの傾き ``φ`` 。 ``camber``: キャンバーの変化。

長さはUIの長さの単位、角度はUIの角度の単位で表示されます(内部はcm・radianで、自動の unitConversion は作りません)。

制限
----

* 車を前から見た面(土台のXY)の中の動きだけです。キャスター(ストラットの前後の傾き)・舵でのキャンバーの変化・
  トー(車輪の向き)の変化・アームのブッシュのたわみは扱いません。舵は、ナックルの子のtransformをストラットの軸
  (ボールジョイントと上の取り付け点を結ぶ線)のまわりに回して与えます。
* ストラットの行程(最短・最長の長さ)では止めません。 ``bump`` ・ ``droop`` を行程に合わせて決めてください。
  上の取り付け点がボールジョイントに重なる配置(``strutLength`` が0)は傾きが決まりません。
* 上下動は ``±0.98 × armLength`` でも止めます(アームが真上・真下を向くと横の位置が決まらないため)。
* ``camber`` は基準の姿勢からの変化です。車の静的なキャンバーは、ナックルの子の車輪の向きで与えます。
* 反対側の車輪は、土台を車体の中心に対して180度回して(+Xを外へ向けて)もう1つ作ります。土台の負・非一様scaleは対象外です。
* 出力は土台のワールド行列を含むので、変換を持つ親の下のtransformへ接続すると二重変換になります。

テスト
------

``mlrig/__tests__/inMaya/unit/setups/test_macPhersonStrut.py`` (``setups`` スイート)で、移動・回転した土台について、
値が式と一致すること、ボールジョイントが半径 ``armLength`` の円の上にあり高さが止めた上下動であること、
アームの先とストラットの下端がボールジョイントに一致すること、基準の姿勢で上の取り付け点を向いていたナックル上の向きが
常に取り付け点を向くこと(筒に固定。角度の式から独立な条件)、 ``camber`` がナックルの傾きと一致すること、
限界の外で止まり戻すと元へ戻ること、基準の姿勢の変更、アームが外下がりのときのキャンバーの向き、生成後の寸法の変更、
土台の移動、UIの単位がradian・meterの場合、引数の検査、生成のUndoを確かめます。Maya 2027で確認しています。

検証動画
--------

``tools/demo_macpherson_strut.py`` は、新規シーンにロワアーム(緑)・ストラット(黄=上の筒、橙=下のロッド)・ナックルと車輪(青)、
入力の上下動の高さを示す輪(赤・半透明)を車の前から見る構図で作り、式と毎フレームの入力値・DG出力をHUDに表示して録画します。
基準の姿勢→縮む(バンプ)→伸びる(リバウンド)→バンプの限界を超えて止まり ``excess`` が正になる→範囲へ戻す→
リバウンドの限界を超えて止まり ``excess`` が負になる→基準の姿勢へ戻る、を記録します。
各フレームで、DGの値が式と一致すること、アームの先・ストラットの下端がボールジョイントに一致すること、
ナックルが筒に固定されていることを判定します。

新規シーンを作るため、作業中のMayaへは送りません。次のコマンドは隔離した使い捨てのMaya 2027 GUIを起動して録画し、
終了後に閉じます。結果は ``.maya-output/verification/<実行ID>/`` (``verification.mp4`` ・ ``result.json`` ・
``macpherson-strut.ma``)に保存し、最新のフォルダーを ``latest-macpherson-strut.json`` に記録します。

.. code-block:: powershell

   $env:MAYA_VERIFICATION_FFMPEG = "C:/path/to/ffmpeg.exe"
   python tools\demo_macpherson_strut.py --launch

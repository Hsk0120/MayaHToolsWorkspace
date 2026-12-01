ダブルウィッシュボーン(DoubleWishbone)
=======================================

``mlrig.setups.DoubleWishbone`` は、上下2本のアームで車輪を支えるダブルウィッシュボーン式サスペンションを、
車輪の上下動 ``travel`` 1つで動かします。ロワアーム・アッパーアーム(車体側の支点のまわりに回る腕)と、
ナックル(2本のアームの先のボールジョイントをつなぎ、車輪を支える部品)のワールド行列と、
キャンバー(車輪の傾き)の変化、車輪の横への動きを出力します。
車輪を上下させても、2本のアームの先がナックルの両端のボールジョイントから離れません。
Maya標準ノードのみで構築し、エクスプレッション・独自プラグイン・フレームごとのPythonは使いません。

.. code-block:: python

   from mlrig.setups import DoubleWishbone

   graph = DoubleWishbone.create("lowerArmPivot_L", lowerLength=4.0, upperLength=3.0, knuckleLength=3.0,
                                 upperX=1.0, upperY=2.6, bump=1.5, droop=1.5, restTravel=-0.5,
                                 name="frontSuspension_L")
   owner = graph.container
   # ワールド直下(または親の変換がidentity)でTRSがidentityのtransformの、offsetParentMatrixへ接続する
   owner.getPlug("lowerArmMatrix").connectTo("lowerArm_L.offsetParentMatrix")
   owner.getPlug("upperArmMatrix").connectTo("upperArm_L.offsetParentMatrix")
   owner.getPlug("knuckleMatrix").connectTo("knuckle_L.offsetParentMatrix")   # 車輪はナックルの子にする
   owner.getPlug("travel").set(1.0)    # 車輪が1cm上がる(縮む)

:doc:`macpherson_strut` はストラット(ダンパー)がナックルの向きを決めますが、こちらは上下のアームの長さと支点の位置が
ナックルの向きを決めます。アームの角度を入力にして一般の四節リンクを解く仕組みは :doc:`four_bar_linkage` 、
車輪の回転は :doc:`wheel_roll` 、舵は :doc:`ackermann_steering` 、ばねとダンパーは :doc:`coil_spring` ・ :doc:`piston`
(両端を車体とロワアームの上の点に置く)、ドライブシャフトは :doc:`tripod_joint` ・ :doc:`constant_velocity_joint` と
組み合わせます。

引数
----

* ``base``: 土台のtransform。原点がロワアームの車体側の支点、+Xが車輪の側、+Yが上、Zがアームの回転軸(車の前後)です。
  Noneならワールド原点。
* ``lowerLength``: ロワアームの長さ ``a`` (支点からロワ側のボールジョイントまで。cm)。既定は4。
* ``upperLength``: アッパーアームの長さ ``b`` (支点からアッパー側のボールジョイントまで。cm)。既定は3。
* ``knuckleLength``: ナックルの長さ ``c`` (2つのボールジョイントの間隔。cm)。既定は3。
* ``upperX`` ・ ``upperY``: アッパーアームの車体側の支点 ``U`` の位置(土台の空間。cm)。既定は(1.0, 2.6)。
* ``bump``: 上への上下動の限界(cm)。既定は1.5。
* ``droop``: 下への上下動の限界(cm)。既定は1.5。
* ``restTravel``: 基準の姿勢(車高)の上下動 ``t0`` (cm)。この姿勢でナックルが土台と同じ向きになり、
  ``camber`` ・ ``scrub`` が0になります。既定は0(ロワアームが水平)。基準の姿勢で組み立てられない寸法は ``ValueError`` です。

``travel`` ・ ``lowerLength`` ・ ``upperLength`` ・ ``knuckleLength`` ・ ``upperPivotX`` ・ ``upperPivotY`` ・ ``bump`` ・
``droop`` ・ ``restTravel`` はcontainerのアトリビュートとして、生成後も変更・アニメーションできます。

計算式
------

土台の空間で、ロワアームの支点 ``O = (0, 0)`` 、アッパーアームの支点 ``U = (Ux, Uy)`` とします。
``travel`` はロワ側のボールジョイントの高さ(ロワアームが水平の高さが0、上が正)です。

1. 止めた上下動 ``t = clamp(travel, -min(droop, 0.98 a), min(bump, 0.98 a))`` 、超えた量 ``excess = travel - t``
2. ロワ側のボールジョイント ``P = (sqrt(a² - t²), t)`` (半径 ``a`` の円の上で、高さが ``t`` の点)、
   ロワアームの角度 ``θ = atan2(t, P.x)``
3. ``d = |U - P|`` 、 ``d' = clamp(d, max(|b - c|, 0.001), b + c)`` 、 ``linkExcess = d - d'``
4. ``m = (d'² + c² - b²) / (2 d')`` 、 ``h = sqrt(c² - m²)`` 、 ``ê = (U - P) / d``
5. ナックルの向き ``k = m ê + h (ê.y, -ê.x)`` 、アッパー側のボールジョイント ``Q = P + k``
   (``U`` を中心とする半径 ``b`` の円と、 ``P`` を中心とする半径 ``c`` の円の交点のうち、 ``P`` から ``U`` を見て右のもの)
6. ナックルの傾き ``φ = atan2(-k.x, k.y)`` (+Yから、Z軸まわり。上が内へ倒れると正)、
   アッパーアームの角度 ``ψ = atan2(Q.y - Uy, Q.x - Ux)``
7. 基準の姿勢 ``t0`` でも同じ式で ``P0`` ・ ``φ0`` を求め、 ``camber = φ0 - φ`` (車輪の上が外(+X)へ倒れると正)、
   ``scrub = P.x - P0.x`` (ロワ側のボールジョイントが外へ動くと正)
8. 出力(行ベクトル規約): ``lowerArm = R_z(θ) · base`` 、 ``upperArm = R_z(ψ) · T(Ux, Uy, 0) · base`` 、
   ``knuckle = R_z(φ - φ0) · T(P.x, t, 0) · base``

アッパーアームがロワアームより短く、車体側の支点がボールジョイントより低い(外上がりの)配置では、縮む(バンプ)ほど
車輪の上が内へ倒れます(負のキャンバー。コーナーで外側の車輪のタイヤを路面に立てるための、この形式の特徴です)。
アッパーアームが外下がりの配置では、水平を過ぎるまで逆に外へ倒れます。上下のアームが同じ長さで平行(平行四辺形)なら、
上下してもナックルは傾きません。

出力
----

* ``lowerArmMatrix``: ロワアームのワールド行列。原点が支点、ローカル ``(lowerLength, 0, 0)`` がロワ側のボールジョイントです。
* ``upperArmMatrix``: アッパーアームのワールド行列。原点がアッパーアームの支点、ローカル ``(upperLength, 0, 0)`` が
  アッパー側のボールジョイントです。
* ``knuckleMatrix``: ナックルのワールド行列。原点がロワ側のボールジョイントで、基準の姿勢のとき土台と同じ向きです。
* ``clampedTravel``: 限界で止めた上下動。 ``excess``: 超えた量(上へ超えると正、下へ超えると負、範囲内は0)。
* ``ballJointX``: ロワ側のボールジョイントのX。 ``scrub``: 基準の姿勢からの横への動き。
* ``upperJointX`` ・ ``upperJointY``: アッパー側のボールジョイント ``Q`` の位置(土台の空間)。
* ``linkExcess``: 2つの円が交わらないときの距離の過不足(届かないと正、近すぎると負、組み立てられる範囲は0)。
* ``lowerArmAngle``: ロワアームの角度 ``θ`` 。 ``upperArmAngle``: アッパーアームの角度 ``ψ`` 。
  ``knuckleAngle``: ナックルの傾き ``φ`` 。 ``camber``: キャンバーの変化。

長さはUIの長さの単位、角度はUIの角度の単位で表示されます(内部はcm・radianで、自動の unitConversion は作りません)。

制限
----

* 車を前から見た面(土台のXY)の中の動きだけです。キャスター・アンチダイブ(アームの軸の前後の傾き)・舵でのキャンバーの
  変化・トー(車輪の向き)の変化・アームのブッシュのたわみは扱いません。舵は、ナックルの子のtransformを
  2つのボールジョイントを結ぶ線(キングピン軸)のまわりに回して与えます。
* ``linkExcess`` が0でないとき(寸法と上下動の組み合わせで組み立てられないとき)は、ナックルは長さを保ったまま
  アッパーアームの支点の方(届かないとき)か反対(近すぎるとき)を向き、アッパーアームは ``Q`` を向きますが先は一致しません。
  ``bump`` ・ ``droop`` を、 ``linkExcess`` が0の範囲に収まるように決めてください。
* 交点は ``P`` から ``U`` を見て右の側に固定です(通常の配置で、アッパー側のボールジョイントが車輪の側)。反対の側の解は選べません。
* アッパーアームの支点がロワ側のボールジョイントに重なる配置(``d`` が0)は、ナックルの向きが決まりません。
* 上下動は ``±0.98 × lowerLength`` でも止めます(アームが真上・真下を向くと横の位置が決まらないため)。
* 瞬間中心(2本のアームの延長線の交点)・ロールセンターは出力しません(アームが平行のとき交点が無限遠になるため)。
* ``camber`` は基準の姿勢からの変化です。車の静的なキャンバーは、ナックルの子の車輪の向きで与えます。
* 反対側の車輪は、土台を車体の中心に対して180度回して(+Xを外へ向けて)もう1つ作ります。土台の負・非一様scaleは対象外です。
* 出力は土台のワールド行列を含むので、変換を持つ親の下のtransformへ接続すると二重変換になります。
* 計算は単精度のノード(multiplyDivide・plusMinusAverage)を通るので、長さの誤差は 0.001 cm 程度です。

テスト
------

``mlrig/__tests__/inMaya/unit/setups/test_doubleWishbone.py`` (``setups`` スイート)で、移動・回転した土台について、
値が式と一致すること、ロワ側のボールジョイントが半径 ``lowerLength`` の円の上にあり高さが止めた上下動であること、
2つのボールジョイントの間隔が常に ``knuckleLength`` であること、アッパーアームの先がアッパー側のボールジョイントに
一致し長さが ``upperLength`` であること、基準の姿勢でアッパー側のボールジョイントを向いていたナックル上の向きが
常にそこを向くこと(角度の式から独立な条件)、 ``camber`` がナックルの傾きと一致すること、平行四辺形ではキャンバーが
変わらないこと、アッパーアームが短く外上がりだと縮むほど負のキャンバーになること、限界の外で止まり戻すと元へ戻ること、
届かない・近すぎる配置の ``linkExcess`` 、基準の姿勢の変更、生成後の寸法の変更、土台の移動、
UIの単位がradian・meterの場合、引数の検査、生成のUndoを確かめます。Maya 2027で確認しています。

検証動画
--------

``tools/demo_double_wishbone.py`` は、新規シーンにロワアーム(緑)・アッパーアーム(黄)・ナックルと車輪(青)、
入力の上下動の高さを示す輪(赤・半透明)を車の前から見る構図で作り、式と毎フレームの入力値・DG出力をHUDに表示して録画します。
基準の姿勢→縮む(バンプ)→伸びる(リバウンド)→バンプの限界を超えて止まり ``excess`` が正になる→範囲へ戻す→
リバウンドの限界を超えて止まり ``excess`` が負になる→アッパーアームの支点を上げて届かなくし ``linkExcess`` が正になる→
支点を戻す→アッパーアームをロワアームと同じ長さ・平行にしてキャンバーが
変わらないことを見せる→最初の寸法へ戻る、を記録します。
各フレームで、DGの値が式と一致すること、アームの先がボールジョイントに一致すること、ナックルの長さが変わらないこと、届かないときはアッパーアームの先とボールジョイントの間が ``linkExcess`` だけ空くことを判定します。

新規シーンを作るため、作業中のMayaへは送りません。次のコマンドは隔離した使い捨てのMaya 2027 GUIを起動して録画し、
終了後に閉じます。結果は ``.maya-output/verification/<実行ID>/`` (``verification.mp4`` ・ ``result.json`` ・
``double-wishbone.ma``)に保存し、最新のフォルダーを ``latest-double-wishbone.json`` に記録します。

.. code-block:: powershell

   $env:MAYA_VERIFICATION_FFMPEG = "C:/path/to/ffmpeg.exe"
   python tools\demo_double_wishbone.py --launch

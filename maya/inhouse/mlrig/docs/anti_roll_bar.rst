スタビライザー(AntiRollBar)
===========================

``mlrig.setups.AntiRollBar`` は、左右の車輪の上下動 ``leftTravel`` ・ ``rightTravel`` から、スタビライザー
(アンチロールバー。左右のサスペンションをつなぐねじり棒)の左右の腕の角度と、棒のねじれを求めます。
腕・腕の先・リンク(腕の先とサスペンションをつなぐ短い棒)・棒の途中のワールド行列を出力します。
左右が同じだけ動けば棒は軸のまわりに回るだけで、左右が違うと棒がねじれます。どちらの場合も、リンクの長さは変わりません。
Maya標準ノードのみで構築し、エクスプレッション・独自プラグイン・フレームごとのPythonは使いません。

.. code-block:: python

   from mlrig.setups import AntiRollBar

   graph = AntiRollBar.create("barCenter", halfWidth=4.0, armY=0.0, armZ=-2.0,
                              mountX=0.0, mountY=-1.5, mountZ=-2.0, maxTwist=30.0, count=5, name="antiRollBar")
   owner = graph.container
   # ワールド直下(または親の変換がidentity)でTRSがidentityのtransformの、offsetParentMatrixへ接続する
   owner.getPlug("leftArmMatrix").connectTo("barArm_L.offsetParentMatrix")
   owner.getPlug("leftLinkMatrix").connectTo("dropLink_L.offsetParentMatrix")
   owner.getPlug("barMatrix")[2].connectTo("barMid.offsetParentMatrix")   # 棒の途中(ねじれを配った骨)
   owner.getPlug("leftTravel").set(0.8)     # 左の車輪が0.8cm上がる
   owner.getPlug("rightTravel").set(-0.8)   # 右の車輪が0.8cm下がる(車体のロール)

車輪の上下動は :doc:`double_wishbone` ・ :doc:`macpherson_strut` の ``clampedTravel`` を左右それぞれ接続して連動させます。
舵は :doc:`tie_rod_steering` 、ばねは :doc:`coil_spring` を使います。

引数
----

* ``base``: 土台のtransform。原点が棒の中央、+Xが車の左、+Yが上、+Zが車の前で、棒の軸はXです。Noneならワールド原点。
* ``halfWidth``: 棒の中央から腕の付け根までの距離(cm)。既定は4。
* ``armY`` ・ ``armZ``: 腕の先(リンクの棒側の端)の位置(腕の空間。cm)。既定は(0, -2)で、後ろ向きに2cmの腕です。
  ``armZ`` を正にすると前向きの腕です。両方を0にはできません。
* ``mountX`` ・ ``mountY`` ・ ``mountZ``: リンクのサスペンション側の端 ``M`` の位置(基準の姿勢。腕の付け根から。cm)。
  ``mountX`` は横のずれ(外が正)で、左右で対称に使います。既定は(0, -1.5, -2)で、腕の先の真下1.5cmです。
* ``linkLength``: リンクの長さ ``L`` (cm)。既定のNoneは基準の姿勢の両端の距離( ``AntiRollBar.restLength()`` 。
  上下動が0のとき腕の角度が0)。基準の姿勢で届かない・余る長さは ``ValueError`` です。
* ``maxTwist``: ねじれの限界(度)。既定は30。
* ``count``: 棒の途中の行列 ``barMatrix`` の数(2〜64)。既定は5。

``leftTravel`` ・ ``rightTravel`` と上の寸法( ``count`` 以外)はcontainerのアトリビュートとして、生成後も変更・アニメーションできます。

計算式
------

土台の空間で、腕の角度 ``φ`` はX軸まわり(+Yが+Zへ向く回転が正)とします。左右それぞれ、その側の上下動を ``t`` として:

1. リンクのサスペンション側の端の高さ ``h = mountY + t`` 、棒の軸から端までの面内の距離 ``ρ = sqrt(h² + mountZ²)``
2. 腕の長さ ``s = sqrt(armY² + armZ²)`` 、腕の先 ``R_x(φ) (0, armY, armZ)`` (腕の付け根から)
3. ``|腕の先 - M| = L`` から ``c = (s² + ρ² + mountX² - L²) / (2 s ρ)`` 、 ``c' = clamp(c, -1, 1)``
4. 腕の基準の向きからリンクの端の方向までの角度 ``β = atan2(armY mountZ - armZ h, armY h + armZ mountZ)``
5. 腕の角度 ``φ = β + branch · acos(c')`` ( ``branch`` は+1か-1。基準の姿勢の角度が0に近い方を生成時に選ぶ)
6. 両端の距離の過不足 ``excess = sqrt(s² + ρ² - 2 s ρ c' + mountX²) - L`` (届く範囲は0)

左右の角度 ``leftAngle = φ左`` ・ ``rightAngle = φ右`` から:

7. 棒のねじれ ``twist = φ左 - φ右`` 、棒の中央の角度 ``barAngle = (φ左 + φ右) / 2``
8. ``twistExcess = twist - clamp(twist, -maxTwist, maxTwist)``
9. 出力(行ベクトル規約): ``arm = R_x(φ) · T(±halfWidth, 0, 0) · base`` 、 ``tip = T(0, armY, armZ) · arm`` 、
   ``link`` は ``M`` の位置で +X が ``tip`` を向く行列、
   ``bar[i] = R_x((1 - u) φ右 + u φ左) · T((2u - 1) halfWidth, 0, 0) · base`` ( ``u = i / (count - 1)`` )

既定の後ろ向きの腕では、車輪が上がるとリンクが腕の先を押し上げ、角度が正へ回ります。左右の車輪が同じだけ動く(バウンド)と
``twist`` は0で、逆へ動く(ロール)と大きくなります。片輪だけが動くと、動いた側の腕だけが回ります。

出力
----

* ``leftArmMatrix`` ・ ``rightArmMatrix``: 腕のワールド行列。原点が腕の付け根(棒の端)で、土台からX軸まわりに腕の角度だけ回ります。
* ``leftTipMatrix`` ・ ``rightTipMatrix``: 腕の先のワールド行列。向きは腕と同じです。
* ``leftLinkMatrix`` ・ ``rightLinkMatrix``: リンクのワールド行列。原点がサスペンション側の端で、+Xが腕の先を向き、
  +Yは土台の+X(棒の軸)に最も近い向きです。届く範囲では、ローカル ``(linkLength, 0, 0)`` が腕の先です。
* ``barMatrix[i]``: 棒の途中のワールド行列。右端( ``i = 0`` 、 ``rightArmMatrix`` と同じ)から左端
  ( ``i = count - 1`` 、 ``leftArmMatrix`` と同じ)まで等間隔で、角度を線形に配ります。棒のメッシュのスキンに使います。
* ``leftAngle`` ・ ``rightAngle``: 左右の腕の角度。 ``barAngle``: 左右の平均。 ``twist``: 左 - 右。
* ``twistExcess``: ``maxTwist`` を超えたねじれ(超えた向きの符号。範囲内は0)。警告の色や補正の駆動に使えます。
* ``leftExcess`` ・ ``rightExcess``: リンクの両端の距離の過不足(届かないと正、余ると負、届く範囲は0)。
* ``branch``: 交点の選び方(+1か-1)。 ``barCount``: 棒の途中の行列の数。

長さはUIの長さの単位、角度はUIの角度の単位で表示されます(内部はcm・radianで、自動の unitConversion は作りません)。

制限
----

* ばね・減衰・力は計算しません。棒は左右の腕の角度の差をそのままねじれとして受けるだけで、ねじれが車輪を押し戻す効果
  (ロール剛性)は入りません。 ``twist`` を見て上下動を抑えるのは、利用側のリグで行います。
* ``maxTwist`` は腕の角度を止めません。超えた量を ``twistExcess`` に出すだけです。
* リンクのサスペンション側の端は、土台のYへまっすぐ上下に動くとして計算します。サスペンションのアームの弧による前後・横の
  動きは扱いません( ``mountX`` ・ ``mountZ`` へ別に接続すれば、左右共通の値としては変えられます)。
* 腕は棒の軸に垂直な面の中だけで回り、腕の先のXは腕の付け根と同じです。左右の寸法は対称で、片側だけ変えることはできません。
* ``leftExcess`` ・ ``rightExcess`` が0でないとき(リンクが届かない・余るとき)は、腕がリンクの端の方(届かないとき)か反対
  (余るとき)を向いて止まり、リンクは腕の先を向きますが先は一致しません。腕とリンクが一直線になる位置(死点)の近くでは、
  小さな上下動で角度が大きく変わります。基準の姿勢で一直線の配置は ``ValueError`` です。
* 腕の角度は折り返しません。リンクの端が腕の基準の向きの真後ろを横切る配置では360度跳びます(通常の配置では起こりません)。
* リンクが棒の軸(土台のX)と平行になる配置では、リンクの行列の+Yの向きが決まりません。
* 土台の負・非一様scaleは対象外です。出力は土台のワールド行列を含むので、変換を持つ親の下のtransformへ接続すると二重変換になります。
* 計算は単精度のノード(multiplyDivide・plusMinusAverage)を通るので、長さの誤差は 0.001 cm 程度です。

テスト
------

``mlrig/__tests__/inMaya/unit/setups/test_antiRollBar.py`` (``setups`` スイート)で、移動・回転した土台について、
値が式と一致すること、腕の付け根が棒の端にあり棒の軸のまわりにだけ回ること、腕の先が軸から一定の距離にあること、
リンクの端がその側の上下動だけ動くこと、リンクの両端の距離が常に ``linkLength`` (届かないときは過不足を足した値)であること、
リンクの行列が腕の先を向くこと(角度の式から独立な条件)、棒の途中の行列が等間隔で角度が線形に変わり両端が腕と一致すること、
左右が同じだけ動くとねじれが0で、逆へ動くとねじれが出て左右を入れ替えると符号が反転すること、片輪だけ動かした場合、
``maxTwist`` の外の ``twistExcess`` と復帰、届かない・余るときの過不足、前向きの腕と横にずれたリンク、リンクの長さの指定、
棒の行列の数、生成後の寸法の変更、土台の移動、UIの単位がradian・meterの場合、引数の検査、生成のUndoを確かめます。
Maya 2027で確認しています。

検証動画
--------

``tools/demo_anti_roll_bar.py`` は、新規シーンに棒(青。途中の行列に付けた節でねじれが見える)・左右の腕(青)・
リンク(黄)・リンクのサスペンション側の端(緑)、入力の車輪の高さを示す板(赤・半透明)を斜め後ろから見る構図で作り、
式と毎フレームの入力値・DG出力をHUDに表示して録画します。
基準の姿勢→左右が同じだけ上下(ねじれ0)→左右が逆へ動く(ロール。ねじれが出る)→ ``maxTwist`` を超えて ``twistExcess`` が出る→
範囲へ戻す→片輪だけ上下→右の車輪を下げすぎてリンクが届かなくなり ``rightExcess`` が正になる→戻す、を記録します。
各フレームで、DGの値が式と一致すること、リンクの両端の距離が ``linkLength + excess`` であること、
リンクの先が腕の先に一致すること(届かないときは過不足だけ空くこと)、棒の途中の角度が線形であることを判定します。

新規シーンを作るため、作業中のMayaへは送りません。次のコマンドは隔離した使い捨てのMaya 2027 GUIを起動して録画し、
終了後に閉じます。結果は ``.maya-output/verification/<実行ID>/`` (``verification.mp4`` ・ ``result.json`` ・
``anti-roll-bar.ma``)に保存し、最新のフォルダーを ``latest-anti-roll-bar.json`` に記録します。

.. code-block:: powershell

   $env:MAYA_VERIFICATION_FFMPEG = "C:/path/to/ffmpeg.exe"
   python tools\demo_anti_roll_bar.py --launch

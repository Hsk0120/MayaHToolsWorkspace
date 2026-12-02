タイロッドの舵とバンプステア(TieRodSteering)
=============================================

``mlrig.setups.TieRodSteering`` は、ステアリングラックの横の動き ``rack`` と車輪の上下動 ``travel`` から、
タイロッド(ラックの端とナックルのステアリングアームをつなぐ棒)に引かれて回るナックルの舵の角度を求めます。
ナックル・タイロッド・タイロッドの両端のワールド行列と、上下動だけで舵が変わる量(バンプステア)を出力します。
ラックを動かしても車輪が上下しても、タイロッドの長さは変わらず、両端がラックの端とアームの先から離れません。
Maya標準ノードのみで構築し、エクスプレッション・独自プラグイン・フレームごとのPythonは使いません。

.. code-block:: python

   from mlrig.setups import TieRodSteering

   graph = TieRodSteering.create("kingpin_L", armX=0.0, armZ=1.5, armHeight=0.0,
                                 rackX=-4.0, rackY=0.5, rackZ=1.5, rackLimit=1.0, name="steering_L")
   owner = graph.container
   # ワールド直下(または親の変換がidentity)でTRSがidentityのtransformの、offsetParentMatrixへ接続する
   owner.getPlug("knuckleMatrix").connectTo("knuckle_L.offsetParentMatrix")   # 車輪はナックルの子にする
   owner.getPlug("tieRodMatrix").connectTo("tieRod_L.offsetParentMatrix")
   owner.getPlug("rack").set(0.5)      # ラックを外へ0.5cm動かす
   owner.getPlug("travel").set(1.0)    # 車輪が1cm上がる(ラックはそのままでも舵が変わる)

車輪の上下動は :doc:`double_wishbone` ・ :doc:`macpherson_strut` の ``clampedTravel`` を ``travel`` へ、横への動き
``scrub`` を ``scrub`` へ接続して連動させます。左右の車輪の切れ角の差を軸距と輪距から直接求める仕組みは
:doc:`ackermann_steering` 、車輪の回転は :doc:`wheel_roll` を使います。

引数
----

* ``base``: 土台のtransform。原点が基準の姿勢のキングピン軸(ナックルが舵で回る軸)の上の点、+Xが車輪の外側、
  +Yが上(キングピン軸)、+Zが車の前です。Noneならワールド原点。
* ``armX`` ・ ``armZ`` ・ ``armHeight``: ステアリングアームの先(タイロッドの外側の端) ``S`` の位置(ナックルの空間。cm)。
  既定は(0, 1.5)・高さ0(軸の前1.5cm。前引き)。 ``armZ`` を負にすると後ろ引きです。 ``armX`` と ``armZ`` の両方を0にはできません。
* ``rackX`` ・ ``rackY`` ・ ``rackZ``: ラックの端(タイロッドの内側の端) ``T`` の位置(土台の空間。 ``rack`` が0のとき。cm)。
  既定は(-4, 0, 1.5)。containerのアトリビュートは ``rackPivotX`` ・ ``rackPivotY`` ・ ``rackPivotZ`` です。
* ``tieRodLength``: タイロッドの長さ ``L`` (cm)。既定のNoneは基準の姿勢の両端の距離
  ( ``TieRodSteering.restLength()`` 。 ``rack`` ・ ``travel`` ・ ``scrub`` が0のとき舵が0)。長さを変えると基準の姿勢の舵
  (トー)が変わります。基準の姿勢で届かない・余る長さは ``ValueError`` です。
* ``rackLimit``: ラックの動きの限界(cm)。既定は1。

``rack`` ・ ``travel`` ・ ``scrub`` と上の寸法はcontainerのアトリビュートとして、生成後も変更・アニメーションできます。

計算式
------

土台の空間で、ナックルの原点は ``K = (scrub, travel, 0)`` 、舵 ``δ`` はY軸まわり(+Zが+Xへ向く回転が正)とします。

1. 止めたラックの動き ``rack' = clamp(rack, -rackLimit, rackLimit)`` 、超えた量 ``rackExcess = rack - rack'``
2. ラックの端 ``T = (rackX + rack', rackY, rackZ)`` 、アームの先 ``S = K + R_y(δ) (armX, armHeight, armZ)``
3. 軸から見たラックの端 ``dx = rackX + rack' - scrub`` 、 ``dz = rackZ`` 、両端の高さの差
   ``dy = rackY - travel - armHeight``
4. アームの水平の長さ ``s = sqrt(armX² + armZ²)`` 、軸からラックの端までの水平の距離 ``ρ = sqrt(dx² + dz²)``
5. ``|S - T| = L`` から ``c = (s² + ρ² + dy² - L²) / (2 s ρ)`` 、 ``c' = clamp(c, -1, 1)``
6. アームの基準の向きからラックの端の方向までの角度 ``β = atan2(dx armZ - dz armX, dz armZ + dx armX)``
7. 舵の角度 ``steerAngle = δ = β + branch · acos(c')`` ( ``branch`` は+1か-1。基準の姿勢の舵が0に近い方を生成時に選ぶ)
8. 両端の距離の過不足 ``excess = sqrt(s² + ρ² - 2 s ρ c' + dy²) - L`` (届く範囲は0)
9. ``bumpSteer = δ - δ(travel = 0, scrub = 0)`` (同じラックの位置で、上下動と横への動きが0のときの舵との差)
10. 出力(行ベクトル規約): ``knuckle = R_y(δ) · T(K) · base`` 、 ``outer = T(armX, armHeight, armZ) · knuckle`` 、
    ``inner = T(T) · base`` 、 ``tieRod`` は ``inner`` の位置で +X が ``outer`` を向く行列

``dy`` は上下動で変わるので、タイロッドが水平へ伸びる・縮む分だけアームが押し引きされ、ラックを動かさなくても舵が変わります。
ラックの端とアームの先の高さが同じ( ``dy`` が0)なら、上下どちらへ動いても同じ向きに少しだけ変わり(2次)、
高さが違うと上下で逆向きに大きく変わります(1次)。既定の前引きの配置でラックの端が高いと、車輪が上がるほど舵が正
(車輪の前が外。トーアウト)へ変わります。

出力
----

* ``knuckleMatrix``: ナックルのワールド行列。原点がキングピン軸の上の点 ``K`` で、土台から舵の角度だけY軸まわりに回ります。
* ``outerMatrix``: タイロッドの外側の端(ステアリングアームの先)のワールド行列。向きはナックルと同じです。
* ``innerMatrix``: タイロッドの内側の端(ラックの端)のワールド行列。向きは土台と同じです。
* ``tieRodMatrix``: タイロッドのワールド行列。原点が内側の端で、+Xが外側の端を向き、+Yは土台の+Yに最も近い向きです。
  届く範囲では、ローカル ``(tieRodLength, 0, 0)`` が外側の端です。
* ``clampedRack``: 限界で止めたラックの動き。 ``rackExcess``: 超えた量(外へ超えると正、内へ超えると負、範囲内は0)。
* ``steerAngle``: 舵の角度 ``δ`` 。 ``bumpSteer``: 上下動と横への動きによる舵の変化。
* ``excess``: タイロッドの両端の距離の過不足(届かないと正、余ると負、届く範囲は0)。
* ``branch``: 交点の選び方(+1か-1)。生成時に決まり、変えるとアームがラックの端の反対側へ折れる解になります。

長さはUIの長さの単位、角度はUIの角度の単位で表示されます(内部はcm・radianで、自動の unitConversion は作りません)。

制限
----

* キングピン軸は土台のY(まっすぐ上)で、ナックルは上下・横へ平行に動くとして計算します。キャスター・キングピン傾角・
  キャンバーの変化によるアームの先の動きは扱いません。実車のバンプステアを減らす条件(タイロッドの延長線が上下のアームの
  瞬間中心を通る)の再現ではなく、高さの差とタイロッドの長さによる舵の変化を出します。
* ラックは土台のXに沿ってまっすぐ滑ります。ピットマンアーム・ドラッグリンクなど回転する部品で押す形式は対象外です。
* ``excess`` が0でないとき(タイロッドが届かない・余るとき)は、アームがラックの端の方(届かないとき)か反対(余るとき)を
  向いて止まり、タイロッドは外側の端を向きますが先は一致しません。 ``rackLimit`` を、 ``excess`` が0の範囲に収まるように
  決めてください。アームとタイロッドが一直線になる位置(死点)の近くでは、ラックの小さな動きで舵が大きく変わります。
* 基準の姿勢でアームとタイロッドが一直線の配置は、交点を選べないため ``ValueError`` です。
* 舵の角度は ``-180〜360`` 度の範囲で折り返しません。ラックの端がアームの基準の向きの真後ろを横切る配置では、
  舵が360度跳びます(通常の配置では起こりません)。ラックの端がキングピン軸の真上・真下に来る配置は向きが決まりません。
* 反対側の車輪は、土台を車体の中心に対して180度回して(+Xを外へ向けて)もう1つ作り、 ``rack`` へ符号を反転した値を
  接続します。土台の負・非一様scaleは対象外です。
* 出力は土台のワールド行列を含むので、変換を持つ親の下のtransformへ接続すると二重変換になります。
* 計算は単精度のノード(multiplyDivide・plusMinusAverage)を通るので、長さの誤差は 0.001 cm 程度です。

テスト
------

``mlrig/__tests__/inMaya/unit/setups/test_tieRodSteering.py`` (``setups`` スイート)で、移動・回転した土台について、
値が式と一致すること、アームの先がキングピン軸から一定の距離・高さにあること、内側の端が止めたラックの動きだけ滑ること、
タイロッドの両端の距離が常に ``tieRodLength`` (届かないときは ``excess`` を足した値)であること、タイロッドの行列が
内側の端から外側の端を向くこと(角度の式から独立な条件)、ラックを外へ動かすと前引きは舵が正へ・後ろ引きは負へ回ること、
ラックの端が高いと上下で逆向きのバンプステアが出て、高さが同じなら上下で対称になること、 ``scrub`` がラックを引くのと
同じ効果になること、 ``rackLimit`` の外で止まり戻すと元へ戻ること、届かない・余るときの ``excess`` 、
タイロッドの長さの指定、生成後の寸法の変更、土台の移動、UIの単位がradian・meterの場合、引数の検査、
生成のUndoを確かめます。Maya 2027で確認しています。

検証動画
--------

``tools/demo_tie_rod_steering.py`` は、新規シーンにナックルと車輪(青)・タイロッド(黄)・ラック(緑)、
入力のラックの位置(止める前)を示す輪(赤・半透明)を斜め上から見る構図で作り、
式と毎フレームの入力値・DG出力をHUDに表示して録画します。
基準の姿勢→ラックを外へ・内へ→ラックの限界を超えて止まり ``rackExcess`` が出る→範囲へ戻す→ラックの端を上げて
車輪を上下させ、ラックを動かさなくても舵が変わる(バンプステア)ことを見せる→ラックの端をアームの先と同じ高さへ戻して
バンプステアが小さくなることを見せる→タイロッドを短くして届かなくし ``excess`` が正になる→長さを戻す、を記録します。
各フレームで、DGの値が式と一致すること、タイロッドの両端の距離が ``tieRodLength + excess`` であること、
タイロッドの先が外側の端に一致すること(届かないときは ``excess`` だけ空くこと)を判定します。

新規シーンを作るため、作業中のMayaへは送りません。次のコマンドは隔離した使い捨てのMaya 2027 GUIを起動して録画し、
終了後に閉じます。結果は ``.maya-output/verification/<実行ID>/`` (``verification.mp4`` ・ ``result.json`` ・
``tie-rod-steering.ma``)に保存し、最新のフォルダーを ``latest-tie-rod-steering.json`` に記録します。

.. code-block:: powershell

   $env:MAYA_VERIFICATION_FFMPEG = "C:/path/to/ffmpeg.exe"
   python tools\demo_tie_rod_steering.py --launch

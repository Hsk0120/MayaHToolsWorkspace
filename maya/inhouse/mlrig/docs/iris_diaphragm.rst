絞り羽根(IrisDiaphragm)
=======================

``mlrig.setups.IrisDiaphragm`` は、カメラのレンズの絞り(虹彩絞り)を、絞りの段数 ``stop`` 1つで動かします。
円の上に等間隔で並んだ支点のまわりに羽根が回り、まっすぐな縁に囲まれた正多角形の開口が開閉します。
1段絞るごとに開口の面積が半分になります(半径は ``1/√2`` 倍)。羽根のワールド行列と、羽根のピンに回される駆動リングの
ワールド行列、開口の半径・面積の比・羽根とリングの角度を出力します。
Maya標準ノードのみで構築し、エクスプレッション・独自プラグイン・フレームごとのPythonは使いません。

.. code-block:: python

   from mlrig.setups import IrisDiaphragm

   graph = IrisDiaphragm.create("lensIris_GRP", count=6, pivotRadius=4.0, maxRadius=3.0, minRadius=0.3,
                                pinDistance=1.5, name="lensIris")
   owner = graph.container
   # ワールド直下(または親の変換がidentity)でTRSがidentityのtransformの、offsetParentMatrixへ接続する
   for index in range(graph.count):
       owner.getPlug("blade%dMatrix" % index).connectTo("blade%d_GRP.offsetParentMatrix" % index)
   owner.getPlug("ringMatrix").connectTo("irisRing_GRP.offsetParentMatrix")
   owner.getPlug("stop").set(2.0)    # 2段絞る(面積が1/4、半径が半分)

羽根の形は、ローカルの原点が支点、+Xが縁の向き、縁から見て中心と反対の側(ローカルの+Y)が板になるように作ります。
機構としては :doc:`geneva_drive` ・ :doc:`cam_follower` と同じ、1つの入力から部品の行列を求める仕組みです。

引数
----

* ``base``: 土台のtransform。原点が絞りの中心、Zが光軸です。Noneならワールド原点。
* ``count``: 羽根の枚数(3〜32)。既定は6。0枚目の支点は土台の+X、+Xから+Yへ等間隔に並びます。
* ``pivotRadius``: 羽根の支点が並ぶ円の半径 ``R`` (cm)。既定は4。
* ``maxRadius``: 全開の開口の半径(多角形の内接円。cm)。 ``minRadius`` より大きく ``pivotRadius`` より小さい値。既定は3。
* ``minRadius``: 最小の開口の半径(cm、0以上)。0なら閉じきります。既定は0.3。
* ``pinDistance``: 支点から羽根のピンまでの距離 ``b`` (cm。 ``pivotRadius`` より小さい値)。既定は1.5。

``stop`` ・ ``pivotRadius`` ・ ``maxRadius`` ・ ``minRadius`` ・ ``pinDistance`` はcontainerのアトリビュートとして、
生成後も変更・アニメーションできます。枚数は生成後に変えられません。

計算式
------

土台の空間で、絞りの中心を原点、0枚目の羽根の支点を ``P = (R, 0)`` とします。

1. 止める前の半径 ``raw = maxRadius × 2^(-stop / 2)``
2. 上限 ``high = min(maxRadius, 0.98 R)`` 、下限 ``low = min(minRadius, high)`` 、
   開口の半径 ``d = clamp(raw, low, high)`` 、超えた量 ``excess = raw - d``
3. 支点から縁の接点までの長さ ``c = sqrt(R² - d²)`` 、羽根の角度 ``φ = atan2(d, c)`` ( ``sin φ = d / R`` )
4. 縁の向き ``e = (-cos φ, -sin φ)`` 。縁の直線は支点を通るので、中心から縁までの距離は ``R sin φ = d`` です
5. 多角形の頂点の半径 ``vertexRadius = d / cos(π / count)`` 、面積の比 ``relativeArea = (d / maxRadius)²``
6. ピン ``Q = P + b e = (R - b c / R, -b d / R)`` 、駆動リングの角度 ``ψ = atan2(-b d, R² - b c)`` 、
   ピンの半径 ``pinRadius = |Q| = sqrt(R² - 2 b c + b²)``
7. 出力(行ベクトル規約): ``blade_k = R_z(φ + π) · T(R, 0, 0) · R_z(2π k / count) · base`` 、 ``ring = R_z(ψ) · base``

羽根の縁は支点を通る直線なので、どの角度でも開口の円(半径 ``d`` )に接します。 ``count`` 枚の縁の接点は等間隔に並び、
開口は正多角形になります。範囲の中では ``relativeArea = 2^(-stop)`` で、1段ごとに光の量が半分になります。
駆動リングの ``k`` 枚目の溝は、リングのローカルで+XからZ軸まわりに ``360 k / count`` 度の放射線です。
ピンは溝の中を半径 ``pinRadius`` の位置まで動きます。

出力
----

* ``blade<k>Matrix``: ``k`` 枚目の羽根のワールド行列。原点が支点、ローカルの+Xが縁の向きです(閉じきると+Xが中心を向きます)。
  ローカル ``(sqrt(R² - d²), 0, 0)`` が開口の円との接点、 ``(pinDistance, 0, 0)`` がピンです。
* ``ringMatrix``: 駆動リングのワールド行列。
* ``aperture``: 開口の半径 ``d`` 。 ``excess``: 止める前の半径との差(全開より大きい半径を求めると正、最小より絞ると負、範囲内は0)。
* ``vertexRadius``: 開口の多角形の頂点の半径。 ``pinRadius``: ピンの半径(溝の長さを決めるのに使います)。
* ``relativeArea``: 全開に対する開口の面積の比。
* ``bladeAngle``: 羽根の角度 ``φ`` 。 ``ringAngle``: 駆動リングの角度 ``ψ`` (絞りを開くほど負へ回ります)。

長さはUIの長さの単位、角度はUIの角度の単位で表示されます(内部はcm・radianで、自動の unitConversion は作りません)。

制限
----

* 羽根の縁はまっすぐで、開口は正多角形です。実物の羽根は縁を曲げて開口を円に近づけますが、その形は扱いません。
* 羽根の長さは見ません。多角形の辺を作るには、縁が支点から ``sqrt(R² - d²) + d tan(π / count)`` 以上の長さを持つ必要があります。
  羽根どうしの重なりの順(前後)も扱わないので、形状側で少しずつZをずらします。
* 開口の半径は ``0.98 × pivotRadius`` でも止めます(縁が支点の円の接線にならないようにするため)。
* ``stop`` はF値そのものではありません。F値は ``焦点距離 / (2 × 有効口径の半径)`` で、開口の実寸とレンズの構成で決まります。
  カメラの ``fStop`` に合わせるには、全開のF値を ``N0`` として ``stop = 2 log2(fStop / N0)`` を与えます
  (標準ノードには対数が無いので、この換算は入れていません)。
* ``pinDistance`` を ``pivotRadius`` 以上にすると、リングの角度が決まらなくなります。ピンの向きが接線になる角度
  ( ``cos φ = b / R`` )を過ぎると、リングは逆へ戻ります(出力専用なので計算は続きます)。
* 駆動リングを入力にして羽根を動かす逆向きの計算はありません。
* 土台の負・非一様scaleは対象外です。
* 出力は土台のワールド行列を含むので、変換を持つ親の下のtransformへ接続すると二重変換になります。
* 計算ノードは単精度なので、長さに ``1e-3`` cm、角度に0.03度程度の誤差が出ることがあります。

テスト
------

``mlrig/__tests__/inMaya/unit/setups/test_irisDiaphragm.py`` (``setups`` スイート)で、移動・回転した土台について、
値が式と一致すること、支点が円の上に等間隔で動かないこと、中心からすべての羽根の縁の直線までの距離が開口の半径であること
(縁が開口の円に接する。角度の式から独立な条件)、接点が等間隔であること、ピンが駆動リングの放射状の溝の上にあること、
1段ごとに面積が半分になること、全開・最小の外で止まり戻すと元へ戻ること、閉じきる場合、枚数3〜12、生成後の寸法の変更、
土台の移動、UIの単位がradian・meterの場合、引数の検査、生成のUndoを確かめます。Maya 2027で確認しています。

検証動画
--------

``tools/demo_iris_diaphragm.py`` は、新規シーンに6枚の羽根(青)・駆動リングと溝(緑)・ピン(黄)・支点(白)、
出力の開口の円(橙)と止める前の入力の半径の円(赤)を光軸の方向から見る構図で作り、式と毎フレームの入力値・DG出力を
HUDに表示して録画します。全開→1段ずつ絞る→最小を超えて止まり ``excess`` が負になる→範囲へ戻す→
全開を超えて止まり ``excess`` が正になる→全開へ戻る、を記録します。
各フレームで、DGの値が式と一致すること、すべての羽根の縁が開口の円に接すること、ピンが溝の上にあることを判定します。

新規シーンを作るため、作業中のMayaへは送りません。次のコマンドは隔離した使い捨てのMaya 2027 GUIを起動して録画し、
終了後に閉じます。結果は ``.maya-output/verification/<実行ID>/`` (``verification.mp4`` ・ ``result.json`` ・
``iris-diaphragm.ma``)に保存し、最新のフォルダーを ``latest-iris-diaphragm.json`` に記録します。

.. code-block:: powershell

   $env:MAYA_VERIFICATION_FFMPEG = "C:/path/to/ffmpeg.exe"
   python tools\demo_iris_diaphragm.py --launch

プッシュロッドとベルクランク(BellCrank)
========================================

``mlrig.setups.BellCrank`` は、プッシュロッドのサスペンション側の端の上下動 ``travel`` から、ベルクランク
(ロッカー。支点のまわりに回る2本腕のてこ)の角度と、もう一方の腕につながるダンパーの長さ・縮みを求めます。
クランク・2本の腕の先・プッシュロッド・ダンパーのワールド行列と、ダンパーの縮みと上下動の比( ``motionRatio`` )を出力します。
車体の中に寝かせたダンパーをプッシュロッドで押す形のサスペンションや、向きを変えて力を伝えるてこ全般に使えます。
Maya標準ノードのみで構築し、エクスプレッション・独自プラグイン・フレームごとのPythonは使いません。

.. code-block:: python

   from mlrig.setups import BellCrank

   graph = BellCrank.create("rockerPivot", inX=2.0, inY=0.0, outX=0.0, outY=2.0, rodX=3.0, rodY=-4.0,
                            damperX=-4.0, damperY=2.0, maxCompression=1.0, maxExtension=1.0, name="bellCrank")
   owner = graph.container
   # ワールド直下(または親の変換がidentity)でTRSがidentityのtransformの、offsetParentMatrixへ接続する
   owner.getPlug("crankMatrix").connectTo("rocker.offsetParentMatrix")
   owner.getPlug("rodMatrix").connectTo("pushrod.offsetParentMatrix")
   owner.getPlug("damperMatrix").connectTo("damperBody.offsetParentMatrix")
   owner.getPlug("damperLength").connectTo("damperRod.translateX")   # damperBody の子。先がクランクの腕の先に乗る
   owner.getPlug("travel").set(0.8)   # プッシュロッドの端が0.8cm上がる

プッシュロッドの端はロワアームの途中に付くので、 ``travel`` には :doc:`double_wishbone` ・ :doc:`macpherson_strut` の
``clampedTravel`` に腕の比(支点から取り付け点まで / 支点からボールジョイントまで)を掛けた値を接続します。
ばねは :doc:`coil_spring` 、伸縮する筒は :doc:`telescopic_cylinder` ・ :doc:`piston` と組み合わせます。

引数
----

* ``base``: 土台のtransform。原点がクランクの支点で、回る軸はZ、+Yが上です。機構は土台のXY平面の中で動きます。
  Noneならワールド原点。
* ``inX`` ・ ``inY``: プッシュロッド側の腕の先 ``A0`` (腕の空間。cm)。既定は(2, 0)。両方を0にはできません。
* ``outX`` ・ ``outY``: ダンパー側の腕の先 ``B0`` (腕の空間。cm)。既定は(0, 2)で、プッシュロッド側の腕と直角です。
* ``rodX`` ・ ``rodY``: プッシュロッドのサスペンション側の端 ``P`` の位置(基準の姿勢。cm)。既定は(3, -4)。
* ``damperX`` ・ ``damperY``: ダンパーの車体側の端 ``D`` の位置(cm)。既定は(-4, 2)で、ダンパーは水平です。
* ``rodLength``: プッシュロッドの長さ ``L`` (cm)。既定のNoneは基準の姿勢の両端の距離(上下動が0のときクランクの角度が0)。
  基準の姿勢で届かない・余る長さは ``ValueError`` です。
* ``maxCompression`` ・ ``maxExtension``: ダンパーの縮み・伸びの限界(cm、0以上)。既定はどちらも1。

``travel`` と上の寸法、 ``restLength`` (上下動が0のときのダンパーの長さ。生成時に計算)はcontainerのアトリビュートとして、
生成後も変更・アニメーションできます。寸法は ``BellCrank.restLengths()`` で事前に確かめられます。

計算式
------

土台の空間で、クランクの角度 ``θ`` はZ軸まわり(+Xが+Yへ向く回転が正)とします。

1. プッシュロッドの端 ``P = (rodX, h)`` 、 ``h = rodY + travel`` 。支点からの距離 ``ρ = sqrt(rodX² + h²)``
2. 腕の長さ ``s = sqrt(inX² + inY²)`` 、腕の先 ``A = R_z(θ) A0``
3. ``|A - P| = L`` から ``c = (s² + ρ² - L²) / (2 s ρ)`` 、 ``c' = clamp(c, -1, 1)``
4. 腕の基準の向きから ``P`` の方向までの角度 ``β = atan2(inX h - inY rodX, inX rodX + inY h)``
5. クランクの角度 ``θ = β + branch · acos(c')`` ( ``branch`` は+1か-1。基準の姿勢の角度が0に近い方を生成時に選ぶ)
6. 両端の距離の過不足 ``rodExcess = sqrt(s² + ρ² - 2 s ρ c') - L`` (届く範囲は0)
7. ダンパー側の腕の先 ``B = R_z(θ) B0`` 、 ``damperLength = |B - D|`` 、 ``compression = restLength - damperLength``
8. ``compressionExcess = compression - clamp(compression, -maxExtension, maxCompression)``
9. モーションレシオ(縮みの上下動に対する微分)。ロッドの長さが変わらない条件を微分すると
   ``dθ/dtravel = (A_y - h) / (rodX A_y - h A_x)`` 、ダンパーは ``d(damperLength)/dθ = (D_x B_y - D_y B_x) / damperLength`` なので
   ``motionRatio = -(D_x B_y - D_y B_x) / damperLength · (A_y - h) / (rodX A_y - h A_x)``
10. 出力(行ベクトル規約): ``crank = R_z(θ) · base`` 、 ``rodEnd = T(inX, inY, 0) · crank`` 、
    ``damperEnd = T(outX, outY, 0) · crank`` 、 ``rod`` は ``P`` の位置で +X が ``rodEnd`` を向く行列、
    ``damper`` は ``D`` の位置で +X が ``damperEnd`` を向く行列

9の分母は ``s ρ · branch · sqrt(1 - c²)`` に等しく、腕とロッドが一直線になる位置(死点)で0になります。 ``1 - c²`` が
``1e-6`` 以下(死点と、ロッドが届かない・余る範囲)では ``motionRatio`` を0にします。
既定の寸法では、基準の姿勢で ``dθ/dtravel = 0.5 rad/cm`` 、ダンパー側の腕が2cmなので ``motionRatio = 1`` です。
ダンパー側の腕を長くすると比が大きくなり、ダンパーをクランクの反対側に置くと、端が上がったときにダンパーが伸びて比は負になります。

出力
----

* ``crankMatrix``: クランクのワールド行列。原点が支点で、土台からZ軸まわりにクランクの角度だけ回ります。
* ``rodEndMatrix`` ・ ``damperEndMatrix``: 2本の腕の先のワールド行列。向きはクランクと同じです。
* ``rodMatrix``: プッシュロッドのワールド行列。原点がサスペンション側の端で、+Xが腕の先を向き、+Zは土台の+Z(クランクの軸)です。
  届く範囲では、ローカル ``(rodLength, 0, 0)`` が腕の先です。
* ``damperMatrix``: ダンパーのワールド行列。原点が車体側の端で、+Xが腕の先を向きます。ローカル ``(damperLength, 0, 0)`` が腕の先です。
* ``crankAngle``: クランクの角度。 ``damperLength``: ダンパーの両端の距離。 ``compression``: 縮み(縮むと正、伸びると負)。
* ``compressionExcess``: ``maxCompression`` ・ ``maxExtension`` を超えた縮み(超えた向きの符号。範囲内は0)。
  バンプストッパーに当たる合図や警告の色の駆動に使えます。
* ``rodExcess``: プッシュロッドの両端の距離の過不足(届かないと正、余ると負、届く範囲は0)。
* ``motionRatio``: ダンパーの縮み / 端の上下動(微分。単位なし)。
* ``branch``: 交点の選び方(+1か-1)。

長さはUIの長さの単位、角度はUIの角度の単位で表示されます(内部はcm・radianで、自動の unitConversion は作りません)。

制限
----

* ばね・減衰・力は計算しません。 ``motionRatio`` は変位の比(ダンパーの速さ / 端の速さ)で、ばね定数の換算(比の2乗)は利用側で行います。
  資料によっては逆数(車輪の動き / ダンパーの動き)をモーションレシオと呼びます。
* ``maxCompression`` ・ ``maxExtension`` はクランクを止めません。超えた量を ``compressionExcess`` に出すだけです。
* 機構は土台のXY平面の中だけで動きます。プッシュロッドの端は土台のYへまっすぐ上下に動くとして計算し、サスペンションのアームの
  弧による横の動きは扱いません( ``rodX`` へ別に接続すれば変えられます。その場合 ``motionRatio`` は ``rodX`` を固定した比です)。
* ``rodExcess`` が0でないとき(ロッドが届かない・余るとき)は、腕がロッドの端の方(届かないとき)か反対(余るとき)を向いて止まり、
  ロッドは腕の先を向きますが先は一致しません。死点の近くでは、小さな上下動で角度が大きく変わります。
  基準の姿勢で一直線の配置は ``ValueError`` です。
* クランクの角度は折り返しません。ロッドの端が腕の基準の向きの真後ろを横切る配置では360度跳びます(通常の配置では起こりません)。
* ダンパーの両端が重なる(長さ0)と、ダンパーの行列の向きが決まりません。
* 土台の負・非一様scaleは対象外です。出力は土台のワールド行列を含むので、変換を持つ親の下のtransformへ接続すると二重変換になります。
* 計算は単精度のノード(multiplyDivide・plusMinusAverage)を通るので、長さの誤差は 0.001 cm 程度、 ``motionRatio`` の誤差は 0.01 程度です。

テスト
------

``mlrig/__tests__/inMaya/unit/setups/test_bellCrank.py`` (``setups`` スイート)で、移動・回転した土台について、
値が式と一致すること、クランクの支点が動かず軸のまわりにだけ回ること、2本の腕の先がクランクに固定であること、
プッシュロッドの端が上下動だけ動くこと、ロッドの両端の距離が常に ``rodLength`` (届かないときは過不足を足した値)であること、
ロッド・ダンパーの行列が腕の先を向くこと、ダンパーの両端の距離が ``damperLength`` であること(角度の式から独立な条件)、
端を上げるとクランクが回ってダンパーが縮み下げると伸びること、 ``motionRatio`` が式の差分とDGの縮みの差分に一致すること、
``maxCompression`` ・ ``maxExtension`` の外の ``compressionExcess`` と復帰、届かない・余るときの過不足と比が0になること、
左右を反転した配置( ``branch = -1`` )、ダンパーを反対側に置いた配置(比が負)、ロッドの長さの指定、生成後の寸法の変更、
土台の移動、UIの単位がradian・meterの場合、引数の検査、生成のUndoを確かめます。Maya 2027で確認しています。

検証動画
--------

``tools/demo_bell_crank.py`` は、新規シーンにクランク(青)・腕の先(水色)・プッシュロッド(黄)・ダンパーの筒(橙)とロッド(紫)・
固定の支点とダンパーの車体側の端(白)、入力のプッシュロッドの端の高さを示す板(赤・半透明)を正面から見る構図で作り、
式と毎フレームの入力値・DG出力をHUDに表示して録画します。
基準の姿勢→端を上げる(ダンパーが縮む)→ ``maxCompression`` を超えて ``compressionExcess`` が出る→範囲へ戻す→
端を下げる(ダンパーが伸びる)→ ``maxExtension`` を超える→さらに下げてロッドが届かなくなり ``rodExcess`` が正になる→戻す、
を記録します。各フレームで、DGの値が式と一致すること、ロッドの両端の距離が ``rodLength + rodExcess`` であること、
ロッドの先が腕の先に一致すること(届かないときは過不足だけ空くこと)、ダンパーのロッドの先が腕の先に一致すること、
``motionRatio`` が縮みの差分と一致することを判定します。

新規シーンを作るため、作業中のMayaへは送りません。次のコマンドは隔離した使い捨てのMaya 2027 GUIを起動して録画し、
終了後に閉じます。結果は ``.maya-output/verification/<実行ID>/`` (``verification.mp4`` ・ ``result.json`` ・
``bell-crank.ma``)に保存し、最新のフォルダーを ``latest-bell-crank.json`` に記録します。

.. code-block:: powershell

   $env:MAYA_VERIFICATION_FFMPEG = "C:/path/to/ffmpeg.exe"
   python tools\demo_bell_crank.py --launch

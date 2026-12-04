メニューのセットアップ例(Setup Samples)
==========================================

上部の **mlrig** メニューの **Setup Samples** から、``mlrig.setups`` の各セットアップを
小さな入力つきで現在のシーンへ作り、すぐに動かして試せます。実体は
``mlrig.setupSamples.SetupSamples`` で、メニューの項目は ``Menu.run("setup:<種類>")`` を呼びます。

- 新規シーンは作りません。``<種類><番号>_sample_grp`` の下に入力をまとめ、名前は既存のノードと
  重ならない連番にします。
- 1回のUndoでサンプル全体を取り消せます。
- 作成後は「動かす対象」(ikHandle・入力のjoint・containerなど)を選択します。
- 入力は既定の色、セットアップの出力を受けるjoint・locatorは緑で表示します。出力は
  ``offsetParentMatrix`` で受けるため、作成直後は入力と重なります(WaveChainは波が見えるよう
  振幅20度で作るので、最初から入力とずれます。WaveFloatも振幅を入れて時刻へ接続するので、最初から入力とずれます)。

.. list-table::
   :header-rows: 1
   :widths: 30 25 45

   * - 項目
     - 選択される対象
     - 試し方
   * - HingeIK - offset knee leg
     - ikHandle
     - 移動すると、膝が横にずれた脚でも膝は1軸だけで曲がる。
   * - PlanarIK - leg with offset bones
     - ikHandle
     - 移動すると、途中にずれた骨がある元の脚がIK用チェーンに追従する。
   * - PoleVectorPlacement - arm
     - 肘のjoint
     - 回すと、緑のlocator(ポールベクターの位置)が肘の外側へ移る。
   * - NoFlipPole - leg with foot-driven knee
     - 足のコントロールのlocator
     - 動かす・ ``rotateY`` で回すと、ポール(緑のlocator)が足の前の向きに付いて動き、膝がその向きへ曲がる。足を股関節の前後へ大きく振っても膝は反転しない。containerの ``kneeTwist`` で脚の軸まわりに膝の向きを回せる。
   * - LimbPin - arm with elbow pin and slide
     - 肘の位置の極ベクトルの操作子(locator)
     - 動かすと、pin=1 なので肘(緑)が操作子の位置へ留まり、上腕と前腕の長さが変わる。手首の目標(locator)を動かすと前腕の長さが変わる。containerの ``pin`` を0へ下げると元の長さへ戻り、 ``slide`` で上腕と前腕の長さの比が変わる(合計は同じ)。
   * - EyelidFollow - eye and lids
     - 目のjoint
     - 回すと、上下のまぶた(緑)が追従する。containerの ``blink`` などで調整する。
   * - JawHinge - jaw
     - 顎のjoint
     - rotateXを回すと、閉じ側は柔らかく止まり、開くと前へずれる。
   * - Piston - cylinder and rod
     - アームのtransform
     - 回すと、シリンダーとロッド(緑)が互いを向く。containerの ``overStroke`` で範囲外を確認する。
   * - TelescopicCylinder - three-stage dump cylinder
     - 先端のlocator
     - 持ち上げると、緑のバレルと3つの段が先端を向き、外側の段から順に伸びる。containerの ``sequence`` を0にすると全段が均等に伸びる。行程の合計を超えると ``overExtension`` が増え、緑の ``tipOut`` が先端に届かなくなる。
   * - CoilSpring - suspension spring
     - 上のlocator
     - ``translateY`` を下げると、巻き(緑の点)の半径を保ったまま間隔だけが縮む。巻き同士が接する長さ(密着長、5巻×0.3cm=1.5cm)より下げると、ばねはそこで止まり、containerの ``coilBind`` に押し込んだ量が出る。
   * - BowString - bow and nock
     - ノックのlocator
     - +Z方向へ引くと、弦(緑)がノックへ向かって伸び、containerの ``drawWeight`` が0から1へ増える。
   * - WaveChain - tail wave
     - container
     - ``phase`` を変えると、波が根元から先へ進む。
   * - RollUpChain - tail rolls up from the tip
     - container
     - ``roll`` を増やすと、8関節の尻尾が先端から1関節ずつ順に曲がり、外へ広がる渦巻き(緑)に巻き取られる(1関節70度、巻く順が1つ後になるごとに0.85倍)。8を超えると全部巻いた所で止まり、containerの ``excess`` に超えた量が出る。 ``rolled`` は止めたroll、 ``totalAngle`` は巻いた角度の合計。
   * - WaveFloat - boat on waves
     - 船のコントロール(locator)
     - 再生すると、船(緑)が2つの波に乗って上下・前後に揺れて傾く。水平に動かすと、その場所の波に乗る。
   * - WheelRoll - wheel
     - 車体のtransform
     - Z方向へ動かすと、車輪(緑)が移動量に合わせて回る。
   * - GearTrain - four gears
     - 駆動側の歯車のjoint
     - ``rotateZ`` で回すと、歯数の比(24:12、同じ軸、20:10)で緑の歯車が逆向き・同じ向きに回る(十字の先が歯車の半径)。containerの ``teeth0`` 〜 ``teeth3`` で歯数、 ``phase1`` 〜 ``phase3`` で歯の合わせを変えられる。
   * - UniversalJoint - bent drive shaft
     - 入力軸のjoint
     - ``rotateX`` で回すと、十字軸(ユニバーサルジョイント)で斜め上へ曲げた出力軸(緑)が回る。十字の先が入力ヨークのピン、緑の短い先が出力ヨークのピン。曲げ角が約30度なので、1回転のうちに出力軸が入力より速い・遅い区間がある。先の点(locator)を動かすと曲げ角が変わる。containerの ``bendAngle`` は曲げ角、 ``speedRatio`` は角速度の比。
   * - ConstantVelocityJoint - bent drive shaft
     - 入力軸のjoint
     - ``rotateX`` で回すと、等速ジョイントで斜め上へ曲げた出力軸(緑)が入力と同じ角度だけ回る(UniversalJointのような揺れが無い)。十字の先は軸に垂直な目印。ボールの並ぶケージ(緑の4本の先)は曲げ角の半分だけ傾く。先の点(locator)を動かすと曲げ角が変わる。containerの ``bendAngle`` は曲げ角。
   * - TripodJoint - plunging inner joint
     - 外側の継手のlocator
     - 上下に動かすと、シャフトの長さを保ったまま緑のスパイダーがハウジングの軸に沿って滑る(長い緑の先がシャフト、先端が外側の継手の位置)。containerの ``plunge`` は滑った量で、 ``minPlunge`` ・ ``maxPlunge`` の範囲を超えると ``overPlunge`` と ``stretch`` (シャフトの伸び縮み)が出る。
   * - ForearmPronation - radius around the ulna
     - 手のjoint
     - ``rotateX`` で回すと、緑の橈骨が尺骨の周りを回る(回内・回外)。containerの ``pronation`` は回内の角度で、 ``pronationLimit`` ・ ``supinationLimit`` を超えると ``excessPronation`` が増え、緑は柔らかく止まる。
   * - RibBreathing - ribs and sternum from one breath value
     - ``breath`` のjoint
     - ``translateY`` を上げると吸い、下げると吐く。緑の肋骨が2つの軸で回り、胸骨が付いて動く。containerの ``effectiveBreath`` は制限後の呼吸の値で、 ``minBreath`` ・ ``maxBreath`` を超えると ``excessBreath`` が増え、緑は柔らかく止まる。
   * - AckermannSteering - car front wheels
     - ハンドルのjoint
     - ``rotateZ`` で回すと(比 -1/8)、緑の左右の前輪がアッカーマンの幾何で内輪を外輪より大きく切る(十字の先が車輪の半径、短い先が車軸の向き)。containerの ``ackermann`` を0にすると左右が同じ角度になる。
   * - TreadBelt - tank tread
     - 車体のtransform
     - ``translateZ`` で前へ動かすと、長円の曲線の上の16枚の板(緑)が巡回し、地面側の板はその場に止まるように回る。containerの ``phase`` で全体をずらせる。
   * - RockerRoll - rocking chair runner
     - container
     - ``roll`` を変えると、円弧の脚(緑)の接地点が円弧の上を移り、底が滑らずに前後へ転がる。 ``radius`` で円弧の半径を変えられる。
   * - OutlineBank - box tilting on its base outline
     - コントロールのlocator
     - ``rotateX`` ・ ``rotateZ`` を回すと、箱(緑)が傾けた側の底の縁(正方形の輪郭の曲線の上の点)を支点に傾く。containerの ``pivot`` が支点、 ``reach`` で角への寄り方を変えられる。
   * - CrankSlider - engine crank and piston
     - クランクのjoint
     - ``rotateZ`` で回すと、長さ6のロッド(緑)がクランクのピンに付いたままピストンへ向き、ピストン(緑)がY軸に沿って上下する。containerの ``rodLength`` でロッドの長さを変えられる。
   * - FourBarLinkage - crank, coupler and rocker
     - クランクのjoint
     - ``rotateZ`` で回すと、長さ5のカプラー(緑)がクランクのピンに付いたまま関節へ向き、長さ4のロッカー(緑)が右の支点を中心に往復する。containerの ``couplerLength`` ・ ``rockerLength`` で棒の長さ、 ``transmissionAngle`` で伝達角、 ``excess`` で届かない量を見られる。
   * - CrossedKneeLinkage - knee with crossed ligaments
     - container
     - containerの ``flexion`` を変えると、脛(緑)が交差する2本の靭帯(緑)に吊られたまま、転がりながら後ろへ滑る。小さな緑のjointが瞬間回転中心(2本の靭帯の線の交点)で、曲げるほど後ろ・上へ移る。 ``aclLength`` ・ ``pclLength`` で靭帯の長さ、 ``excess`` で届かない量を見られる。
   * - PatellaFollow - kneecap pulled by the patellar tendon
     - 脛のjoint
     - ``rotateZ`` をマイナスへ回して膝を曲げると、膝蓋骨(緑)が長さ一定の膝蓋腱(緑、膝蓋骨から脛骨粗面へ)に引かれ、大腿骨の溝の円弧に沿って下・後ろへ滑る。containerの ``grooveAngle`` で溝の上の角度、 ``grooveRadius`` ・ ``tendonLength`` で溝の半径・膝蓋腱の長さ、 ``excess`` で届かない量を見られる。
   * - ScissorLift - three-stage scissor lift
     - container
     - containerの ``height`` を変えると、3段のX字の腕(緑、先の子jointが腕の反対の端)が真ん中で交わったまま開閉し、台(緑、上)が上下し、右の滑る足(緑)が左右へ動く。
   * - Umbrella - eight ribs opened by the runner
     - container
     - containerの ``slide`` (付け根からランナーまでの距離)を小さくすると、ランナー(緑)が中棒を上がり、受け骨(緑)に押されて8本の親骨(緑)が開く。3で水平、9で閉じ、範囲(1〜9)の外は端で止まって ``excess`` に超えた量が出る。
   * - BeltDrive - two pulleys and a belt
     - container
     - containerの ``rotation`` で駆動プーリー(緑、半径2)を回すと、従動プーリー(緑、半径1)が2倍の速さで同じ向きに回る。 ``distance`` ・半径を変えるとベルトの上下の直線部(緑)が両方の円に接したまま動き、 ``crossed`` で十字掛け(逆回り)になる。 ``distance`` が近すぎると端で止まり ``excess`` に足りない量が出る。
   * - MacPhersonStrut - lower arm, strut and knuckle
     - container
     - containerの ``travel`` (車輪の上下動)を変えると、ロワアーム(緑)が支点のまわりに回り、ストラット(緑)が上の取り付け点からボールジョイントを向いて伸び縮みし、ナックル(緑)がストラットと同じだけ傾く( ``camber`` )。 ``bump`` ・ ``droop`` (既定1.5)の外は端で止まり ``excess`` に超えた量が出る。
   * - IrisDiaphragm - six aperture blades and the ring
     - container
     - containerの ``stop`` (絞りの段数)を増やすと、6枚の羽根(緑)が支点のまわりに回って開口が狭まり(1段で面積が半分)、駆動リング(緑)が回る。全開(半径3)・最小(半径0.3)の外は端で止まり ``excess`` に超えた量が出る。
   * - DoubleWishbone - upper arm, lower arm and knuckle
     - container
     - containerの ``travel`` (車輪の上下動)を変えると、ロワアーム(緑)とアッパーアーム(緑)が支点のまわりに回り、ナックル(緑)が両方のボールジョイントをつないだまま傾く( ``camber`` )。 ``bump`` ・ ``droop`` (既定1.5)の外は端で止まり ``excess`` に超えた量が出る。
   * - TieRodSteering - rack, tie rod and steering arm
     - container
     - containerの ``rack`` (ラックの動き)を変えると、タイロッド(緑)がステアリングアームを押し引きして、ナックル(緑)がキングピン軸のまわりに回る( ``steerAngle`` )。 ``travel`` (車輪の上下動)を変えると、ラックを動かさなくても舵が変わる( ``bumpSteer`` )。 ``rackLimit`` (既定1)の外は端で止まり ``rackExcess`` に超えた量が出る。
   * - AntiRollBar - bar, two arms and drop links
     - container
     - containerの ``leftTravel`` ・ ``rightTravel`` (左右の車輪の上下動)を変えると、リンク(緑)が腕の先を押し引きして、腕(緑)が棒の軸のまわりに回る。左右が同じなら棒の5点(緑)はそろって回り、違うと右から左へ少しずつねじれる( ``twist`` )。 ``maxTwist`` (既定30度)を超えた分が ``twistExcess`` に出る。
   * - BellCrank - pushrod, rocker and damper
     - container
     - containerの ``travel`` (プッシュロッドの端の上下動)を変えると、プッシュロッド(緑)がクランク(緑)を支点のまわりに回し( ``crankAngle`` )、もう一方の腕がダンパー(緑)を縮める( ``compression`` )。 ``maxCompression`` ・ ``maxExtension`` (既定1)を超えた分が ``compressionExcess`` に出て、 ``motionRatio`` に縮みと上下動の比が出る。
   * - CableSag - hanging cable between two posts
     - 右の留め具のlocator
     - ``translateX`` で左へ近づけるほど、2本の柱の間のケーブルの9点(緑)が深く垂れ、containerの ``length`` (既定9.6)以上離すと一直線に張る。
   * - RotationMinimizingFrames - points
     - 点のlocator
     - 点を動かすと、ねじれを抑えた向き(緑)が点列に沿って付く。
   * - RotationMinimizingFrames - curve
     - 曲線
     - CVを動かすと、曲線の接線に沿った向き(緑)が付く。
   * - Ribbon - five controls
     - 中央のコントロール(locator)
     - 動かす・回すと、帯(テンプレート表示)とその上の7つの向き(緑)が付いてくる。containerの ``width`` ・ ``position<番号>`` も試せる。
   * - ChainNet - fin with two master chains
     - 親チェーンAの2つ目のjoint
     - ``rotateZ`` で回すと、間の3本の子チェーン(緑)が containerの ``bias0`` 〜 ``bias2`` (0.25・0.5・0.75、Bの動きを使う割合)で付いてくる。親チェーンBを回しても同様。子チェーンの節はそのまま手付けで回せる。
   * - LeafJoints - squash arm for export
     - 肘のjoint
     - ``scaleY`` ・ ``scaleZ`` を変えると、書き出し用の肘の葉のjoint(緑)だけが太り、枝のjointと手首・手の先の葉(緑)は scale 1 のまま腕に付いてくる(作成時の肘は scale 0.8・1.6・1.6)。
   * - BodyProportion - body shape parameters
     - container
     - ``armLength`` ・ ``shoulderWidth`` ・ ``legLength`` ・ ``armThickness`` を変えると、体格調整用の骨(緑)の移動・スケールが標準の体格から変わる(-1〜1、太さは-1〜2でclamp。負の側は短く・細くする別の量)。
   * - MetaSpread - palm metacarpals
     - 小指側の中手骨のjoint
     - 回すと、間の2本の中手骨(緑)が1/3・2/3の割合で付いてくる。人差し指側を回しても同様。
   * - NeckHeadSplit - head control shared by the neck
     - 頭の前の円のコントロール
     - 回すと、回転が首の3つの関節へ1/4ずつ分かれて首(緑)がしなり、頭(緑)はコントロールと同じ向きになる(灰色は元の首と頭)。containerの ``weight0`` 〜 ``weight2`` で首の各関節の割合を変える。
   * - FootRoll - reverse foot
     - container
     - ``roll`` を負にするとかかと、正にすると母指球、30度を超えるとつま先を支点に足(緑)が転がる。 ``bank`` で内外の縁を支点に傾き、 ``swivel`` ・ ``toeTap`` も試せる。足のコントロール(locator)を動かすと足全体が付いてくる。
   * - MuscleBulge - biceps
     - 肘のjoint
     - ``rotateZ`` で曲げると、上腕の中央の補助骨(緑)が60度から膨らみ始め、140度で最大になり、少し外(+Y)へ押し出される。ひねり( ``rotateX`` )だけでは膨らまない。
   * - PumpUp - amplify the biceps helper
     - pumpのlocator
     - 上へ動かす( ``translateY`` = pump)と、肘の曲げで膨らむ補助骨(既定の色、MuscleBulge)を増幅した骨(緑)が太くなる。肘の ``rotateZ`` を曲げた状態では、補助骨の膨らみの変化も1.5倍ずつ増える。pumpが0なら2つは一致する。
   * - GroundTilt - four feet
     - 左前足のlocator
     - 上下すると、胴体(緑)が4本の足の面に合わせて傾き、平均の高さの変化だけ上下する。胴体のlocatorを動かす・回すと付いてくる。containerの ``tilt`` ・ ``height`` も試せる。
   * - CenterOfMass - stick figure balance
     - 背骨のjoint
     - ``rotateX`` で前へ倒すと、全身の重心(緑、 ``_comOut``)が前へ移り、床への投影(緑、 ``_floorOut``)が両足首の間から外れて containerの ``balance`` が増える。腕・脚のjointを回しても重心が動く。containerの ``mass<i>`` で体節の重さを変えられる。
   * - SkirtLegOffset - skirt and two legs
     - 左の股関節のjoint
     - ``rotateX`` を負にして脚を前へ上げると、脚に近い前側のスカートの骨(緑)が脚から離れる向きへ開き、後ろの骨は動かない。 ``rotateZ`` で横へ開くと横の骨が開く。containerの ``clearance`` ・ ``maxAngle`` ・ ``spread`` ・ ``weight`` も試せる。
   * - LipZip - sticky lips
     - container
     - ``zipLeft`` ・ ``zipRight`` を0から上げると、左・右の口角に近い組から順に上唇・下唇(緑)が閉じ合わさる。 ``meetHeight`` で合わさる高さ、 ``falloff`` で閉じる途中の幅を変えられる。入力のlocatorを動かすと付いてくる。
   * - SquashBox - four sides
     - container
     - ``top`` ・ ``bottom`` ・ ``outer`` ・ ``inner`` を正にするとその辺が外へ伸び、負にすると潰れる(反対の辺は動かない)。出力(緑、子jointが箱の角)は ``volume`` の割合で直交する向きが細く・太くなる。箱の基準のlocatorを動かすと付いてくる。
   * - PlaneCollision - soft floor
     - 足のコントロールのlocator
     - 下げると、出力(緑)が床から ``radius`` + ``softness`` (1.5cm)の高さで柔らかく止まり始め、少し傾いた床(locator)より下へは沈まない。床を回す・動かすと面が付いてくる。containerの ``softness`` を0にすると硬く止まる。
   * - SphereCollision - soft head collider
     - 手のコントロールのlocator
     - ``translateX`` を下げて頭の球(locator、半径3cm)へ近づけると、出力(緑)が表面から ``softness`` (1cm)の距離で柔らかく止まり始め、球の中へは入らない。球を動かすと押し出す向きが付いてくる。containerの ``penetration`` は押し込んだ深さ、 ``softness`` を0にすると硬く止まる。
   * - CapsuleCollision - soft thigh collider
     - スカートのコントロールのlocator
     - ``translateX`` を下げて太もものカプセル(股関節と膝のlocatorを結ぶ軸、半径は股関節側2.5cm・膝側1.8cm)へ近づけると、出力(緑)が表面から ``softness`` (1cm)の距離で柔らかく止まり始め、カプセルの中へは入らない。上下へ動かすと先細りの半径に沿い、軸の端より先では端の半球に沿う。膝のlocatorを動かすと軸が付いてくる。containerの ``parameter`` は軸上の位置(0〜1)。
   * - EllipsoidCollision - soft chest collider
     - 手のコントロールのlocator
     - ``translateZ`` を下げて胸の楕円体(locator、横4cm・縦5cm・前後2.5cm、Zに15度傾けたもの)へ近づけると、出力(緑)が表面から ``softness`` (1cm)の距離で柔らかく止まり始め、楕円体の中へは入らない。中で上下・左右へ動かすと、向きごとに違う半径の表面に沿う。胸のlocatorを回転させると軸の向きが付いてくる。containerの ``directionRadius`` は今の向きでの楕円体の半径。
   * - ScapulaGlide - shoulder blade on ribcage
     - 肩甲骨のコントロールのlocator
     - コントロールを動かすと、出力(緑)は胸郭の楕円体(locator、横4cm・縦5cm・前後3cm)の表面へ放射方向に吸い付いたまま背中の上を滑り、表面から ``offset`` (0.3cm)だけ浮く。出力のZ軸(子joint)は表面の外向きの法線、Y軸はコントロールのY軸へ揃う。containerの ``distance`` はコントロールが表面から離れている距離(放射方向)、 ``normal`` は外向きの法線。
   * - BoxCollision - soft rounded table edge
     - 手のコントロールのlocator
     - ``translateY`` を下げて机の天板の箱(locator、幅10cm・厚さ2cm・奥行6cm、角の丸め0.5cm、Yに20度回したもの)へ近づけると、出力(緑)が上の面から ``softness`` (1cm)の距離で柔らかく止まり始め、箱の中へは入らない。面の上を横へ動かしても面に垂直に止まって滑らず、縁の外へ出すと丸めた角に沿って側面へ回り込む。containerの ``normal`` は今押し出している向き。
   * - TorusCollision - soft hoop collider
     - 手のコントロールのlocator
     - ``translateX`` を下げてスカートの骨組みの輪(locator、芯の円の半径4cm・管の半径0.8cm、局所Yが軸)へ近づけると、出力(緑)が管の表面から ``softness`` (1cm)の距離で柔らかく止まり始め、管の中へは入らない。上下へ動かすと管の断面の円に沿って回り込み、輪の内側(穴)は通り抜けられる。containerの ``height`` は輪の平面からの高さ、 ``axisDistance`` は軸からの距離。
   * - SpaceBlend - world, chest and hand
     - 手の空間のlocator
     - 動かすと、worldと手の空間に半分ずつ追従する出力(緑)が、手の動きの半分だけ付いてくる。containerの ``weight0`` (world)・ ``weight1`` (胸)・ ``weight2`` (手)を変えると、割合に応じて追従先が混ざる(作成時の位置からは跳ねない)。
   * - CameraAngleReader - face and camera
     - カメラのlocator
     - 頭(正面は+Z)の周りに動かすと、頭の前・左・右・上・下・後ろに置いた緑のlocatorの大きさ(その方向の重み)が連続に移り変わる。重みの和は常に1。containerの ``yawRange`` ・ ``pitchRange`` ・ ``backFade`` で重みが1になる角度を変えられる。
   * - DollyZoom - camera keeps the subject size
     - カメラのtransform
     - ``translateZ`` で前後に動かすと、カメラの焦点距離(containerの ``focalLength``)が被写体までの距離に比例して変わる。カメラから覗く(Panels > Perspective)と、被写体と緑のjointの幅(画面の横幅)はそのままで、奥の柱の広がりだけが変わる。containerの ``weight`` を0にすると元の焦点距離、 ``frameWidth`` で写す幅を変えられる。
   * - OverShoulderCamera - conversation shot
     - 奥の人物の頭のjoint
     - 動かすと、手前の人物の肩越しのカメラ(緑のjoint)が付いていき、カメラから覗く(Panels > Perspective)と奥の人物の頭は画面の右上の三分割の位置に写る。カメラは2人を結ぶ線の同じ側に留まる。containerの ``side`` を -1 にすると反対側、 ``angle`` ・ ``distance`` ・ ``height`` ・ ``screenX`` ・ ``screenY`` で構図を変えられる。
   * - LiveMirror - mirror left arm pose to the right
     - 左の肩のjoint
     - 左の肩・肘・手首を回すと、右の緑のjointがキャラクターのルートのYZ面で鏡に映した姿勢(Behavior)へ付いてくる。ルート( ``liveMirror<番号>_root`` )を動かす・回すと対称面も一緒に動く。右のjointの ``rotate`` 等は空いていて鏡像の上に上乗せできる。containerの ``weight`` を0にすると右は作成時の姿勢へ戻る(肘・手首は ``_elbowMirror`` ・ ``_handMirror`` のcontainer)。
   * - EyeHighlight - catchlight follows the camera
     - カメラのlocator
     - 動かすと、左右の眼球(球のjoint)の表面の緑のハイライトが、カメラと光( ``_light`` のlocator)の中間の向きの点へ移る。眼球を回してもハイライトはカメラ・光から見た位置に留まる。containerの ``follow`` を0にすると瞳の中心( ``_leftPupil`` )の位置に留まり、 ``radius`` で眼球の表面からの距離を変えられる(右目は ``_rightHighlight`` のcontainer)。
   * - UnevenGround - feet and hips on a slope and a step
     - 左足の下の地面のlocator
     - 上下・回転すると、左足(緑の ``_leftFootOut`` )が地面の高さと傾きに載って付いてくる。腰(緑の ``_hipsOut`` )は低い方の足の地面に合わせて下がる。足のlocator( ``_leftFootCtrl`` ・ ``_rightFootCtrl`` )は平らな床の上の動きで、動かすとその位置の地面の高さで載り直す。containerの ``height`` ・ ``align`` ・ ``hips`` で補正の割合、 ``floorHeight`` で床の高さを変えられる。
   * - HipSwing - swing the hips, keep the chest
     - 振りのコントロールのlocator( ``_swingCtrl`` 、背骨の根元の位置)
     - 回すと、緑の腰( ``_hipsOut`` )と脚だけがコントロールの位置を支点に振れ、緑の背骨・胸・首( ``_spineOut`` )は傾かずに元の向きを保つ。containerの ``stabilize`` を0にすると上体も腰と一緒に回り、 ``swing`` で振りの割合を変えられる。COG( ``_cog`` のlocator)を動かすと全体が付いてくる。
   * - BoxRoll - box tumbles edge over edge
     - BoxRoll のcontainer
     - ``roll`` を変えると、緑の箱( ``_boxOut`` )が前の下の縁を支点に傾き、90度を超えると支点が次の縁へ移って縁から縁へ転がる。底は床へ潜らず、90度ごとに平らに着く。containerの ``step`` ・ ``travel`` で何段転がったかと進んだ距離が分かる。
   * - GenevaDrive - intermittent indexing wheel
     - 駆動輪のjoint
     - ``rotateZ`` で回すと、ピン(駆動輪の先)が溝に入っている約1/4回転の間だけ、緑の従動輪(十字の先が溝の向き)が逆向きに90度送られ、残りの間は止まる。containerの ``engaged`` は溝に入っている間1、 ``speedRatio`` は従動輪の角速度の比(溝の中央で最大)、 ``step`` は駆動輪の回転数。
   * - CamFollower - dwell, rise, dwell, return
     - カムのjoint
     - ``rotateZ`` で回すと、上の緑の従動節がカムの輪郭(子の曲線)に乗ったまま、下の休止・120度かけての上昇(1cm)・60度の上の休止・120度かけての下降を繰り返す。containerの ``lift`` は変位、 ``velocity`` はカムの角度あたりの速さ、 ``riseProgress`` ・ ``returnProgress`` は上昇・下降の進み(0〜1)。
   * - QuickReturn - slotted lever, slow out and fast back
     - クランクのjoint
     - ``rotateZ`` で回すと、ピン(クランクの先)に押されて緑のレバーが下のピボットのまわりに左右へ約23.6度ずつ振れ、上の緑のラムが横に往復する。往き(クランクの約227度)はゆっくり、戻り(約133度)は速い。containerの ``returnStroke`` は戻りの間1、 ``speedRatio`` はレバーの角速度の比、 ``slotDistance`` はピボットからピンまでの距離。
   * - WhitworthQuickReturn - full-turn lever and rod
     - クランクのjoint
     - ``rotateZ`` で回すと、ピン(クランクの先)に押されて緑のレバーがクランクの円の内側のピボットのまわりを速さを揺らしながら一緒に回り、腕の先から連接棒で押された緑のラムが横に6cm往復する。往き(クランクの240度)はゆっくり、戻り(120度)は速い。containerの ``returnStroke`` は戻りの間1、 ``speedRatio`` はレバーの角速度の比、 ``lag`` はクランクとの角度の差。
   * - ScotchYoke - pure harmonic slotted yoke
     - クランクのjoint
     - ``rotateZ`` で回すと、ピン(クランクの先)が緑のヨーク(上下に伸びる溝の枠)の溝を滑りながら押し、ヨークが x = r cos θ の単振動で横に6cm往復する。ヨークの子の緑のブロックはピンと一緒に溝の中を上下に動く。containerの ``travel`` は行程の位置(0〜1)、 ``velocity`` ・ ``acceleration`` はクランクの角度あたりの速さと加速度、 ``returnStroke`` は生成時の端へ戻る間1。
   * - EllipticTrammel - two sliders draw an ellipse
     - クランクのjoint
     - ``rotateZ`` で回すと、クランクの先(棒の中点)に引かれて緑のスライダーAが横に、緑のスライダーBが縦に往復し、Aに付いた棒はクランクと逆向きに回る。棒の先(Aから6cm、Bを越えた先)の緑のlocatorは横の半軸2cm・縦の半軸6cmの楕円を描く。containerの ``penX`` ・ ``penY`` はその点の移動、 ``rodAngle`` は棒の回転。
   * - OldhamCoupling - offset shafts turn together
     - 入力軸のjoint
     - ``rotateZ`` で回すと、横に2cmずれた緑の出力軸が同じ角度で回り、緑の円板(直交する2本の突起)が同じ角度で自転しながら、中心が2本の軸の間を直径とする円(半径1cm)を2倍の速さで回る。containerの ``inputSlide`` ・ ``outputSlide`` は2つの溝の中の円板の中心の位置、 ``orbitAngle`` は公転の角度 2θ 。
   * - PlanetaryGear - sun, planets and carrier
     - 太陽歯車のjoint
     - ``rotateZ`` で回すと、内歯車を固定した緑のキャリア(3本の腕)が同じ向きに1/3の速さで回り(太陽24歯・遊星12歯・内歯車48歯)、腕の先の緑の遊星歯車3つがキャリアに対して逆向きに、太陽歯車の2倍の割合で自転する。containerの ``carrierAngle`` はキャリアの回転、 ``planetSpin`` はキャリアに対する自転、 ``planetAngle`` は固定した空間での自転。
   * - DifferentialGear - case drives left and right wheels
     - デフケースのjoint
     - ``rotateX`` で回すと、右のサイドギヤを止めたまま緑の左のサイドギヤが同じ向きに2倍の速さで回り(左 = 2 ケース - 右)、ケースの十字軸の上下の緑のスパイダー2つが十字軸のまわりに自転する(サイド16歯・スパイダー10歯)。右のサイドギヤを回すと左は逆向きに回る。containerの ``caseAngle`` はケースの回転、 ``sideSpin`` は左のケースに対する回転、 ``spiderSpin`` はスパイダーの自転の大きさ。
   * - PeaucellierLinkage - crank circle to exact straight line
     - クランクのjoint
     - ``rotateZ`` で回すと、クランクの先 P が固定点を通る円を描き、2本の腕が菱形を保つ向きへ開閉して、緑のペン(locator)が固定点から5.25cm離れた縦の直線の上だけを動く(腕5cm・菱形の辺2cm・クランク2cm)。約±82.8度を超えると菱形がつぶれる端で止まる。containerの ``qX`` は常に5.25、 ``qY`` はペンの移動、 ``excessAngle`` は端を超えた量。
   * - Pantograph - pen copies the tracer at a fixed ratio
     - なぞる点のlocator
     - ``translateX`` ・ ``translateY`` で動かすと、緑のペン(locator)が固定点を中心に2倍の動きをし、固定点の腕(4cm)とその子の棒(4cm)がなぞる点へ届く向きへ曲がる。固定点から8cmより遠くへ動かすと、向きを保ったまま腕が伸びきった所で止まる。containerの ``qU`` ・ ``qV`` はペンの位置、 ``excess`` は届く範囲を超えた量、 ``armAngle`` ・ ``linkAngle`` は腕と棒の角度。
   * - Swashplate - tilted plate pitches rotor blades
     - 斜板のlocator
     - ``translateY`` で上げると3枚の緑のブレードが同じだけピッチし(コレクティブ)、 ``rotateX``・``rotateZ`` で傾けるとブレードごとにピッチが変わり、ローターの joint を ``rotateY`` で回すと1回転で1周期上下する(サイクリック。リンク半径2cm・ホーン1.5cm)。ピッチは±30度で止まる。containerの ``collective`` は軸の上の斜板の高さの変化、 ``bladePitch[i]`` はピッチ角、 ``linkExcess[i]`` は上限を超えた量。
   * - StewartPlatform - six legs follow a free platform
     - 天板のlocator
     - 動かす・回すと、6本のシリンダー(locator)が天板側の取り付け点を向き、緑のロッド(locator)がその点まで進む(台座の半径3cm・天板の半径2cm・高さ4cm)。脚の長さは3〜6cmで止まり、超えるとロッドが取り付け点から離れる。containerの ``length[i]`` は脚の長さ、 ``excess[i]`` は範囲を超えた量、 ``maxExcess`` はその最大、 ``reachable`` はすべての脚が範囲内なら1。
   * - UiSlider - face panel slider
     - 枠の中のコントロール
     - 枠(テンプレート表示の正方形)の中で動かすと、周りの8つの緑のlocatorの大きさ(その方向・角の重み)が変わる。コントロールは枠の外へ出ない。
   * - ComboWeight - smile combo corrective
     - 左の口角のlocator
     - 作成時は右の口角(locator)を上げてあり、口の真ん中の補助骨(緑のjoint)が半分上がる。左の口角の ``translateY`` を 0〜1 で上げると、補正しない場合(赤のlocator)は真ん中が口角の高さまで上がるが、組み合わせのウェイト ``both`` (上の左の緑のlocatorの大きさ)で戻す分を足すので、両方を1にすると緑の骨は元の高さへ戻り、口角だけが上がった形になる。上の右の緑のlocatorは左のウェイトが0.5で最大になる途中のウェイト ``leftHalf`` 。
   * - VirtualChain - flat tail controls as FK
     - 根元のコントロール(locator)
     - 同じ親の下に兄弟として並べた4つのコントロールを、仮想のFK階層でつないである。根元を回すと先のコントロールと中の緑の骨がすべて付いてくる(アウトライナー上は平らなまま)。containerの ``follow1`` 〜 ``follow3`` を0にすると、そのつなぎだけ前を追わなくなる。
   * - StickyControl - control on a skinned surface
     - 下のjoint
     - 回すと2本のjointでスキンした平面が曲がり、表面に貼り付いた緑のコントロールが同じ場所に付いていく。コントロール自体も表面の上で動かせる。
   * - FkIkChain - tail FK/IK blend
     - IKの先端のコントロールのlocator
     - 動かすと、Spline IKの尻尾が曲がり、FK(まっすぐのjoint)とIKを ``blend`` =0.5で混ぜた出力(緑)が中間の弧を描く(節の間の長さは保たれる)。containerの ``blend`` を0にするとFKだけ、1にするとIKだけに一致し、FKのjoint・IKのlocatorの表示が ``fkVisibility`` ・ ``ikVisibility`` で切り替わる。
   * - SlidingFk - tail with two sliding controls
     - 1つ目のコントロールのlocator
     - ``rotateZ`` を回すと、containerの ``position0`` (0.25)の近くの節へ回転が分かれ、出力(緑)の尻尾がその辺りで曲がる。 ``position0`` を変えると曲がる場所がチェーンに沿って移り、 ``falloff0`` で曲がる範囲の広さが変わる。2つ目のコントロールは ``position1`` (0.75)の辺りを曲げる。
   * - SwingLimit - shoulder
     - 入力のjoint
     - 回すと、楕円の範囲で柔らかく止まった向き(緑)になる。
   * - AsymmetricSwingLimit - shoulder
     - 入力のjoint
     - 回すと、向きごとに上限の違う範囲で止まる。
   * - TwistLimit - forearm
     - 入力のjoint
     - rotateXでねじると、-45〜45度で柔らかく止まる。
   * - SwingTwist - swing only
     - 入力のjoint
     - 回すと、ねじれを除いたSwingだけの向き(緑)になる。
   * - RotationFollow - half rotation
     - 入力のjoint
     - 回すと、回転の半分だけ追従する。
   * - ConeReader - shoulder cone
     - 上腕のjoint
     - 回すと、containerの ``weight`` がコーンとの一致度に応じて1から0へ変わる。

スクリプトから作る場合:

.. code-block:: python

   from mlrig.setupSamples import SetupSamples

   sample = SetupSamples.build("hingeIK")
   print(sample.root, sample.target, sample.container)

試験は ``mlrig/__tests__/unit/root/test_setupSamples.py`` で、全項目について作成・対象の操作による
出力の変化・作成直後の出力と入力の一致・Undo/Redo・名前の連番・``Menu.run`` 経由の実行を確かめます。
メニューの表示そのもの(``cmds.menuItem``)はGUIでのみ作られるため、mayapyの試験では扱いません。

制限:

- サンプルの寸法はcm・度を前提にしています。
- AutoClavicleなど、作業中のセットアップは含めていません。項目を足すときは
  ``SetupSamples.ITEMS`` と試験の ``CHANGES`` を一緒に更新します。

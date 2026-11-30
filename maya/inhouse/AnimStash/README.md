# AnimStash

ポーズ・アニメーション・選択セット・ミラーの表を、自分で選んだフォルダー(ライブラリ)へ保存して使い回すツールです。
処理は `python/animStash/core`(mlib で書き、Qt を使わない)、画面は `python/animStash/ui`(PySide2/PySide6)に分けています。
ほかのインハウスのツールには依存しません(依存するのは mlib だけ)。

## 開き方

- HTools > animation > animStash
- スクリプト: `import animStash; animStash.toggle()`

最初は浮いた窓で開き、Maya のほかの窓と同じようにドックできます。Maya の起動時には開きません。

## 画面

| 場所 | 内容 |
|---|---|
| 上 | ライブラリの切り替え(`+` で登録、`-` で登録を外す)、検索(名前・タグ・説明)、種類の絞り込み、Save(Pose・Animation・Selection Set・Mirror Table)、New Folder、Refresh |
| 左 | ライブラリのフォルダーの木(右クリック: New Folder・Rename・Delete・Show in Explorer) |
| 中央 | 項目の一覧(サムネイル。下の色の帯が種類: 青=ポーズ、橙=アニメーション、緑=選択セット、紫=ミラーの表。右クリック: Rename・Delete・Show in Explorer) |
| 右 | 選んだ項目の大きな画像・情報・タグ・説明と、適用の操作。アニメーションは、画像にマウスを乗せると連番が動く |

項目をダブルクリックすると、右側の今の選択肢で適用します(ポーズ・アニメーションは貼る、選択セットは選ぶ)。

### 貼る先の選択肢(ポーズ・アニメーション)

- **Selected only**: 選んでいるノードだけへ貼る。
- **Use namespace of selection**: 選んでいるノードの名前空間が保存したときと違えば、その名前空間のキャラクターへ貼る
  (保存した名前・選んだノードのどちらも名前空間が1種類のときだけ)。
- **Mirror**: 左右を入れ替えて貼る。表は Default table か、ライブラリに保存したミラーの表から選ぶ。

### 種類ごとの操作

- ポーズ: **Blend** のスライダー(-30〜130%)をドラッグすると、今のポーズから保存したポーズへ寄せながら試せます
  (離したときに1回の Undo になります)。**Set keys** で、貼ったアトリビュートへキーを打ちます。整数・bool・enum の値は 100% 以上のときだけ切り替えます。
- アニメーション: **Paste** は Replace(保存した範囲を置き換え)・Insert(後ろのキーをずらして差し込む)・Merge。
  **Start at current time** をオンにすると現在の時刻から貼り、オフにすると Offset のフレームだけずらします。
- 選択セット: Select・Add・Remove。
- ミラーの表: 左右の名前の組と、反転するアトリビュートを表示します。

## ライブラリの形

ライブラリはふつうのフォルダーです。その下のフォルダーが分類、拡張子つきのフォルダーが項目になります。

```
<ライブラリ>/body/walk.anim/
  data.json        保存したデータ
  meta.json        種類・作った人・日時・Maya の版・元のシーン・タグ・説明・対象の数・範囲
  thumbnail.jpg    1枚の画像
  sequence/0001.jpg …  連番(アニメーションだけ。最大60枚)
```

- 種類は拡張子で見分けます: `.pose`・`.anim`・`.set`・`.mirror`。
- 保存は一時のフォルダーへ書いてから入れ替えるので、途中で失敗しても壊れた項目は残りません。
- 削除した項目・フォルダーは、ライブラリの `.trash` へ移します(消しません)。
- 登録したライブラリの一覧は Maya のプリファレンス(optionVar の `animStashLibraries`・`animStashCurrentLibrary`)に覚えます。
- ポーズとアニメーションの `data.json` の形式名は `mlib.pose`・`mlib.animation` です(Anim Bar が保存するファイルと同じ形)。

## ミラーの決まり

- 左右の名前の組(既定): `L_`/`R_`・`_L`/`_R`・`Left`/`Right`・`left`/`right`・`lf`/`rt`・`_l`/`_r`・`l_`/`r_`。
- 左右のコントロール(反対側の名前を作れるもの)は、値を反対側へ貼り、`translateX` の符号を変えます。
- 中心のコントロール(反対側の名前を作れないもの)は、同じノードへ `translateX`・`rotateY`・`rotateZ` の符号を変えて貼ります。
- 名前の組・反転するアトリビュートは、Save > Mirror Table で保存した表に変えられます。

## スクリプトから使う

```python
import mlib
from animStash.core.library import Library
from animStash.core.mirror import MirrorTable
from animStash.core.poseItem import PoseItem

library = Library("D:/animStash/projectA")
item = PoseItem.create(library.folderPath("body"), "relax", mlib.ls(selection=True), tags=["idle"])
item.apply(weight=0.5)                    # 半分だけ寄せる
item.apply(mirror=MirrorTable(), key=True)  # 左右を入れ替えて貼り、キーを打つ
[found.name for found in library.search("relax", kinds=["pose"])]
```

## テスト

```bat
"%ProgramFiles%\Autodesk\Maya2027\bin\mayapy.exe" maya\inhouse\AnimStash\python\animStash\__tests__\run_tests.py
py -3 maya\inhouse\AnimStash\python\animStash\__tests__\run_gui.py --versions 2022 2027
```

`run_tests.py` は core を mayapy で確かめます。`run_gui.py` は使い捨ての Maya GUI で窓を開き、保存・一覧・検索・ブレンド・ミラー・貼り付け・
選択・サムネイルの撮影を確かめて、画像と結果を `__tests__/_output/` に残します(Git 対象外)。作業中の Maya へは送らないでください。

## まだ無いもの

- 加算のポーズ、共有ライブラリのロック、Studio Library のファイルの読み込み。
- 項目のドラッグでのフォルダー間の移動(スクリプトでは `Library.move`)。

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 基本方針

- 2026-11-12のユーザー指定により、mlibは別リポジトリ(`Hsk0120/mlib`、版は0.0.1から始め直した)で管理し、`maya/inhouse/mlib` にsubmoduleとして置く。コード・テスト・使い方のSphinx文書・コードを書くときのルール(mlibの`.github/copilot-instructions.md`。ルールの正本)はmlibのリポジトリに置き、設計の検討・経緯・作業ログ(`docs/mlib-api-design.md`・`WORK_LOG.md`・`docs/research/`)はこのワークスペースに置いてmlibへ入れない。mlibのコード・docstring・文書にHTools・mlrig・このワークスペースの情報を書かない。ルールを変えたらmlibの指示ファイルと設計文書の両方を更新する。mlibの変更はmlibのリポジトリでコミット・pushしてから、このリポジトリでsubmoduleの参照を更新する。下記の12.4.0以前の版番号は分割前のもの。

- 2026-11-13のユーザー指定により、mlibでPyMELの名前を書くのは文書の紹介文(`_docs/source/whymlib.rst`)だけとする。mlibのコード・コメント・docstring・メッセージ・テスト・ほかの文書・ファイル名・コミットメッセージには書かない(mlibの `noMaya/test_mlib_wording.py` が検査する。mlibの履歴からも削除済み)。他のライブラリで使われる名前への案内は「maya.cmdsやほかのライブラリの名前」のように書く。mlibの指示ファイルではこの名前を書かず「紹介文で比較に挙げる他のライブラリの名前」と表す。このワークスペースの文書(設計文書・`maya/external/pymel` の説明等)は対象外。

- 2026-10-25のユーザー指定により、公開APIの入力検証はassertでなく型付きraiseを使う（テスト・内部整合性のassertは可）。単純な番号/要素の列挙はenumerate、ファイルパスはpathlib、テキストI/Oは明示encodingを基本とする。既存layoutのL040/L043で入力assert候補/文字コード未指定、L041/L042で列挙/pathlibの確認候補を表示する。assertの修正は`--fix-asserts TypeError/ValueError`と対象ファイル・`--line`を明示し、例外型や文字コードを自動推測しない。MayaのDAG名・添字更新・テスト/内部assertを一律変換しない。検出範囲と修正条件は`docs/mlib-api-design.md`の「入力検証・列挙・ファイル操作」を参照する。

- 2026-10-25のユーザー指定により、代入・複合代入・比較演算子の前後は空白1つ、同じ行で次の項目が続くカンマの後は空白1つ、括弧内側は不要な空白なしとする。型注釈なしの既定値・キーワード指定は`fast=False`、型注釈付きの既定値は`fast: bool = False`。行末コメントの前は空白2つ以上、`#`の後は空白1つ（Sphinxの`#:`記法は維持）。名前へ直接代入するlambdaは通常のdefにし、コールバック引数等のlambdaは許可する。2026-11-13のユーザー指定により、空白の項目は`ruff format`が自動で直し、名前付きlambdaは`ruff check`の`E731`が報告する(`ruff.toml`が正本)。詳細と対象外は`docs/mlib-api-design.md`を参照する。

- 2026-10-25のユーザー指定により、mlib・`mlib_*`のimportは原則モジュールdocstringの後、定数・関数・クラス定義の前にまとめる。`from __future__`は通常importより先。標準ライブラリ → Maya等の外部 → mlib内部（相対import・`mlib.*`、拡張では自パッケージも含む）の順に分類し、グループ間に空行1行を置く。関数内importは循環参照・任意依存・Maya非依存の維持など必要な理由がある場合だけ使い、直前に短い理由コメントを付ける（同じ理由の連続したimport群は1つでよい）。`import os, sys`は分離し、`from x import A, B`は許可、`from x import *`は禁止。分類と並び替えは`ruff check --fix`(I001)が行う(初期化順が仕様の`__init__.py`は対象外)。インデントはスペース4、末尾空白なし、長い式は原則括弧内で改行する。reload・型登録等の初期化順、`TYPE_CHECKING`、対応Python構文と文字列データは保持し、一律にimportを移動しない。詳細は`docs/mlib-api-design.md`の「ファイル・クラスのレイアウト規則」を正とする。

- 2026-11-13のユーザー指定により、mlibのコードの整形はruffで統一する(人による差を無くすため)。設定は`maya/inhouse/mlib/ruff.toml`(行幅160・`target-version = "py37"`・改行はnative・末尾カンマで改行を強制しない)が正本で、`ruff format`が空白・空行・改行位置・引用符を直し、`ruff check --fix`がimportの並び・未使用名・Mayaのimport形式・ファイルパスのpathlib・テキストI/Oの文字コードを直す。2026-11-14のユーザー指定により、選ぶルールはF・E4/E7/E9・W・I・B・ICN・ARG・PTH・C4・RET・UP・TC・G・INT・LOG・PIE・ERA・DTZ・PLE・PLW1514・RUF100(効いていないnoqa)・RUF022(`__all__`の並び)・RUF001〜003(全角と半角の統一)とし、`ruff.toml`に1行ずつ用途を書く。`required-version = "==0.17.5"`で別の版のruffは実行を拒否し(VS Code拡張が同梱する版で結果が変わるのを防ぐ)、`explicit-preview-rules = true`でpreviewのルールはコードを明示したものだけにする(ruffを上げたとき検査が黙って増えるのを防ぐ)。日本語の文中でも括弧は半角`()`で書く(`allowed-confusables`で「ノ」「×」「µ」「～」「１」を許し、全角括弧だけを報告する)。`PLE0605`はルートとcommonの`__all__`を実行時に組み立てる仕様のため除外し、テストは`C408`(`dict()`を`{}`へ)も除外する。D・DOC・ANN・N・EM・TRY・FBT・TID・SIM・S・PLC・PLR・COM・Qと`format.docstring-code-format`は入れない(理由は`docs/mlib-api-design.md`)。入口は`maya/inhouse/mlib/_tools/format_mlib.bat`(引数なしは整形して残りを表示、`--check`は変更せず検査、ターミナルからは`--no-pause`)。導入は`_tools/setup.bat`の1本だけで、`_tools/.venv`へruffとSphinxをまとめて入れる(2026-11-14のユーザー指定により`.venv`は1つに統合し、`_docs/setup.bat`は廃止した。PCの環境は変えない。Sphinx 8.2の都合でPython 3.11以上、Pythonが無ければMaya 2027〜2025のmayapyで`_tools/.mayapy-site`へ入れる)。ruffの版は`_tools/requirements-dev.txt`で固定し(`ruff==0.17.5`)、上げるときは全体を整形し直して一緒にコミットする。`.pyi`(生成物)・`_docs`・`*.md`は整形の対象外。初期化順が仕様の`__init__.py`はimportを並べ替えない(`I001`を除外)。E741(`l`等の短い名前)はMayaの短縮フラグに使うため除外する。フレームのファイル名を`os.path.normcase`で大小を無視して比べる`logger.py`・`decorator.py`は`PTH`の対象外、テストはパスをMayaのコマンドへ文字列で渡すため`PTH`の対象外、ループ内で作って同じ周回で呼び切る関数があるため`B023`も対象外とする(いずれも`ruff.toml`に理由を書く)。ruffに無い検査は`_tools/check_mlib_layout.py --check`が持ち、重複する検査は持たない(2026-11-14にruffと重なる検査を削除し、`--fix`はクラス内メンバーの順だけを直す)。2026-11-14のユーザー指定により、ルールに書いてあって誰も見ていなかった検査を同スクリプトへ追加した: 位置(L004〜L006の定数・`__all__`・`if TYPE_CHECKING:`)、クラス内メンバー順と対になる操作の隣接(L020〜L023)、内部名と function set・関数内importの理由コメント(L050〜L052)、例外の文言とUndoチャンク名・fastの受け取り(L060〜L064)、docstringの見出し・Raisesの並び・1行目の句点・fastの固定文・用語・公開定数の説明と、Args:の名前・位置引数の順・残ったTODO(L070〜L077。L076だけは内部のdef・__init__も見る。self・cls・*args・**kwargsは書いても省いてもよく、短縮名を元の名前の直後へ置くためキーワード専用引数の順は問わない。L077は情報表示)。docstringが無いdefには`--template-docstrings <ファイル>`が雛形を入れる(署名からArgs:の名前と並び、本文からReturns:/Yields:/Raises:を決め、fast・ws・値を返さないReturns:は固定文で完成させる。書けない説明のTODOは型として読まれない形にして、型スタブの生成とSphinxのビルドを止めない。既存のdocstringは書き換えない)、Python 3.7(Maya 2022)で動く書き方とpropertyのgetter(L080・L081)、入力assert(L040)と列挙(L041は確認候補)。新しい族は L05x=内部名と命名、L06x=例外とログ、L07x=docstring、L08x=Python版とpropertyで分ける。1クラス1ファイルと単数クラスの`__len__`/`__iter__`は、現状の違反がすべて意図的で許可表が要るため入れない。

- 2026-11-23のユーザー指定により、mlibの公開メソッドを、機能を減らさずに減らす(段ごとに実装中)。アトリビュート1つを読み書きするだけ・om2の値を1つ返すだけの専用メソッドは利用側で使うものだけを置き、それ以外は`node.getPlug("x").get()`/`set()`や`mfn()`で書く。似たメソッドは、違いをキーワード専用の引数で選ぶ1つにまとめる(例: `setPosition(axis=, relative=, each=)`・`getNames(full=, compact=)`・`Plug.getRange/setRange(soft=)`・`Plug.getConnections(input=True)`(以前の`getSource()`)・`Plug.setFlags`/`getFlags`・`setVisibility(state)`(`show`/`hide`は置かない)・`getShape(all=True)`・`getName(node=True)`)。種類を選ぶ引数で戻り値の型が変わってよく(型スタブはオーバーロードで書く)、更新する対象が違う操作も同じ種類の値ならまとめてよい(壊し方が違うものは別のメソッド)。数学型のmlib独自の名前はまとめず、独自の「…It」(自身を変える版)は置かない。計算ノード27型のクラスは専用メソッドを持たない。消した名前と代わりの書き方は`docs/mlib-api-design.md`の「メソッドの共通化(2026-11-23〜)」、検討の経緯と進み具合はローカルの`docs/research/mlib-method-consolidation/`。

- 2026-11-23のユーザー指定により、mlibのクラスの親は1つにする。ミックスイン・多重継承は使わず、責務は1本の継承の中に収める(例外クラスも同じ。`check_mlib_layout.py` の L056)。別の系統のクラスで同じ処理が要るときは、共通の親へ上げるか、モジュールの関数に置いて各クラスから呼ぶ。このため `MissingAttributeError` は `AttributeError` だけ、`DeletedAttributeError` は `ValueError` だけの派生で(`except RuntimeError` では捕まえられない)、`DagContainer` は `Transform` だけを親にして `Container` と同じ名前のメソッドを持つ。経緯は `docs/mlib-api-design.md` の「クラスの親は1つ」。

- 2026-11-26のユーザー指定により、mlibの引数の名前と働きを揃え、基底のメソッドの上書きで引数・意味を変えない。同じ名前の引数はどのメソッドでも同じ働き・型の種類・受け方(位置かキーワード専用か)・既定値とNoneの意味にし、同じ働きはmlibの中で1つの名前にする(Mayaのフラグをそのまま受ける入口(`cmds/`の作成関数・`addAttr`等)だけはMayaの名前)。`force`は「障害があっても実行」だけ(ロックを外すのは`unlock`、ウェイトを直すのは`repair`)、boolの引数に名詞を使わない(`getName(short=True)`・`getMatrix(exclusive=True)`・`getShader(asPlug=True)`・`Keyframe.getValue(input=True)`・`IkHandle.getJoints(tipOnly=True)`)、`remove`・`clear`はlistの意味だけ(自身を消すのは`delete`、名前空間の親の変更は`setParent`)、mlib独自のメソッドに短縮名を置かない。上書きは基底の引数をすべて同じ形で持ち、キーワード専用・既定値つきの引数を足すだけを許す(`Joint.delete`の引数は`Node.delete`へ上げ、`Joint.getSkinClusters`は`DagNode.getSkinClusters(influence=True)`へ、`AnimCurve`のキーの編集は`addKey`と`getKeyframes()`が返す`Keyframe(s)`へ寄せた)。意図して違うものは`_tools/check_mlib_layout.py`の許可表(`OVERRIDE_ALLOWED`・`SIBLING_ALLOWED`・`ARGUMENT_ALLOWED`)に理由を書く(L090・L094〜L096。mlib全体を見る`--check`だけで行い、`format_mlib.bat`の`[OK]`の条件になる。L095は情報)。互換の別名は残さない。古い呼び方から新しい呼び方への対応表はローカルの`docs/research/mlib-test-coverage/arg-study/renames/`、方針は`docs/mlib-api-design.md`の「引数の統一と上書きの整理(2026-11-26)」。

- 2026-11-27のユーザー指定により、mlibの引数の扱いを1つの表と検査・フォーマッターで揃える。2か所以上で使う引数名の決まり(働き・受け方・既定値・docstringの型・説明の決まり文句)は`maya/inhouse/mlib/_tools/check_mlib_arguments.py`の`ARGUMENTS`が正本で、`format_mlib.bat`の4番目の手順(5手順になった)が署名とdocstringを表と比べる(A001〜A015。キーワード専用の名前を既定値つきの位置引数で受けない、既定値は表と同じ、boolの位置引数は`worldSpace`・`state`だけ、表に無い名前を食い違う形で使わない、説明に既定値を書く、`fast`・`check`・`safe`・`skipExisting`・`skipConnected`・`ws`の説明は決まり文句、キーワード専用の引数は「その他→fast→check→safe→位置引数の短縮名」の順)。`--check`を付けない`format_mlib.bat`は、動きを変えずに直せるもの(型の`| None`・既定値の追記・決まり文句・並び)を書き込み、Sphinxの「引数の一覧」(`_docs/source/arguments.rst`。表から自動で作る)を作り直す。位置引数をキーワード専用へ変える・既定値を変える・名前を変えるのは自動では直さない。引数を足す前に`py -3 _tools/check_mlib_arguments.py --list <引数名>`で同じ名前の使われ方を確かめ、違うものは表の`kindAllowed`・`defaultAllowed`に理由を書く。同じ日に、boolと種類を選ぶ引数(約30メソッド。`matchTransform(target, *, position=…)`・`getShape(*, index=)`・`getType(*, inherited=)`・`rename(name, *, ignoreShape=)`・`addConstraint(target, *, type=)`など)をキーワード専用へ変えた(互換の別名なし)。既定値の食い違い16件も同じ日に決めた(Cameraの`worldSpace`と`setRotateOrder`の`preserve`は省けない引数、`Plug.connect`の`unlock`は既定Falseで`force`とは別、「指定なし」は`None`、`setDgTimer(state=True)`と`resetDgTimer()`に分けた。残り11件は表に理由を書いて今のまま)。引数の網羅テストには段4`test_<メソッド>_calling`(省略=既定値の明示、位置=キーワード、キーワード専用を位置で渡すとTypeError)を足した。変えた名前の一覧と経緯は`docs/mlib-api-design.md`の「引数の表・検査・フォーマッター(2026-11-27)」、既定値の案はローカルの`docs/research/mlib-test-coverage/arg-study/formatter/`。

- 2026-11-28のユーザー指定により、mlibの既定値つきの引数は、maya.cmdsのフラグと同じくキーワード専用にする。位置で渡せるのは、必須の引数・最初の引数(そのメソッドの主な値)・`worldSpace`・`state`だけ(`check_mlib_arguments.py`のA008。65個の署名を変えた。互換の別名なし。`createCurve(points, *, degree=)`・`Matrix.compose(translate, *, rotate=, scale=, shear=)`・`setTranslation(value, worldSpace, *, at=)`・`addAttr(longName, *, type=)`・BlendShapeの`base`など)。位置のまま残すものは`POSITIONAL_ALLOWED`に理由を書く(om2と同じ`isEquivalent(other, tolerance)`、listと同じ`Components.index`、主な値の組の`Plug.setRange(minimum, maximum)`・`SkinCluster.setWeights(joints, weights)`・`AnimCurve.addKey(input, value)`など)。同じ名前の引数の型は、中身が同じなら並びも揃える(A016)。公開の関数・メソッドはすべて、引数の網羅テストの表に行を持つ(`__tests__/noMaya/test_argumentSweep_coverage.py`が検査する。無いものは理由つきの除外表。新しい公開メソッドを足したら、`inMaya/unit/<パッケージ>/test_<ファイル名>_argumentSweep.py`に`Method("名前", …)`の行を足す。コンストラクターは`Method("__init__", …, function=クラス)`)。呼び方の段には`unknownKeyword`(知らないキーワードはTypeError)と`aliasConflict`(長い名前と短縮名の同時指定はTypeError)を足した。呼び出しを名前だけで機械的に書き換えると、OpenMayaの同じ名前のメソッド(`fn.addKey`・`modifier.createNode`など)まで書き換わるので、書き換えたあとは必ずMayaのテストで確かめる。経緯は`docs/mlib-api-design.md`の「引数の検査とテストの強化(2026-11-28)」。

- 2026-11-29のユーザー指定により、mlibの文章の書き方とモジュール直下の関数の並びも検査・自動修正する(`maya/inhouse/mlib/_tools/check_mlib_text.py`。`check_mlib_layout.py`が読み込み、L100〜L106として出す。`format_mlib.bat`の手順は5つのまま)。docstringとコメントでは、日本語と英数字の間・日本語と括弧の間に空白を入れない(例外の文言と同じ。` ``x`` `や`:meth:`の前後の空白はRSTに要るので入れる。`Examples:`より後は対象外。L101・L102)、docstringのコードは二重のバッククォート(L100)、日本語のコメントは句点で終える(L103。検査だけ)、`cmds`の呼び出しは長いフラグ名(L104。予約語と重なる`b`・`g`だけ短縮名)、クラスのあるファイルでは非公開の関数を最初のクラスの前に置き(L105)、関数だけのファイルでは公開の関数を先に置く(L106。読み込みのときに使われて動かせない関数と`__init__.py`は対象外)。`--check`を付けない`format_mlib.bat`がL100〜L102・L104〜L106を直す(`check_mlib_layout.py --format`)。テストのメソッドを持つクラスの名前は`…Test`(`noMaya/test_runAll.py`が検査)。見送ったもの: ruffの`TRY004`・`A001`(該当はすべて意図した例外の型とMayaのフラグ名)、例外の文言の`!r`の統一、`+`での文字列の連結、テストのメソッド名(APIの名前を含むため)。経緯と件数は`docs/mlib-api-design.md`の「文章の書き方と関数の並びの検査(2026-11-29)」。

- 2026-11-30のユーザー指定により、2026-11-29に見送った書き方の統一の残り4件を、質問の形で1つずつ決めて入れた(`check_mlib_text.py`のL107〜L110。`--check`を付けない`format_mlib.bat`が直す)。例外の文言の最後の値には`!r`を付けない(`f"アトリビュートが見つかりません: {name}"`。L107。文の途中の`ターゲット{name!r}の項目`は対象外)。boolの値の説明は「Trueなら」「Falseなら」で書く(L108。「Trueは」「Trueのとき」「Trueの場合」「Trueにすると」と文の始めの「Trueで」を直す。`fast=Trueで`のような`名前=値`の形、「Trueでも」「Trueのときだけ」は対象外)。既定値は「既定は」で書く(L109。「既定False」は自動で直し、「省略時」「省略すると」「デフォルト」「既定で」は検査だけ。引数の説明は`既定はNoneで、新しく作る。`、Mayaに任せるフラグは`既定はMayaに任せる。`、文章は「既定では…」「省略したときは…」「省略した側は…」)。文字列リテラルと式は`+`でつながず、f-stringで書く(L110。リテラルどうしの連結と、raw文字列を含む正規表現の組み立ては対象外。Python 3.7ではf-stringの式にバックスラッシュと外側と同じ引用符を書けないので、そういう式は先に変数へ入れる)。引数の表の決まり文句も変えた(`fast (bool): TrueならUndoなしのOpenMaya更新。既定はFalse。`・`worldSpace (bool): Trueならワールド空間、Falseならローカル(オブジェクト)空間。`)。経緯と件数は`docs/mlib-api-design.md`の「言い方と式の形の検査(2026-11-30)」。

- 2026-12-02のユーザー指定により、mlibのdocstringとコードの書き方の検査・自動修正を厚くした(`_tools/check_mlib_docstrings.py`・`_tools/check_mlib_code.py`。`check_mlib_layout.py`が読み込む。決まりは質問の形で1つずつ決めた)。公開のdefは、足りない`Args:`の行を引数の表の決まり文句→上書き元の同じ引数の行→`TODO`の順で補い(引数があるのに`Args:`が無いものも報告)、docstringが無ければ上書き元を写すか雛形を入れ、`Returns:`・`Yields:`・`Raises:`を本文に合わせ、1行目は1文、propertyは「型: 説明。」にする。`TODO`が残ると`[NG]`(L077)。検査だけ: `Raises:`は条件で書く・`TypeError`の文言と型・Examplesの呼び出し・参照先・Noneを返す道・選べる値は`Literal`・本体の選択肢との食い違い・公開クラスの使用例(L112〜L119)。選べる値が決まった`str`の引数は、実行で受ける別名・大文字も並べた`Literal[...]`で書く(`unit`・`timeUnit`は引数の表が決める)。コードは`__repr__`の`type(self).__name__`・True/Falseを位置で渡さない・キーワード引数を署名の順に・`isinstance`の並びを自動で直し、数値・boolの入力の検査は`util._require_number`・`util._finite`・`decorator._require_bool`で書く(L120〜L126)。署名への型注釈は入れない(型はdocstringが正本で、スタブが補完を担う)。経緯は`docs/mlib-api-design.md`の「docstring の検査・自動修正と Literal・コードの書き方(2026-12-02)」。

- 2026-11-22のユーザー指定により、mlibの書式の検査を強めた(mlibの実際のコードを例に1項目ずつ決めた。経緯と件数は`docs/mlib-api-design.md`の「2026-11-22の追加」)。**コミットの前に、必ずmlibのフォルダーで`_tools\format_mlib.bat --check --no-pause`を実行し、最後の行が`[OK]`であることを確かめる**(コミット前のフックは置かない。エージェントも人も毎回自分で確かめ、`[NG]`ならコミットしない)。ruffには族ごとでなくコードを1つずつ足した: Mayaのimportの別名の固定(`cmds`・`mel`・`maya_utils`・`om2`・`oma2`・`om1`・`oma1`・`omui`)、本体の`print`禁止(`T20`)、本体の`except Exception`(`BLE001`。後始末だけ`# noqa: BLE001 <理由>`で残す)、バグになりやすい書き方(`RUF012`・`RUF017`・`RUF034`・`PLW0642`・`PLW1641`・`PLR0124`・`PLC0206`)、条件式・式・ループ・docstringの形の統一(`SIM101/102/103/105/108/114/300`・`PLR1714`・`PLR5501`・`FURB167/171`・`RUF005/015/021/046/059`・`PERF401/402`・`RSE102`・`D202/205/209/301`)、本体のループ変数の上書き禁止(`PLW2901`)。`E501`(160桁超え)は入れない。`check_mlib_layout.py`には、関数・メソッド・クラスの名前の形(L053)、モジュール直下の名前の形(L054。大文字は変わらない値でlist・setにしない、関数の中で書き換える名前は小文字)、mlibの中のimportの別名の禁止(L055。先頭に`_`を付けて隠すだけは可)を足した。

- 2026-11-14のユーザー指定により、mlibではMayaのコマンドを1回だけ呼ぶ操作でUndoチャンクを開かない(`_edit_context(..., single=True)`。複数のコマンドになる場所だけ`undoChunk`でまとめる)。Undoの表示名を呼び出したメソッドと対象から作る処理は置かない。接続前の値の記録はマルチアトリビュートの要素への接続だけで行う。fastのスキンウェイト設定は`MFnSkinCluster.setWeights`の1回で書く。`Transform.setParent`のfastは、ピボットがすべて0のとき新しいローカルのマトリクスをそのまま分解して書く(2026-11-15のユーザー指定。通常より速いが、rotate・scaleの値が通常と違うことがある)。ピボットがあるときは通常より遅い。利用側(mlrig)がUndoに残さない親の変更として使う。経緯と対象は`docs/mlib-api-design.md`の「2026-11-14〜15の速度の見直し」を参照する。

- 2026-11-15のユーザー指定により、mlibの書き込みは、書き込む前の検査(値が有限か・書き込めるか)を既定では行わず、公開メソッドの `check=True` を渡したときだけ行う(cmdsをそのまま呼ぶ薄いラッパーと同じ軽さにするため。`safe` は「失敗を例外にせず数える」ままで、検査は足さない)。fastでも既定では確かめない。fastの範囲の検査(min/max・enum)、複数のコマンドで補償値まで書き換える通常の経路、構造を変える処理、リファレンスやノードのロックの確認は `check` に関係なく行う。あとでfastをUndoに載せる拡張(プラグインのコマンドに実行と取り消しの関数を渡す方式)を検討できるように、fastの書き込みは `core/fastWrite.py` と各クラスの `_<method>_fast` に集める(プラグインは今は実装しない)。対象と既定での動きは `docs/mlib-api-design.md` の「速度の見直し」を参照する。

- 2026-11-15のユーザー指定により、mlibの公開メソッドの戻り値と引数をメソッドごとに変えない。既にあるものを書き換えるメソッド(`set*`・`rename`・`setParent`・`setVisibility` など)は値を返さず(PyMEL・cymelと同じ。自身を返さないので、つなげて書かない)、一覧はlistでなく複数形のクラス(`Nodes`・`Joints`・`SkinClusters`・`Plugs`・`Vertices` など)で返し、名前(str)でなくmlibのオブジェクトを返す(名前・列挙の値・パス・もう存在しないものの名前を除く)。複数形はPythonのlistと同じ `append`・`extend`・`insert`・`remove`・`pop`・`index`・`count`・`clear`・`reverse` を持つ(このため単数のクラスには同じ名前の公開メソッドを置かない。`ObjectSet.removeMembers(all=True)`・`NurbsCurve.reverseDirection`)。取得系と `mlib.ls` は要素がすべてジョイントなら `Joints`(skinClusterなら `SkinClusters`)で返し、自動で決まった型は合わない要素を足すと `Nodes` へ戻る。`Plugs` も `Nodes` と同じく各要素のメソッドへ転送する。角度の3成分のgetは `getRotate` と同じ `EulerRotate`(rad。`unit` 引数なし)、`get=True` の戻り値は数学型。`fast`・`check`・`safe`・`get`・`force`・`type`・`index` などの指定はキーワード専用、オン・オフの引数名は `state`(既定True)、`fast` を持つ値の書き込みは `check` も持つ。2026-11-16のユーザー指定により、`safe` は「失敗しても例外にしない」(`Plug.set`・Transformのset系)だけに使い、「すでに目的の状態なら何もしない」(`addAttr`・`connect`・`connectTo`・`setAlias`)は `skipExisting`、「接続があるノードは消さない」(`Node.delete`・`Joint.delete`)は `skipConnected` と書く。`mlib.delete` の削除前の確認(ロック・リファレンス・既定のノード)は、Mayaが例外にせず黙って残すため `check` に関係なく行う。正本はmlibの指示ファイルの「メソッドとプロパティ」「引数の規則」「複数形」、経緯は `docs/mlib-api-design.md` の「2026-11-15の戻り値・引数の統一」。

- 2026-11-13のユーザー指定により、互換のために残す引数は置かない(使わなくなった引数は削除し、呼出し側・docstring・型スタブも直す)。`ruff check`の`ARG`で未使用引数を検出し、基底クラスの契約・Mayaのコールバック・差し替える関数のように「呼ぶ側が決めた引数」で必要なものだけ`# noqa: ARG00x`と理由を書いて残す(`*args`・`**kwargs`は`ignore-variadic-names`で対象外。テストは`__tests__/**`で除外)。それ以外で使わない引数は、先頭に`_`を付けるのではなく削除する。公開APIの引数を削除するときは、Maya 2027のテスト一式と利用側(`tools/run_rig_packages.py --suite all`)を通してから行う。

- 2026-11-29のユーザー指定により、mlibはノード・Plug・コンポーネントなどMayaのオブジェクトの便利なメソッド集とし、Mayaのオブジェクトから離れすぎる実装は入れない。この指定で、複数ノードのデータを保存・復元する `Snapshot` 系(基底と `PoseSnapshot`・`AnimationSnapshot`・`AttributesSnapshot`・`DrivenKeysSnapshot`・`SelectionSnapshot`)をmlibから取り出した。`mlib.json` に残すのは、ノードのメソッド(`SkinCluster.exportWeights` 等)が使う部品だけ(`codec`・`file`・`NodeRef`・`PlugRef`・`NameMapping`・`ValidationReport`)。ポーズとアニメーションの保存はAnimBarが自分で持つ(`animBar/core/snapshot/`。ファイルの形式名 `mlib.pose`・`mlib.animation` は以前のファイルを読めるように保つ)。インハウスのツール(AnimBar・AnimStash・SkinWeightKit等)は互いに依存させず、mlibにだけ依存する(同じ処理が要るときは各ツールが持つ。別のツールを開くボタンも置かない)。経緯は `docs/mlib-api-design.md` の「Snapshotをmlibから取り出す(2026-11-29)」。

- mlibの公開関数・メソッド・プロパティはlowerCamelCase、クラスはPascalCase。例外・引数・保存形式の扱いは `docs/mlib-api-design.md` の「確定したコーディングルール」を正とする。

- mlibの実行フォルダは `cmds`・`nodes`・`plugs`・`components`・`maths`・`common`・`core`・`json` とする。選択・名前空間・参照関係、単位、プラグイン導入状態、イベント・遅延実行と既存の汎用計算の型は `common` 直下へ置き、領域別のサブフォルダは増やさない。汎用UI・設定ストアは本体へ追加しない。2026-11-11のユーザー指定により、シーンのデータのJSON保存・復元の部品は `json`(数学型の変換・ヘッダー付きファイル・ノード/Plug/コンポーネントの参照と名前の対応付け・`ValidationReport`)に置き、1つのノードが持つデータ(スキンウェイト・カーブ形状・BlendShape)はそのノードクラスのメソッドに直接書く。2026-11-29のユーザー指定により、複数ノードのデータ(ポーズ・アニメーション・アトリビュート・ドリブンキー・選択)を保存・復元する `Snapshot` 系のクラスはmlibから取り出した(mlibに置かない。使う側のツールが持つ。設計の経緯は`docs/mlib-json-design.md`)。横断的に使う通知は直下の `logger.py`、デコレーター・コンテキストマネージャーとfast/safe・フラグ正規化の内部補助は直下の `decorator.py`、クラスに属さない小さな汎用関数と中立な値処理の補助は直下の `util.py`、共通基底・型判定/登録・編集基盤は `core`、文書は `_docs` に置く。`util.__all__`は`legalizeName`・`measure`・`mirrorArguments`の3件。`mlib_*` もこの責務の分類に合わせる。

- 2026-10-23のユーザー指示により、`_core`は`core`へ改名し、実行フォルダ名で公開/非公開を区分しない。正式なAPIは通常の明示import・`__all__`・文書で示し、集約した内部補助は先頭`_`で示し、既存の内部連携・登録プロトコル名は維持する。`core`内の全関数を正式APIへ拡大せず、既存の`NodeRegistry`・`reload_package`と登録用プロトコルの名前・意味を維持する。旧`mlib._core`や移動前のcommon小モジュールの互換ファイル・別名は残さない。`_docs`・`__tests__`は実行APIと別の文書・検証素材なので配置名を維持する。

- `Object` (`core/object.py`) は単数の `Node`・`Plug`・`Component` の共通基底と種類判別の入口。取得は `from mlib.core.object import Object` とし、ルートへの再公開は行わない。各型の入力解決は各基底クラス、複数入力の検証は `Nodes` に集約する。数学値・コレクション・UI・保存データを無理に継承させない。旧 `general`・`_core/coerce.py` の互換入口は置かない。拡張管理の正式入口は `from mlib.core import extensions` とし、ルート属性や旧モジュールパスは残さない。

- mlibではQt関連ライブラリ（PySide/PyQt/shiboken/qtpy等）をimportしない。Maya標準UIはcmds/melとMayaの通知APIで扱い、Qtウィジェット取得・変換は利用側のUIパッケージに置く。

- HToolsの画面に出る文字(窓の題名・ボタン・ラベル・ダイアログ)と、warning・print・error・ログ・例外のメッセージは英語で書く(Mayaを英語で使うため。2026-10-05 ユーザー指示)。コメント・docstringは日本語のままとし、mlib・mlrigのメッセージは対象外。

- 2026-11-14のユーザー指定により、mlibの例外メッセージ・ログ・ツールの表示は日本語で書く(docstring・文書と同じ言葉に統一するため。2026-10-27の「英語に統一」を改めた)。引数名・型名・メソッド名・ノード型名などの識別子は英字のまま書き、日本語との間に空白を入れない(例: `fastはboolで指定してください`、`無効なJointのため、名前の変更はできません`、`アトリビュートが見つかりません: <名前>`)。`_tools/check_mlib_layout.py` のL060が、日本語を含まない英語の文を報告する。形式は `docs/mlib-api-design.md` の「例外の4分類と文言形式」を正とする。snapshotの報告の理由 `"locked"`・`"connected"`・`"not settable"` と、Undoチャンク名は値として決めたものなので英字のまま。Maya自身のエラーは英語のまま出る。HToolsの画面とメッセージを英語で書く指定(下記以外の項目)は変えていない。
- mlibの日本語表記では、Mayaのattributeを「アトリビュート」と呼ぶ。説明・docstring・コメント・メッセージで統一し、API識別子は変更しない。
- 2026-10-25のユーザー指定により、mlibの説明はCGWORLDのMaya記事の用語を参考にし、行列/変換行列は「マトリクス」、constraintは「コンストレイント」、四元数は「クォータニオン」とする。逆/回転/ワールド等の意味は保持し、行列式はdeterminantを指す専門語として区別する。入門の対象検索は`mlib.ls`を中心に説明し、Objectの直接呼出しを推奨例にしない。OpenMayaへの文書リンクはMaya 2027公式リファレンスを使う。API識別子・実行時の文字列・公開契約はこの文言整理で変更しない。

- mlibのクラス実装は原則1クラス1ファイルとする。ただし単数クラスと対応する複数クラスは、単数形の同じファイルにまとめる（例: joint.pyのJoint/Joints、vertex.pyのVertex/Vertices）。既存の分離済みクラスをこの規則だけで移動する必要はない。

- Aiderへの実装委譲は行わない。2026-10-06のユーザー許可により、トークン消費を削減できる翻訳・要約などの補助作業にはローカルOllamaを使用してよい。必要に応じた起動・既存モデルのロードも許可する。MayaとのGPU・メモリ競合を確認し、競合する場合は使用を控える。不要な再翻訳やモデルロードは行わず、作業のためにロードしたモデルは終了後に解放する。生成結果の採否・実装・レビュー・検証は担当エージェントが直接行う。

- C++の内製コードは日本語のDoxygen形式（`@brief`・`@param`・`@return`、必要時`@note`）でファイル・クラス・全ての名前付き関数を説明する。初心者が追えるよう、所有権・Qtシグナル/スロット・非同期処理・Maya呼出の理由もコメントする。引数や戻り値がないタグは省略し、自明な各行の逐語説明は避ける。PythonはGoogle形式docstringを使用する。詳細は `docs/cpp-documentation.md` を参照する。外部submoduleへ一括適用しない。

- mlibのAPIは「Mayaへ問い合わせる操作はメソッド」「保持する値はプロパティ」を基本とする。シーン更新は明示的なメソッドで行う。具体例と判断基準は `docs/mlib-api-design.md` を参照する。

- 外部ツールの調査メモ・比較表・候補一覧・調査インベントリは `docs/research/` にローカル保存し、Gitへ登録・プッシュしたりSphinxへ掲載したりしない。公開ドキュメントには実装済み機能の仕様・使い方を記載する。
- 動画・音声を処理するツール(`tools/video_summary.py` 等)について、Gitへ登録するもの(コード・docstring・コメント・ドキュメント・コミットメッセージ・PR・`WORK_LOG.md`)には、処理した動画の題名・イベントやカンファレンスの名前・講演者名・社名・内容を書かない。「参考事例」「試験に使った動画」「〇〇の講演で確認」のように、どの動画かを間接的に示す書き方も禁止する。使用例のファイル名は `movie.mp4` のような汎用の名前にし、動作確認は「手元の動画で確認」程度に留める。処理結果(`.maya-output/video-summary/`)はGitへ登録しない(2026-10-20 ユーザー指示)。

- このリポジトリでの説明・作業報告は日本語で行う。途中経過の報告・質問・確認・最終報告を含め、ユーザーへの返答はすべて日本語にする。英語の資料やツール出力を読んだ後、長い作業の途中、文脈が要約された後でも英語に切り替えない。コード・コマンド・識別子・ログの引用はそのままでよい。
- Claude Code / Codex / GitHub Copilot を並行運用する前提のリポジトリ。作業開始前に
  `WORK_LOG.md` を確認し、他ツールが進行中の範囲と重ならないか確認する。作業開始時に
  「進行中」へ自分の行を追加し、完了時に「完了履歴」へ移す(運用ルールは同ファイル参照)。

## プロジェクト概要

Maya用のカスタム作業環境リポジトリ。バッチファイル経由でMayaを起動し、内製ツール(HTools/mlib)と外部ツール(mGear, cymel等、Git submodule)を標準環境に影響を与えずロードする。ビルドやパッケージングの工程は無く、`PYTHONPATH` / `MAYA_MODULE_PATH` を介してMaya起動時にそのままロードされるPythonコード群である。

## 起動・実行コマンド

### Mayaの起動

`maya/` ディレクトリから対応バッチを実行する(2022/2023/2024/2025/2026/2027用バッチが用意されている。README記載の代表例):

```bat
cd maya
maya_2026_en.bat
```

各バッチは共通処理 `maya_core.bat` を呼び、`PYTHONPATH`(`inhouse`, `inhouse/HTools`)、`MAYA_SCRIPT_PATH`、`MAYA_PLUG_IN_PATH`、`MAYA_MODULE_PATH`(`modules/`)を設定してからMayaを起動する。`%USERPROFILE%\Documents\maya\<version>\Maya.env` が存在すればあわせて読み込まれる。

### pipのパッケージ

外部ツールはGit submoduleが基本で、submoduleにしていないPyPIパッケージだけを `maya/requirements/<名前>.txt`(1ファイル=1グループ)に書く。`maya/install_packages.bat [年...] [グループ...]`(macOSは `.command`)が各バージョンの `mayapy` で `tools/install_maya_packages.py` を実行し、`maya/site-packages/<年>/<名前>`(Git対象外。取得物はライセンスの都合でコミットしない)へ `pip install --target` する。グループは依存も含めて自己完結し、同じバージョン内の同一ファイルは取得後にハードリンクでまとめる。`PYTHONPATH` へ通すのは `pip_<名前>.mod` だけで、submoduleと同じく `maya/modules/` に置いたものが有効、`maya/modules_disabled/` は無効(初期の有効は `slack_sdk` のみ)。`.mod` が無いグループには取得時に無効の `.mod` を作る。Maya本体・ユーザー領域には書き込まず、`PYTHONNOUSERSITE` も設定しない(ユーザー領域と共存)。Maya同梱パッケージは `pip list --path` で調べた版に固定して解決し、取得後に取得先から外す。新しいフォルダーへ取得してから入れ替えるので、起動中のMayaが使うファイルがあると失敗する。起動バッチは有効な `pip_*.mod` のグループについて、`.txt` と取得時の写し(`<名前>/.installed-requirements.txt`)が違えば自動取得してからMayaを起動する。取得に失敗したグループは `<名前>.failed` に写しを残し、同じ内容では起動のたびに再試行せず `[WARN]` だけ出す。

### VS CodeからMayaへコードを送信・実行する

1. リポジトリ直下の `MayaHToolsWorkspace.code-workspace` をVS Codeで開く(フォルダ単体で開くとタスク定義が読み込まれないので不可)。
2. 上記バッチでMayaを起動しておく(GUI必須。commandPortが `:7002` に開くのはGUI起動時のみ)。
3. 実行したい `.py` ファイルを開き、**Ctrl+S → Ctrl+Shift+B** で送信する(保存は自動設定済み)。
4. 標準出力・例外はVS Codeターミナルと実行元のMaya双方に表示される。正常終了は `[Maya] Completed`、未処理例外は `[Maya] FAILED`。終了コードは 成功=0 / スクリプト内例外=1 / 接続やファイル不備=2。

実体は `tools/send_to_maya.py`(mayapy経由でタスク実行)が `localhost:7002` へ実行コマンドを送り、対象ツール自体は**起動中のMaya GUIプロセス内**で実行される仕組み(`MayaCommandPorts` が開くPythonポートを利用)。対象は保存済みファイル全体(`__name__ == "__main__"`)で、選択範囲送信・ブレークポイントは非対応。import済み依存モジュールは自動リロードされない。結果受け渡しは `.maya-output/` 配下の実行ごとのJSONファイル(取得後は削除、gitignore対象)。別バージョン/インストール先を使う場合は `MayaHToolsWorkspace.code-workspace` の `maya.pythonExecutable` と `python.defaultInterpreterPath` を対象の `mayapy.exe` に変更する。

### 静的解析(Pylance/pyright)

`py -3 tools/setup_maya_typings.py` で型スタブ(`types-maya`)を `typings/maya/` へ配置する(Git対象外)。設定はリポジトリ直下の `pyrightconfig.json`(解析対象・`extraPaths`・重大度)。スタブの不完全さに起因する指摘は警告にしてあり、エラーは実際の誤りだけ。コマンドラインでは `pyright --pythonpath "C:/Program Files/Autodesk/Maya2027/bin/mayapy.exe"`。mlibの型はdocstringにしか無いため、mlibの`_tools/generate_mlib_stubs.py`(`.bat`。`maya/inhouse/mlib/_tools/`。`py`の3.14〜3.9、無ければmayapyで動く)がdocstringの型から型スタブを各`.py`の隣(`maya/inhouse/mlib/**/*.pyi`)へ作り、Gitで管理する(Pylanceは設定なしで隣の`.pyi`を読む。実行時は使われない)。**mlibのdocstringの型・引数・公開名を変えたらスタブを作り直して一緒にコミットする**(2026-11-14のユーザー指定により、スタブとSphinxの自動検査は静的解析・テストから外した。古いかは`--check`、注釈にできなかった型は`--report`で確かめる)。`.pyi`は手で編集しない。`ls`・`createNode`・`getConnections` 等の引数で戻り値が変わるAPIのオーバーロードは同スクリプトに書く。詳細は `docs/vscode.md`。

### テストの実行

pytestやCIランナーは無く、Maya(mayapy)経由での手動実行が前提。mlibのテストは `maya/inhouse/mlib/__tests__/`(`noMaya/`・`inMaya/unit/`・`inMaya/integration/`・`support/`)にあり、実行手順・結果の見方・追加方法と名前の規則は同フォルダの `README.md`、書いた後に流す順番は mlibの `CONTRIBUTING.md` を正とする。要点だけを挙げる。

- **実行順(2026-11-14のユーザー指定)**: バッチは2本。コードは `_tools/format_mlib.bat`(`ruff format` → `ruff check --fix` → `check_mlib_layout.py --check` → `check_mlib_exports.py`。`--check` は書き換えず検査だけ)、テストは `_tools/test_mlib.bat`(`noMaya/` → mayapyで `inMaya/`。`--no-maya` で前半だけ、`--versions`・`--suite`・`--tests` は `runMaya.py` へ渡る)。一括入口の `verify.bat` は役割が重なるため置かない。入口のバッチはすべて `_tools/` に置き(`setup.bat`・`format_mlib.bat`・`test_mlib.bat`・`generate_mlib_stubs.bat`・`build_mlib_docs.bat`・`build_mlib_markdown.bat` の6本。名前は「動詞_mlib[_対象]」。`build_mlib_markdown.bat` は2026-11-18に足した、Wikiへ貼るページ別のMarkdownを `_docs/_build/markdown/` へ作る任意の工程で、出力は `_docs/_build/` の中なのでGitに入れない)、`__tests__/`・`_docs/` には中身だけを置く(旧 `__tests__/run.bat`・`_docs/rebuild.bat` は移して改名し、`_tools/check_mlib_layout.bat` は削除した)。型スタブ(`_tools/generate_mlib_stubs.bat`)とSphinx(`_tools/build_mlib_docs.bat`)はその後の任意の工程で、2本はどちらも検査しない(スタブの鮮度・Sphinx拡張を見ていたテストは削除した)。スタブが古いかは `generate_mlib_stubs.bat --check`、注釈にできなかった型は `--report`、Sphinxの参照切れは `build_mlib_docs.bat` の `-n -W` で確かめる。手順の正本はmlibの `CONTRIBUTING.md`。
- **置き場所と名前(2026-11-13のユーザー指定。2026-11-14にMaya有無の軸へ再編成)**: フォルダーはMayaが要るかどうか、ファイル名は確かめる対象で決める。`noMaya/` はMaya不要、`inMaya/unit/<パッケージ>/` は1つのモジュール(パッケージはソースと同じ `cmds`・`nodes`・`plugs`・`components`・`maths`・`common`・`core`・`json`、mlib直下のモジュールは `root`)、`inMaya/integration/` は複数のパッケージにまたがる確認(フォルダーを作らない)。名前は `test_<対象>[_<話題>].py` で、`_` は区切りだけ、各部分は lowerCamelCase、対象はソースのファイル名のまま(`__init__.py` は `init`、先頭の `_` は付けない、スネークケースのツールは lowerCamelCase に直す)。`inMaya/integration/` の対象は観点(`naming`・`units`・`fast`・`parity`・`undo`・`errors`・`interop`・`performance`・`workflow`・`reload`・`compat`)。GUIが要るものは話題を `gui` にする。`spec`・`refactoring`・`consolidated`・`changes`・`additions`・`backlog`・`misc`・`api`・`contracts`や番号は名前に使わない。`noMaya/test_runAll.py` が検査する。2026-11-14のユーザー指定により、利用側も同じ軸へ揃えた: mlrig(`mlrig/__tests__/inMaya/{unit/{setups,root,examples},integration}/`)・mlib_bifrost(`__tests__/inMaya/unit/{nodes,plugs}/`)・`tests/mlib_integration/inMaya/`(旧 `cases/`。GUI確認は `inMaya/gui/`)・`tools/tests/{noMaya,inMaya}/`(Maya不要6件とMayaが要る19件)。mlrig・mlib_bifrost・`tests/mlib_integration` は全体がMaya前提なので `noMaya/` を作らない(Maya不要のものを足すときに作る)。ファイル名の規則は全部同じにする。調査用の使い捨てスクリプトはリポジトリに入れない(`manual/` は作らない)。
- **Maya不要の検査**: `__tests__` フォルダで `py -3 runNoMaya.py`(`noMaya/test_*.py` だけを実行する。`noMaya/test_mlib_version.py` は版番号が `_version.py` だけにあることを検査)。リントの `_tools/check_mlib_exports.py`(公開名と明示宣言の一致)・`_tools/check_mlib_layout.py --check`(定数・`__all__`・`TYPE_CHECKING`の位置、クラス内メンバー順、入力assert等)は `_tools/format_mlib.bat` が実行する(同じ検査を2経路で持たないため、`runNoMaya.py` からは外した)。公開名の追加・削除後は `format_mlib.bat` を必ず通す。整形と書式の検査だけを見るときも同じ `_tools/format_mlib.bat`(`ruff format` → `ruff check --fix` → `check_mlib_layout.py --check` の順に実行する。`--check` は変更せず検査するので、コミット前とworkflowで使う)で行う。ruffが扱わない検査だけを見るときは `py -3 _tools/check_mlib_layout.py --check`(`--fix`・`--fix-asserts`・`--outline` も同じ入口。専用のバッチは置かない)。`format_mlib.bat` はターミナルからは `--no-pause` を付ける。
- **Mayaでの実行**: mlibのフォルダーで `_tools\test_mlib.bat --no-pause --versions 2027 --suite all`(`noMaya/` を先に実行する。`inMaya/` だけなら `py -3 __tests__\runMaya.py ...`。`--versions` を省くとMaya 2025の1版だけが対象(`runMaya.py` の `DEFAULT_VERSIONS`。1回のテストが重くなりすぎないようにする。入っていない版は失敗扱い)。対応する2022〜2027すべてを確かめるときは年を並べて指定する。2026-11-14のユーザー指定により、入口のバッチは6本とも最後に結果を日本語で表示して(最後の行が `[OK]` か `[NG]`。`format_mlib.bat`・`test_mlib.bat` は手順ごとの `[OK]`・`[NG]`・`[--]` も並べる)キー入力を待つので、ターミナルからは `--no-pause` を付ける。バッチはShift-JIS(CP932)・CRLFで保存してコメントを日本語で書く(mlibの `.gitattributes` の `working-tree-encoding=CP932` でリポジトリの中はUTF-8。UTF-8のまま保存するとcmdが読み誤るので、編集ツールがUTF-8で書き出したらCP932へ変換し直す)。バッチに書く日本語はコメントだけにし、表示する文は `_tools/messages.txt`(UTF-8)へ置いて `_tools/_message.bat` で表示する。`noMaya/test_mlib_batchFiles.py` が検査する)。`--suite unit|integration|all` と `--tests test_joint.py ...`(同名が別フォルダーにあるときは `json/test_file.py` のようにフォルダー付き)で対象を絞り、`--versions 2022 2027` で複数版を同じテストで回す。ランナーが各版の mayapy を隔離した設定で起動して `runAll.py` に同一セッションで連続実行させ、結果は `_output/maya/<日時>/summary.txt`・`result.json`、詳細ログは `_output/logs/<日時>.log`(いずれもGit対象外)。GUI限定の確認(イベント・表示)は `py -3 runGui.py --versions 2027 --suite unit|integration|visual` が使い捨ての専用Maya GUIを起動する。
- **テストが通っていない行の測定(2026-11-24)**: mlibのフォルダーで `py -3 _tools\measure_mlib_coverage.py --versions 2022 2027`(`--tests`・`--only <相対パスの先頭>` で絞れる)。標準ライブラリの `sys.settrace` だけで、Mayaのテストをトレース付きで実行し、`__tests__/_output/coverage/<日時>/` に版ごと・合わせた割合(`summary.txt`)と実行されなかった行(`gaps/<パッケージ>.md`)を書く。2026-11-24の時点で全体の約99%。テストを足すときの漏れ探しに使い、6本の入口のバッチには入れない。
- `runAll.py` は `inMaya/unit/`・`inMaya/integration/` の `test_*.py`(サブフォルダーを含む)を探索し、各ファイルの `if __name__ == "__main__":` を `runpy` で実行して成功/失敗をファイル単位(結果の名前は `unit/nodes/test_joint.py` のようなフォルダー付き)で集計し、1件でも失敗すれば `AssertionError` を送出する。`run_all(notify=...)` は集計後のサマリ文字列を受け取るコールバックを渡せる(`mlib/common/progress.py` の `notify` と同じ設計で、将来 Slack 通知等を差し込む接続点)。テストにはシーンを初期化するものがあるため、**作業中の Maya GUI へ一式を Ctrl+Shift+B で送信しない**。個別ファイルを送る場合も、そのファイルがシーンを初期化しないことを確認する。
- 各テストは専用の一時名前空間やユニーク名でノードを作成し、tearDown で削除する(共通基底は `support/namespaceCase.py`)。変えたAPIごとにフラグ行列・cmds/om2 突き合わせ・Undo 1回/fast=Undoなし・不正入力の例外型・一括(Nodes等)を `subTest` で確かめる。Python 3.7(Maya 2022)で動く書き方にする。
- **cmds突き合わせ(回帰防止の体系的な仕組み)**: `__tests__/inMaya/integration/test_parity_cmds.py` は、`docs/mlib-api-design.md` のMayaコマンドとOpenMayaの使い分けの方針でcmds→om2に置き換えた読み取り専用メソッドについて、mlib側の戻り値とcmds側の生の値を**同一テスト内で突き合わせる**専任ファイル。他のtest_*.pyにある「固定の期待値になるか」だけのテストと異なり、Mayaバージョン変更やAPIの挙動変化・リファクタによる回帰を継続的に検知する目的を持つ。新しくcmds→om2の置き換えを行った場合はこのファイルに対応する突き合わせを追加するのが規約(既存の突き合わせ一覧はファイル冒頭のdocstringを参照)。一致しないものはcmdsに戻す。
- **利用側の回帰**: mlrig・mlib_bifrost・標準プラグイン連携は、ワークスペースのルートで `"C:\Program Files\Autodesk\Maya2027\bin\mayapy.exe" tools\run_rig_packages.py --suite all` を実行する(2027)。`--suite setups` 等の個別指定もあるが、mlibの変更後の回帰確認は `all` を使う(`setups` だけでは `standard`・`native`・`bifrost`・`mlib` が走らない)。`setups` は `mlrig/__tests__/inMaya/unit/setups/`・`inMaya/unit/examples/` をフォルダーから集める。各テストは新規シーンへ切り替えるため Maya GUI 内では実行しない。
- `inMaya/integration/test_reload_commands.py` は `subprocess` で mayapy を別プロセス起動して一時コピーのmlibを確かめるため、mayapy 以外(Maya GUI)では skip する。Maya GUI の commandPort 経由で送らない。
- mlibのSphinx文書は `maya/inhouse/mlib/_tools/build_mlib_docs.bat --no-pause` でビルドし、mlibの `_tools/check_mlib_docs.py --check-directory` で検査する(手順は `__tests__/README.md`)。2026-12-02のユーザー指定により、文書のサイトに正式なget/isの名前が載っているかを見ていた `check_mlib_doc_getter_names.py` は削除した(Sphinxの `-n -W`・改名の表(A017)・docstringの参照先の検査(L115)が代わりを務め、Sphinxはフォーマッターとテストの後にビルドする流れのまま)。

## アーキテクチャ

### ディレクトリ構成

```
maya/
├ external/     外部ツール(Git submodule。38個に加え、リグ手法の参考49個・研究論文の公開実装19個・3DCG数学論文の公開実装31個。一覧は下記「external ― 外部ツール一覧」参照)。
│               直接編集せず、変更は各submodule側で行う。
├ inhouse/      内製ツール本体
│  ├ HTools/         Mayaメニューから起動する社内ツール群
│  ├ mlib/           共通ライブラリ(Node/Plugラッパー、数学型、デコレータ等)。別リポジトリ Hsk0120/mlib のsubmodule
│  ├ MayaCommandPorts/  HTools/mlibから独立したcommandPort初期化モジュール
│  ├ AnimBar/       タイムスライダーの上にドックするアニメーション作業用のツールバー(aTools相当を自作。処理はmlib、画面はPySide、起動時に表示)。詳細は同フォルダのREADME
│  ├ AnimStash/     ポーズ・アニメーション・選択セット・ミラーの表を、自分で選んだフォルダー(ライブラリ)へ保存して使い回すツール(Studio Library相当を自作。処理はmlib、画面はPySide、入口はHToolsのメニューだけで起動時には開かない。AnimBarなどほかのツールには依存しない)。詳細は同フォルダのREADME
│  ├ integrations/   外部サービス連携(Slack, mGearガイド操作)
│  ├ FramePlayer/    コマ送り確認用の動画プレイヤー(C++のexeをパッケージ直下に置く)と、Mayaのタイムスライダーと双方向に連携するPythonパッケージ(`python/frameplayer`)。mlibに依存しない単体パッケージで、将来は別リポジトリでの公開も検討中。詳細は同フォルダのREADME
│  └ MayaCinematicCameraHUD/  C++プラグイン(別リポジトリのsubmodule。このワークスペースで編集・ビルドする)
├ modules/      各ツールをMayaに認識させる .mod ファイル(2022/2023/2024/2025/2026/2027対応、MAYA_MODULE_PATHの対象)
├ modules_disabled/  上記と同形式だが未登録の .mod ファイル(無効化されたツール/汎用ライブラリ)。有効化するには modules/ へ移動する
├ external/<名前>/workspace_modules/  Gitで管理しない手元だけのツール(再配布できないもの等)が自分で持つ .mod の置き場。起動バッチ(`maya_core.bat`・`.command`)が、あればMAYA_MODULE_PATHへ足す。そのツールのフォルダーは `.gitignore` で対象外にし、説明・設定・起動処理もそのフォルダーの中に置く(このリポジトリには書かない)
└ maya_*.bat, maya_core.bat  起動バッチ
tools/
├ send_to_maya.py  VS Code タスクが実行するMaya送信スクリプト
└ plugin_load_probe/  .mllのロードがWindowsのセキュリティ機能に止められる原因を切り分ける、デバッグ用の最小C++プラグイン(自動ロードしない。詳細は同フォルダのREADME)
```

### external ― 外部ツール一覧

`maya/external/` 配下の Git submodule 38個と、末尾「リグ手法の参考」の49個・「研究論文の公開実装」の19個・「3DCG数学論文の公開実装」の31個。いずれも直接編集せず、変更は各submoduleのリポジトリ側で行う。

**Python基盤/ラッパーライブラリ**
- `cymel`: Maya APIとコマンドの軽量ラッパーモジュール。
- `pymel`: `maya.cmds` の直訳的で非pythonicな部分を解消する、Mayaコマンドのpythonicなラッパー(nodetypes.pyを自動生成)。
- `paya`: `cmds`/OpenMaya自体を再ラップせず、その上に機能を足すリガー向けオブジェクト指向ツールキット(PyMELライクなAPI)。
- `AL_omx`: Animal Logic製、Maya APIとコマンドの薄いラッパーライブラリ(PyPi配布)。

**リギング/オートリグフレームワーク**
- `mgear4`, `mgear5`: mGear(既存記載の通り、モジュラーリギングフレームワーク)。
- `crab`: コンポーネント(腕・脊椎・脚など)単位でスケルトンとコントロールリグを構築するモジュラーリギングツール。
- `fossil`: リギング・アニメーションツール群。
- `maya-pulse`: リギングフレームワーク/ツールキット(開発中)。
- `mikan`: Maya/Tangerine向けのブループリント式モジュラーオートリギングフレームワーク。
- `trigger`: モジュラーなリギング・自動化ツール。
- `nl_rigging_tools`(nlRT): リギングツール集。
- `AdvancedSkeleton`, `AnimationAid`, `AriTools`(既存記載): オートリグ/リギング支援ツール。

**アニメーション**
- `aTools`: Alan Camilo氏制作のアニメーションツールキット。
- `animation-retargeting-tool`: リグ間、またはモーキャプ→カスタムリグへのアニメーション転送ツール。
- `guppy_animation_tools`: Arc Tracerなどアニメーション制作支援ツール集。
- `ml_tools`: Morgan Loomis氏のアニメーションツールをまとめたリポジトリ。
- `Red9_StudioPack`: テクニカルアニメーション向けの総合Mayaツールパック。
- `studiolibrary`: ポーズ/アニメーションを保存・管理するQtベースのライブラリツール。
- `PoseDriverConnect`(既存記載): ポーズドリブン関連ツール。

**スキン/ウェイト編集**
- `SkinPowerTool`: SkinMagicプラグインの代替となるスキンウェイト編集ツール。
- `defWeightTransfer`: デフォーマウェイト(bend/cluster/FFD等)の転送・ミラー・変換ツール。
- `maya-skinning-tools`: スキニング支援ツール集(スムーズウェイト等)。
- `skinner`: スキンウェイトのエクスポート/インポート/転送ツール。
- `SIWeightEditor`(既存記載): Softimage風のスキンウェイト編集ツール。

**メッシュ/リターゲット**
- `MayaMeshRetarget`: RBF補間とスキンウェイトベースのクラスタリングでメッシュ変形をソース→ターゲットへ転送するツール。
- `MetaHumanForMaya`(既存記載): MetaHuman関連ツール。

**その他**
- `gt-tools`: 汎用のアニメーション/リギング補助ツール集(GT Tools)。
- `jlr_sort_attributes`(既存記載): チャンネルボックスのユーザー定義アトリビュートを並び替えるツール。
- `CharcoalEditor2`(既存記載): エディタ系ツール。
- `openrv`: ASWF製の画像・動画レビューツール(OpenRV、Apache 2.0)。FramePlayerの色再現(色の情報の読み取り・YUV→RGB・色管理)の参考として取り込み。Mayaへはロードしない。

**汎用Pythonライブラリ(Maya専用ツールではない)**
- `rich`: ターミナル出力の表・プログレスバー・シンタックスハイライト等を行うライブラリ。
- `pyyaml`: YAML パーサ/エミッタ(実体は `lib/yaml` 配下。トップレベルの `yaml/` は未使用のCython版ソース)。
- `tqdm`: プログレスバー。
- `tabulate`: テキストでの表整形。
- `natsort`: 自然順ソート。
- 上記5つは対応する `.mod` を `maya/modules_disabled/` に用意済みだが、`maya/modules/` へは未登録(MAYA_MODULE_PATH対象外)のため起動時に自動ロードされない。有効化するにはそのバージョン用の `.mod` を `maya/modules/` へコピー/移動する。個別スクリプトで使うだけなら `.mod` を経由せず `sys.path` へ直接追加してもよい。

**リグ手法の参考(2026-10-09追加、49個)**
- RBF・ポーズ補正・揺れ物・衝突・変形・IK・行列リグ・リグ構築の手法を調べるための参照用。いずれも `shallow = true`(最新1コミットのみ)。`godot`(約355MB)・`spine-runtimes`(約221MB)が大きい。入れ子のsubmodule(`cmt`・`dem-bones-python`・`maya-dem-bones`・`cvwrap`・`bl_rbf_drivers`)は未取得で、`--recursive` 時に取得される。
- Maya用: `SrtRbfNode`, `cmt`, `ypr-expression-driver`, `Simplex`, `EccentricConePSD`, `NWayBlenderMaya`, `perseus`, `TwistSpline`, `maya_bifrost`(gkRig), `boneDynamicsNode`, `bifrost_AkPBD`, `maya_expressionCollision`, `colDetectionNode`, `BlurHarmonics`, `pw_matrix_collision_rig`, `ny_collisionDeformer`, `iDeform`, `ssds`, `dem-bones`, `dem-bones-python`, `maya-dem-bones`, `MyMayaPlugin`, `direct-delta-mush`, `cvwrap`, `blurRelax`, `dm2skin`, `impulse`, `aniseed`, `rigamajig2`, `defQA`, `MayaMLDeformer`, `FDDADeformer`, `stickyTool`, `NurbBuilder_Maya2026_rigging`。
- Maya以外(発想・アルゴリズムの参照): `bl_rbf_drivers`, `blender-jiggle-physics`, `angavrilov-rigs`(Blender)、`STAR`(論文実装)、`Motion-Matching`, `Spring-It-On`, `MathUtilities`, `JigglePhysics`(C++/Unity)、`godot`, `many_bone_ik`(Godot)、`caliko`(Java)、`Everything-Will-Be-IK`、`closed-chain-ik-js`、`spine-runtimes`、`houdini_apex_graph_from_templates`(Houdini)。
- 読み込める27個(ビルド済みプラグイン・Pythonパッケージ・Bifrost compound)の `.mod` は `maya/modules_disabled/` に置き、起動時には読み込まない。有効化するには `maya/modules/` へ移動する。`Simplex`・`TwistSpline`・`BlurHarmonics`・`cvwrap`・`blurRelax`・`dem-bones-python`・`maya-dem-bones`・`ssds` はプラグイン/拡張モジュールのビルドが別途必要、`SrtRbfNode.mll` はMaya 2020向けで2022以降はロード不可、`impulse`・`aniseed` はMaya 2022(Python 3.7)ではimport不可、`dm2skin` はnumpy/scipyが必要、`MayaMLDeformer` はfbxmayaプラグインが必要、`perseus`・`colDetectionNode`・`ny_collisionDeformer`・`iDeform` のビルド済みは2022〜2023/2024/2025まで。`aniseed`・`iDeform`・`MayaMLDeformer`・`ypr-expression-driver` は有効化するとそれぞれのuserSetupが起動時に実行される。
- ライセンス表記なし(コード流用不可、発想のみ): `SrtRbfNode`, `BlurHarmonics`, `FDDADeformer`, `direct-delta-mush`, `pw_matrix_collision_rig`, `angavrilov-rigs`, `rigamajig2`, `NurbBuilder_Maya2026_rigging`。GPL/LGPL/独自/非商用(`bl_rbf_drivers`・`blender-jiggle-physics`・`Simplex`・`spine-runtimes`・`STAR`)も式・考え方の参照に留める。調査内容はローカルの `docs/research/rig-setup-techniques-2026-10-09.md`。

**研究論文の公開実装(2026-10-09追加、19個)**
- mlrig参考の論文調査(ローカルの `docs/research/rig-research-papers-2026-10-09.md`)で見つかった公開実装。いずれも `shallow = true`。`OpenUSD`(execIr)・`MetaHuman-DNA-Calibration`・`fast_cody` が大きい。`hrbf` のみGitLab。
- 変形・二次動作: `OptimisedCentresOfRotationSkinning`, `velocity_skinning_cpp`, `fast_cody`, `complementary-dynamics-cpp`, `complementary-dynamics`(MATLAB), `hrbf`(Rust/C API), `libigl`(BBW等。MPL2主体で一部GPL)。補正: `splocs`, `neural-blend-shapes`(ライセンス種別未確認)。逆リグ写像: `rig-inversion`, `OpenUSD`(execIr)。リグ定義: `openriglogic`, `MetaHuman-DNA-Calibration`(ライセンス独自)。ウェイト・自動リギング: `RobustSkinWeightsTransferCode`, `UniRig`, `Puppeteer`, `Make-It-Animatable`, `RigNet`(GPL-3.0)。ポーズ生成: `protores-boris`(非商用)。
- Mayaで読み込めるのは `MetaHuman-DNA-Calibration` のみ(Maya 2022〜2024のビルド済み `embeddedRL4`・`MayaUERBFPlugin` と `dna`/`dnacalib`/`dna_viewer`)。`.mod` は `maya/modules_disabled/MetaHuman-DNA-Calibration.mod`。有効な `metahuman_for_maya.mod` と同名プラグインを含むため、同時に有効化しない。ほかはC++・MATLAB・PyTorch等の研究コードで `.mod` なし。

**3DCG数学論文の公開実装(2026-10-10追加、31個)**
- 3DCG表現の数学論文調査(ローカルの `docs/research/cg-math-papers-2026-10-10.md`)で見つかった公開実装。いずれも `shallow = true`。入れ子のsubmoduleを持つもの(`zombie`・`geometry-central`・`mfem` など17個)は未取得で、`--recursive` 時に取得される。`ipc-toolkit`・`beta-splatting`・`IPC`・`kaolin` が比較的大きい。DeepPhase公式実装のAI4Animation(約5.5GB・非商用)はユーザー判断で追加していない。
- 形状処理・PDE: `zombie`(Walk on Spheres/Stars), `geometry-central`, `nonmanifold-laplacian`, `robust-laplacians-py`, `vector-heat-demo`, `SWN`, `repulsive-curves`, `repulsive-surfaces`, `lifting_simplices_to_find_injectivity`, `invertible-maps`(AGPL-3.0), `NeuralJacobianFields`(Adobe、商用不可)。
- 曲線・陰関数・新表現: `UnityC2InterpolatingSplines`(Yuksel C2スプラインの非公式実装), `basalt-headers`(Lie群B-spline), `smoothdists`, `1-Lipschitz-Neural-Distance-Fields`, `neural-implicit-queries`, `jaxgptoolbox`, `2d-gaussian-splatting`(非商用), `beta-splatting`, `3D-student-splatting-and-scooping`(GPL-2.0), `SC-GS`, `DevelopableApproximationViaGaussImageThinning`(ライセンス表記なし)。
- シミュレーション: `IPC`, `ipc-toolkit`, `avbd-demo3d`, `Houdini-VBD`, `YarnBall`(Stable Cosserat Rods、GPL-3.0), `mfem`(ライセンス表記なし), `simkit`, `kaolin`(Simplicits), `ppf-contact-solver`(Cubic Barrier)。
- Mayaで直接読み込めるもの(Mayaプラグイン・Maya用Pythonパッケージ)は無いため `.mod` は用意していない。ライセンス表記なし・GPL/AGPL・非商用のものはコードを流用せず、論文の式・考え方の参照に留める。

### HTools ― メニュー登録の仕組み

- `HTools/userSetup.py` がMaya起動時に評価される。GUI起動時のみ・同一セッション内では1回のみ実行される(`MAYA_INHOUSE_USERSETUP_INITIALIZED` 環境変数で二重初期化防止、バッチモードはスキップ)。
- `HTools/` 直下のサブディレクトリ(`animation/`, `material/`, `rigging/` 等、`__` で始まらないもの)をカテゴリとして走査し、各サブディレクトリ内の `.py` ファイル(`__init__.py` を除く)をメニュー項目として動的にQtメニューバーへ追加する。**新規ツールを追加する場合はカテゴリフォルダに `.py` を1本置くだけでHToolsメニューに現れる**(明示的な登録コードは不要)。
- メニュー項目クリック時は `runpy.run_module("HTools.<category>.<tool>", run_name="__main__")` として対象モジュールをその場で実行する。
- `HTools/searchable_menu.py` の `SearchableMenu`(`QtWidgets.QMenu` 拡張)が検索フィールドとフラット/階層表示切り替えを提供する。
- PySide6を優先し、無ければPySide2にフォールバックする実装(Maya 2025以降はPySide6、2022はPySide2)。
- 2026-11-23のユーザー指定により、`HTools/byMlib/<カテゴリ>/<ツール>.py` に元のツールをmlibで書いた版を置き(元のファイルは変えない。mlibの使用事例を増やすため)、メニューの「byMlib」の下に出す(`byMlib` はカテゴリにしない)。ほかのinhouseのツールも各ツールの `byMlib/<元と同じ相対パス>` に置き、`tools/by_mlib.py <ツールのフォルダー> [--standalone] -- <テストの入口>` で元のテストをmlib版に対して流せる。mlib版はMayaの処理があるファイルだけで、mlibに無い機能の箇所には `# byMlib-gap:` の目印を付ける。
- `_` で始まるフォルダー(`__pycache__`・説明ページの `_docs`)はカテゴリにしない。説明ページは `HTools/_docs/<カテゴリ>/<ツール名>.rst`(Sphinx、GitHub Pages の `htools/` に公開、画面のスクリーンショットは `_docs/_static/images/<カテゴリ>/`)。HToolsメニューのツール名の右端の「?」(`searchable_menu.py` の `ToolMenu`/`HelpIconMixin`)でそのツールのページが開き、末尾の Help > HTools Documentation で目次が開く。画面のあるツールは画面の Help から `HTools.toolHelp.openHelp("<カテゴリ>", "<ツール名>")` で自分のページを開く。**ツールを追加・変更したら、そのページとカテゴリの目次も更新する**。

### mlib ― Maya API 2.0 ベースの共通ライブラリ

主に `maya.api.OpenMaya`(API 2.0)を用いたノード/アトリビュート(plug)のラッパーを提供する。通常更新はUndo可能なcmds、対応するfast更新はOpenMayaを使用し、公開名と型対応は明示登録する。読み取りはom2を基本とし、`fast`引数は通常経路より速くなる書き込みに置く(2026-10-30のユーザー指定。デコレーター・コンテキストでは切り替えず引数だけで指定し、内部の処理へ`fast=fast`で渡す。速度差がほぼ無いものには付けない。6.1.0で`Mesh.setPoints`・`NurbsCurve.setCvPositions`(現`setPoints`)・`setColor`・`toggle`・`pruneWeights`・`DrivenKey.setKey`へ足した。2026-10-31のユーザー指定により、速くならない・効果がほぼ無いfastは引数と処理ごと削除する(7.0.0で`ShadingEngine.assign`・`ObjectSet`/`DisplayLayer`のメンバー操作・`setCurrent`・`Joint.reparentChildren`/`freezeRotate`・`AnimCurve.shiftKeys`/`scaleKeys`/`mirror`・`Plug.setKey`/`setEnumNames`・`SkinCluster.redistributeWeights`から外した)。3.0.0でduplicate・select・Namespace・mute・matchTransform・influence除去のfastを外した。例外と理由、cmds→om2置換時の突き合わせ規約は`docs/mlib-api-design.md`の「判断に迷う場合」)。短縮名の別名引数はMayaコマンドのフラグを受ける入口(`cmds/`・`addAttr`・`addConstraint`・`makeIdentity`等)だけに置く(例外として、2026-11-11のユーザー指定(12.2.0)により`worldSpace`を受ける公開メソッドはすべて短縮名`ws`も受け、`noMaya/test_mlib_publicArgs.py`が検査する。12.3.0で`cmds/`の作成関数もMayaの短縮フラグ(`n`・`sj`/`ee`・`mi`・`d`・`r`・`w`/`h`/`ax`等。`parent`の`p`は付けない)を受ける)。2.0.0〜6.0.0(2026-10-27〜30)で統合・廃止・改名・削除したAPIは、分割前のこのリポジトリのgit の履歴(各版のコミットメッセージ)で追う(変更履歴のページ `changelog.rst` は2026-11-12のユーザー指定で削除した)。公開の独自引数もlowerCamelCase(Mayaのフラグと同名の引数はMayaの表記、内部関数・ローカル変数はsnake_case)で、`__tests__/noMaya/test_mlib_publicArgs.py`が検査する。アトリビュートの呼び名はMayaのコマンドに合わせ、要素を持つものは「マルチアトリビュート」(`MultiPlug`・`isMulti()`、その要素は`isMulti(element=True)`)、子を持つものは「コンパウンドアトリビュート」(`CompoundPlug`・`isCompound()`)と呼ぶ(OpenMayaの`MPlug.isArray`・`isElement`との対応表は`docs/mlib-api-design.md`冒頭)。内部名(`_require_`/`_resolve_`/`_<method>_fast|_cmds`)・fastの定型・例外の分類と文言・docstringの固定文は`docs/mlib-api-design.md`の「内部実装の定型」を正とする。

- **明示的な公開・型登録** (`mlib/core/registry.py`): `nodes/__init__.py`・`plugs/__init__.py`の通常importと`__all__`へ公開名を追加し、`_WRAPPER_CLASSES`辞書へMaya型名とクラスの対応を宣言する。クラスの走査や登録デコレーターは使わない。登録表に無いMayaのnodeTypeは要求時に動的クラス(型名の先頭を大文字にした名前。`mlib.nodes.<TypeName>` でも取得でき、Mayaが認識しない型名はAttributeError)を生成して補完する。生成クラスは`__all__`・モジュール属性・Sphinxに載せず、`mlib.reload()`・登録表の変更(`register/replace/clear`)・`Plugin.load/unload`で廃棄して次の照会で作り直す(保持中の生成クラス参照は`mlib.nodes.<TypeName>`を取り直す)。手書きクラスの明示登録は維持し(`"constraint"`は`Constraint`として登録、`"node"`は登録しない)、拡張の登録は生成より優先する。コマンドは`cmds/__init__.py`とルートの通常import/`__all__`、commonのみ遅延公開の`_exports`と`TYPE_CHECKING`を更新する。追加・削除後は`py -3 maya/inhouse/mlib/_tools/check_mlib_exports.py`で検査する。2026-11-05のユーザー指定(10.4.0)により、`nodes`・`plugs`・`components`・`maths`・`common`の`__all__`にあるクラス(別名・例外クラスを含み、定数・関数・`Object`は除く)はルートの`__getattr__`で`mlib.Joint`のように所属パッケージから毎回取得し、推奨の書き方とする(`mlib.nodes.Joint`も同じクラス)。ルートへimportして保持しない。名前が重なる場合はルートの名前→nodes→plugs→components→maths→common→生成クラスの順に優先する。ルートの`__all__`(`_names + sorted(_classes)`)と`dir`にクラス名を載せ、`mlib/__init__.pyi`の再公開は`_tools/generate_mlib_stubs.py`が書き出す。任意拡張は`MLIB_EXTENSION_API`と明示対応表を検証して自動探索・登録する。
- **型の選択**: `Node.__new__`(`mlib/nodes/node.py`)が対象のMaya nodeTypeから登録済みラッパーを選び、未登録の型は動的クラスを生成して返す(`Node`へのフォールバックはMayaが認識しない型名だけ)。動的クラスの基底はMayaの継承チェーン上で最も近い登録クラスで、間にある抽象型(`weightGeometryFilter`・`containerBase`・`entity`等)のクラスは生成しない(デフォーマー共通の`geometryFilter`は10.1.0から手書きの`GeometryFilter`として登録し、`SkinCluster`・`Cluster`・`BlendShape`・生成されるデフォーマーの基底にする)。
`getType()`はNode・PlugともにMayaの型名を返す(NodeはnodeType名で`getType(inherited=True)`は基底→自身の順のlist、Plugはアトリビュートの定義型名でgenericはNone。旧`Plug.getDataType`は無い)。Mayaの継承に基づく判定は`isType()`、Pythonクラスは`type(x)`/`isinstance`で行う(手書きクラスの`isinstance`はMayaの抽象祖先を含まず、生成クラスは最寄りの登録クラスの派生であることだけを保証する)。`Node`を基底とした取得と、`Joint`等の具体型を明示した構築の検証を区別し、不一致の型へ黙って差し替えない。
- **maya.cmds・OpenMaya との受け渡し**: `Node`/`Plug`/`Component` はそのまま `maya.cmds` に渡せる(`__str__` が毎回取り直す一意な名前を返す。Plug は「ノードの一意名 + ロング名のアトリビュートパス」)。コンポーネントの集まりは cmds がシーケンスとして展開する。`MultiPlug`(マルチアトリビュート全体)自体と `om2.MObject` は cmds に渡せない。mlib のコマンドは Node/Plug/Component/集まり/`MObject`/`MDagPath`/`MPlug` を受け付ける(`core/object.py・nodes/node.py・plugs/plug.py・components/component.py`)。Node/Plug を str や `__len__` を持つ型にしない(cmds の解釈が変わる)。`MultiPlug` も `__len__` を持たない(cmds が位置0〜len-1の並びとして展開し、論理番号と違う値を黙って返すため。要素数は `len(getIndices())`)。`in` は論理番号の存在を返す。`repr` は `MultiPlug('pma.input1D')` のようにラッパーの型名を表示する。5.0.0 から、角度アトリビュートの数値(`Plug.get/set`・`setRotate`・`DrivenKey.setKey`・`addAttr` の範囲等)の既定は度(`unit="rad"` で指定可。`EulerRotate`・`Quaternion` の中身は om2 と同じラジアン)、`node.tx = 5` はその Plug への書き込み。6.0.0 から、時間の数値(`AnimCurve` の時間入力、time 型アトリビュートの `get/set` 等)の既定は現在のUI時間単位のフレーム(`timeUnit="sec"` で秒)。受付対象と制限は各公開APIのdocstringと `docs/mlib-api-design.md` を参照する。
- **`mlib/cmds/`の明示公開**: `getNode/getPlug/createNode/ls/delete/duplicate/select/objExists`の基礎8入口と、作成関数(`createContainer`(`dag=True`でdagContainer)・`createDagPose`・`createIkHandle`・`createBlendShape`・`createCurve`・`createCircle`・`createLocator`・`createPoly(kind)`(cube・sphere・cylinder・plane)・`bindSkin`、10.1.0の`bakeDeformer`、10.2.0の`bakeResults`・`createJointChain`、12.4.0の`createGroup`・`createNurbsPlane`・`createDeformer(kind, targets)`(cluster・lattice・wire)。2026-11-24に`createDagContainer`・`createPolyCube`等・`createCluster`等をまとめた)を提供する(8.0.0。
2026-10-31のユーザー指定で、ノード型のcreateクラスメソッドは「存在しないインスタンスを作ってからcreateする」形になるため廃止し、cmdsの関数へ移した)。ノードの作成は`mlib.createNode(type, name=..., parent=..., fast=...)`(`cmds.createNode`相当。実際のnodeTypeに対応するラッパーを返す)だけで行い、`Node.create`・`Transform.create`等の型付きcreate・`Node(name, create=True)`は無い(constructorは取得専用)。`fast=True`はOpenMayaで作成しUndoに記録しない。未知の型名はどちらの経路でもRuntimeErrorでノードを残さず、`query/edit`フラグは受け付けない。形状の作成関数はShapeを返し、大きさはcm。既存ノードへの操作(`Container.createNode`・`Joint.mirror`・`addConstraint`)とcommonの作成(`Namespace.create`等)はクラス側に残す。関数名とファイル名を同じlowerCamelCaseにし、通常importと`__all__`を`cmds/__init__.py`とルートへ追加する。ファイルを置くだけでは公開されない。2026-11-14のユーザー指定により、説明・Args・Returns・Raises・使用例(`Examples:` に `>>>` の形)はすべて関数のdocstringに書き、モジュールのdocstringは「何をするコマンドか(``cmds.xxx`` 相当)」の1行だけにする(VS Codeの補完と型スタブは関数のdocstringしか読まず、Sphinxの専用テンプレートも関数のdocstringだけを出すため。以前のSynopsis/Return value/Flags/Examples形式のモジュールdocstringは同じ説明が2回出ていた)。`mlib.reload()`は現在の定義と明示公開を読み直す。
- **依存順リロード** (`mlib/core/reload.py`): `mlib.reload()`が現存モジュールのglobals内参照から依存順を推定し、依存先から再読み込みする。型登録表はルート、各cacheは所有moduleが再生成する。任意拡張は解除後に再検出・登録し、外部SDK/Mayaプラグインは再ロードしない。動的クラスのキャッシュは登録表が持つため、登録表の作り直しで生成クラスも廃棄される。更新後は保持中のNode/Plug・生成クラス等を取得し直す。全体のatomicな巻き戻しは保証しない。
- **複数形からの単数メソッドの呼出し**(12.2.0、2026-11-11のユーザー指定): `Nodes`(と派生の`Joints`・`SkinClusters`)・コンポーネントの複数形は、自分に無い公開メソッド名を`__getattr__`で各要素の同名メソッドへ転送し、戻り値を保持順のリストで返す(書込みも常にリスト。明示メソッドが優先。名前で呼ぶ`Nodes.callEach`も同じ)。型スタブは転送メソッドを書き出し、`Nodes`は要素の型を引数に取る(`mlib.ls(type="transform")[0]`が`Transform`として補完される)。規則は`docs/mlib-api-design.md`の「複数形ノードの基底クラス」。
- `mlib/maths/`: `Vector`/`Translate`/`Scale`/`Shear`(`om2.MVector` を継承)、`Quaternion`(`MQuaternion`)、`EulerRotate`(`MEulerRotation`。`Vector` の派生ではない)、`Matrix`(`MMatrix`)、`Transformation`(`MTransformationMatrix`。ピボット・回転順序・rotateAxis と、Joint の jointOrient・inverseScale を持つ。`Transform.getTransformation`/`setTransformation` で読み書きする)。`XformMatrix`(親を持たない値のクラス。Mayaが matrix のアトリビュートに保存する xform のデータ37個(jointOrient・親のスケール・segmentScaleCompensate まで)を持ち、`XformMatrixPlug`(transformの派生とdagPoseの `xformMatrix`)の `get()` と `MatrixPlug.get(xform=True)` が返す。2026-12-02)。`NurbsCurveData`(親を持たない値のクラス。nurbsCurve のデータ(次数・形・CV・ノット・ウェイト・次元)を持ち、`NurbsCurvePlug`(`cached`・`create`・`local`・`worldSpace` など)の `get()` が返し、`set()` へ渡すと `cmds.setAttr(type="nurbsCurve")` の1回で書く。2026-12-03)。om2 の関数へそのまま渡せ、演算は om2 の実装で高速に行う。意味は om2 に合わせる: `q1*q2` は q1 を先に適用、`v*m` は行ベクトルの方向変換、`m*v` は列ベクトルの積、位置の変換は `Matrix.transformPoint()`、分解は `MTransformationMatrix` の規約。値は可変でハッシュ不可(dict のキー・set の要素にできない)。`EulerRotate` は内部値が radian で order は om2 の番号(int。名前は `orderName`)。mlib独自APIもlowerCamelCaseを使う。戻り値は各メソッドの契約に従い、継承したom2のメソッド名と独自補助の名前を区別する。`easing` だけは標準 `math` のみ。
- `mlib/components/`: Mesh/NurbsCurveの部分要素を、作成時に番号を固定した参照として提供する(`Vertex`/`Vertices`、`CV`/`CVs`、`Edge`/`Edges`、`Face`/`Faces`、`UV`/`UVs`、12.4.0の`SurfaceCV`/`SurfaceCVs`・`LatticePoint`/`LatticePoints`・`VertexFace`/`VertexFaces`)。座標は都度シーンから取得する。座標の書込み(頂点・CV・UVの`setPosition`系とミラー。`worldSpace`、速くなるため`fast`あり)は3.0.0で外したが12.1.0で戻した。トポロジー変更後の番号の同一性は保証しない。
- 選択・名前空間・参照関係、単位、プラグイン導入状態、イベント・遅延実行は`mlib.common`へ置く。参照列挙は`mlib.common.references.listReferences()`、参照ノードは`mlib.nodes.Reference`で扱う。汎用UIは利用側のMaya標準APIを使い、本体へ旧パッケージを再追加しない。2026-11-23のユーザー指定により、シーン・プロジェクト・FBXの操作をmlibに入れない決まりを無くし、シーンのファイルは`mlib.Scene`(`common/scene.py`。`pathlib.Path`の派生で、`Scene.getCurrent()`・`isModified`・`newFile`・`isCurrent`・`openFile`・`save`・`importFile`・`reference`・`export`)で扱う(`references.createReference`も残す)。
- `mlib/decorator.py`: `undoChunk`、`undoTransaction`、`nativeUnits`、`preservedSelection`、`preservedSkinShape`、`viewportOff`の既存6入口を公開する。fast/safeの状態管理・内部wrapper・フラグ正規化も同ファイルへ集約する。インスタンス固有のcontextは各クラスに残し、既存の装飾順序・Undo/fast/safeの意味を維持する。
- `mlib/util.py`: クラスに属さない`legalizeName`・`measure`・`mirrorArguments`の3関数を公開する。数学値と空間指定の内部helperは先頭`_`で区別し、標準ライブラリだけをimportする。ログは`mlib.logger`、進捗表示は`mlib.common.progressBar`が担当する。
- `mlib/__init__.py`は`core`・`util`等のモジュール、`reload()`、明示したコマンドと各パッケージのクラス(`__getattr__`経由)を公開し、版番号`__version__`を持つ。版番号は`_version.py`(現行`0.0.1`)だけに書き、`__init__.py`がimportする。`__version__`は`__all__`に入れない(`__tests__/noMaya/test_mlib_version.py`が検査する)。`maya/modules/mlib.mod`の6行の版の表記も合わせる(検査はしない)。`Object`の正式入口は`mlib.core.object.Object`、拡張管理は`mlib.core.extensions`とし、ルートから取得できるクラスは上記の`__getattr__`の対象に限る。旧`mlib._core`や移動前のcommon小モジュールの互換入口は残さない。再読み込みは廃止済みモジュール参照も除去する。

### MayaCommandPorts

HTools/mlibから独立した最小モジュール(依存は `maya.cmds` / `maya.utils` のみ)。GUI起動時のみ遅延実行でcommandPortを `:7001`(MEL)/`:7002`(Python)に開く。既存ポートは開き直さず、失敗はwarning出力に留める。VS Code連携(`tools/send_to_maya.py`)はこの `:7002` を使用する。無効化するには `maya/modules/MayaCommandPorts.mod` をmodules検索対象外へ移動する。

### integrations

- `integrations/slack/`: `post_message(text, channel="random", thread_ts=None)`。環境変数 `SLACK_API_BOT_TOKEN` が未設定または `slack_sdk` が無い場合は `RuntimeError`。
- `integrations/mgear/guide/`: mGearガイド(`isGearGuide` アトリビュートを持つtransform)の取得・更新ヘルパー。`update_guide()` は呼び出し時に初めて `mgear` を import するため、mGear未導入でも本モジュール自体のimportは可能。

### C++プラグイン(別リポジトリ)

C++のMayaプラグインは別リポジトリで管理し、submoduleとして取り込む。現在の対象は `maya/inhouse/MayaCinematicCameraHUD`(`.mll` を `release/plug-ins/windows/<Mayaバージョン>/` にコミットする構成)。

- **置き場所の規則**: このワークスペースで**編集する**リポジトリは `maya/inhouse/` 、編集せず成果物を使うだけのものは `maya/external/` にsubmoduleとして置く。編集後はまずプラグイン側リポジトリでコミットし、その後に親リポジトリでsubmoduleの参照を更新する。
- **ビルド**: `tools/build_maya_plugin.py <プラグインのフォルダ> --versions <年...>`(2022/2023/2024/2025/2026/2027 で実ビルドとロードを確認済み)(または VS Code のタスク「Maya plugin: Build MayaCinematicCameraHUD」)。Visual Studio・CMake・ツールセットを自動検出し、ビルドフォルダは `.maya-output/plugin-build/` 配下(Git対象外)に作る。`--list` で検出結果を確認できる。
- **devkit**: 別配布のdevkitは不要。Maya 2025/2027 のようにインストール先に `cmake/pluginEntry.cmake` が無い版や、Qt用zipが未展開の版は、`tools/maya_devkit.py` がインストール先(ヘッダ・lib・moc・Qt用zip)から `.maya-output/devkit/<年>/` にローカルdevkitを自動生成する(Program Files配下は書き換えず、管理者権限も不要)。別途入手したdevkitを使う場合は環境変数 `MAYA_DEVKIT_<年>` に `devkitBase` を指定する。ツールセットの対応は 2022=v142、2023=v142、2024=v143、2025=v143、2026=v145、2027=v145(`tools/build_maya_plugin.py` の `TOOLSETS`)。
- **ロード**: `maya/modules/<名前>.mod` の `MAYA_PLUG_IN_PATH` で検索パスに通すだけで、自動ロードはしない(Plug-in Manager または `cmds.loadPlugin` で読み込む)。初回ロード時にMayaの「信頼されていない場所からのロード」警告ダイアログが出てGUI(とcommandPort経由の送信実行)が止まるため、ロード前に信頼済みの場所へ登録しておく。登録は Preferences > Security > Plug-ins の「My trusted plugin locations」で「Add」するか、警告ダイアログで「Apply to all plugins in this location」にチェックして Allow する(各フォルダ1回のみ。プラグインのフォルダはバージョン別なので使う版の分だけ)。**スクリプトからの登録はできない**: `optionVar SafeModeAllowedlistPaths` への追記はMayaのSafeModeが拒否する(戻り値1・値は変化せずセキュリティログに reject/Deny)ため、迂回せず手動で行う。HToolsの「system > checkWorkspacePluginTrust」は、`maya/inhouse/` 配下で未登録の場所を確認して一覧表示し、Preferences画面を開く読み取り専用ツール。自動テストやCIでは、警告が出ないmayapy(`maya/inhouse/mlib/__tests__/runMaya.py` 等)を使う。
- **注意**: 上記の「mlib内では独自プラグインを用意しない」方針は mlib のコードに対するもので、別リポジトリのC++プラグインは対象外。ビルドすると追跡対象の `release/**/*.mll` が書き換わるため、リリースとしてコミットする意図が無い場合は `git checkout -- release/` で戻す。

## 開発上の注意

- 2026-11-16のユーザー指定により、バッチ・ツール・テストはドライブに依存させない(ワークスペース・作業フォルダー・システムの一時フォルダー・Mayaが別々のドライブにあっても止まらないようにする)。作業用の一時ファイルは、システムの一時フォルダー(`%TEMP%`)ではなく手元へ作る: ワークスペースのツールは `tools/local_temp.py`(`.maya-output/temp/`。`temporary_directory`・`make_file`・`as_default`)、mlibは `_tools/.temp/`(noMayaのテストと型スタブの生成)と `__tests__/_output/`(Mayaのテスト)、AnimBar・SkinWeightKitのテストは各 `__tests__/_output/`。手元へ書き込めないときは、止めずにシステムの一時フォルダーを使う。Mayaを使う実行は終了時に一時フォルダーを消せないことがあるので、次の実行の最初に1日より前の残りを掃除する。別のドライブどうしの相対パス(`os.path.relpath`・`Path.relative_to`)・`os.rename`・ハードリンクに頼らず、Mayaの場所は `C:\Program Files` と決め打ちせず `%ProgramFiles%` を使う。確認は、mlibを別のドライブへ複製し、さらに別のドライブを作業フォルダーにして6本のバッチを実行する。

- Pythonの単体実行環境(venv)は用意されていない(pipはMaya起動用の `maya/site-packages/<年>/<グループ>` への取得だけ)。全てMaya本体(GUIまたはmayapy)を介して動作する前提で、純粋ロジックのテストであってもMaya経由で実行するのがこのリポジトリの標準的な方法。
- `maya/external/*` はGit submodule。変更が必要な場合は各submoduleのリポジトリ側で行う(親リポジトリからの直接コミット対象ではない)。
- 新規clone後は `git submodule update --init --recursive` が必要。
- mlib内では独自のMayaプラグインを実装・同梱・自動ロードしない。`MPxCommand` / `MPxNode` / `MFnPlugin` による登録は、Undo対応やバージョン差の回避目的でも追加しない。既存の内部プラグインもこの方針の解消対象とし、残存している場合は未対応箇所を明記する。Maya標準コマンドと既存のUndo可能な処理を優先し、実現できない機能は制限・未対応として明示する。`mlib.environment`による既存プラグインの状態照会・明示的なロード管理は、この禁止の対象に含めない。

## リグ検証の共通ワークフロー

リグの動作・計算を検証してユーザーへ見せる場合は、Codex・Claude Code・GitHub Copilot共通で、次の順序を標準とする。詳細と既存ツールの使い方は `docs/verification-videos.md` を参照する。

1. **検証リグを作成する**: 専用のMaya GUIと検証シーンを使い、期待する挙動が伝わる最小構成を作る。入力と補正後を色分けし、カメラを固定する。境界に達する動き・境界を超える入力・安全範囲への復帰を含める。作業中のユーザーシーンを破棄しない。
2. **計算式と数値を文字で表示する**: MayaのHUD等、録画対象のmodelPanelに映る表示を使う。式、変数の意味、単位、角度の基準、固定値、各フレームの入力値と実際のDG出力を表示する。度とラジアンを区別し、見やすい順序・文字サイズ・配置にする。固定の値は固定と明記し、実際に変化する値を毎フレーム更新する。
3. **動画を撮影して検証する**: `tools/verification_video.py` の `recordVideo()` を基本に、実際のMaya表示を録画する。動画と診断JSONを `.maya-output/verification/<実行ID>/` に保存する。数値判定と、完成MP4の実フレームで文字の可読性・数値の変化・動作を確認する。判定用の計算はリグ本体への追加と区別する。失敗は失敗として報告する。
4. **Google Driveへアップロードする**: 接続済みのDrive機能で、確認したMP4を `Maya検証動画` 内の対象フォルダへ保存する。新規動画を「リンクを知っている全員・閲覧者」に設定し、既存の別ファイルの権限は変えない。メタデータでサイズ・閲覧URL・共有権限を読み戻し、`attachDrive()` でローカル結果に登録する。
5. **閲覧リンクを報告する**: Driveが返したURL、動画内の色・数値の意味、検証結果と制限を簡潔に伝える。再生処理中ならその状態を伝え、iPad実機で未確認なら確認済みとしない。

このワークフローはユーザーが希望する通常のリグ検証成果物の流れとして扱い、毎回録画・Drive保存を提案だけで終えない。ユーザーがローカルのみ等を指定した場合はその指示を優先する。Drive接続や共有操作が使えない場合もローカル録画・検証まで進め、未完了の工程と理由を報告する。認証トークンをコード・ログへ保存せず、コネクター認証をスクリプトへ流用しない。動画・画像連番はGitやGitHub Pagesへ登録せず、Sphinx掲載やコミット・プッシュは別の依頼として扱う。

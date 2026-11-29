# GitHub Copilot 作業ガイド

## 基本方針

- 2026-11-12のユーザー指定により、mlibは別リポジトリ(`Hsk0120/mlib`、版は0.0.1から始め直した)で管理し、`maya/inhouse/mlib` にsubmoduleとして置く。コードを書くときのルールの正本は `maya/inhouse/mlib/.github/copilot-instructions.md`。mlibを編集するときは必ず読む。設計の検討・経緯・作業ログ(`docs/mlib-api-design.md`・`WORK_LOG.md`・`docs/research/`)はこのワークスペースに置き、mlibへ入れない。mlibのコード・docstring・文書にHTools・mlrig・このワークスペースの情報を書かない。mlibの変更はmlibのリポジトリでコミット・pushしてから、このリポジトリでsubmoduleの参照を更新する。下記の12.4.0以前の版番号は分割前のもの。

- 2026-11-13のユーザー指定により、mlibでPyMELの名前を書くのは文書の紹介文(`_docs/source/whymlib.rst`)だけとする。mlibのコード・コメント・docstring・メッセージ・テスト・ほかの文書・ファイル名・コミットメッセージには書かない(mlibの `noMaya/test_mlib_wording.py` が検査する。mlibの履歴からも削除済み)。他のライブラリで使われる名前への案内は「maya.cmdsやほかのライブラリの名前」のように書く。mlibの指示ファイルではこの名前を書かず「紹介文で比較に挙げる他のライブラリの名前」と表す。このワークスペースの文書(設計文書・`maya/external/pymel` の説明等)は対象外。

- 2026-11-22のユーザー指定により、mlibの書式の検査を強めた(mlibの実際のコードを例に1項目ずつ決めた。経緯と件数は`docs/mlib-api-design.md`の「2026-11-22の追加」)。**コミットの前に、必ずmlibのフォルダーで`_tools\format_mlib.bat --check --no-pause`を実行し、最後の行が`[OK]`であることを確かめる**(コミット前のフックは置かない。エージェントも人も毎回自分で確かめ、`[NG]`ならコミットしない)。ruffには族ごとでなくコードを1つずつ足した: Mayaのimportの別名の固定(`cmds`・`mel`・`maya_utils`・`om2`・`oma2`・`om1`・`oma1`・`omui`)、本体の`print`禁止(`T20`)、本体の`except Exception`(`BLE001`。後始末だけ`# noqa: BLE001 <理由>`で残す)、バグになりやすい書き方(`RUF012`・`RUF017`・`RUF034`・`PLW0642`・`PLW1641`・`PLR0124`・`PLC0206`)、条件式・式・ループ・docstringの形の統一(`SIM101/102/103/105/108/114/300`・`PLR1714`・`PLR5501`・`FURB167/171`・`RUF005/015/021/046/059`・`PERF401/402`・`RSE102`・`D202/205/209/301`)、本体のループ変数の上書き禁止(`PLW2901`)。`E501`(160桁超え)は入れない。`check_mlib_layout.py`には、関数・メソッド・クラスの名前の形(L053)、モジュール直下の名前の形(L054。大文字は変わらない値でlist・setにしない、関数の中で書き換える名前は小文字)、mlibの中のimportの別名の禁止(L055。先頭に`_`を付けて隠すだけは可)を足した。

- 2026-11-13のユーザー指定により、mlibのコードの整形はruffで統一する(人による差を無くすため)。設定は`maya/inhouse/mlib/ruff.toml`(行幅160・`target-version = "py37"`・改行はnative・末尾カンマで改行を強制しない)が正本で、`ruff format`が空白・空行・改行位置・引用符を直し、`ruff check --fix`がimportの並び・未使用名・Mayaのimport形式・ファイルパスのpathlib・テキストI/Oの文字コードを直す。2026-11-14のユーザー指定により、選ぶルールはF・E4/E7/E9・W・I・B・ICN・ARG・PTH・C4・RET・UP・TC・G・INT・LOG・PIE・ERA・DTZ・PLE・PLW1514・RUF100(効いていないnoqa)・RUF022(`__all__`の並び)・RUF001〜003(全角と半角の統一)とし、`ruff.toml`に1行ずつ用途を書く。`required-version = "==0.17.5"`で別の版のruffは実行を拒否し(VS Code拡張が同梱する版で結果が変わるのを防ぐ)、`explicit-preview-rules = true`でpreviewのルールはコードを明示したものだけにする(ruffを上げたとき検査が黙って増えるのを防ぐ)。日本語の文中でも括弧は半角`()`で書く(`allowed-confusables`で「ノ」「×」「µ」「～」「１」を許し、全角括弧だけを報告する)。`PLE0605`はルートとcommonの`__all__`を実行時に組み立てる仕様のため除外し、テストは`C408`(`dict()`を`{}`へ)も除外する。D・DOC・ANN・N・EM・TRY・FBT・TID・SIM・S・PLC・PLR・COM・Qと`format.docstring-code-format`は入れない(理由は`docs/mlib-api-design.md`)。入口は`maya/inhouse/mlib/_tools/format_mlib.bat`(引数なしは整形して残りを表示、`--check`は変更せず検査、ターミナルからは`--no-pause`)。導入は`_tools/setup.bat`の1本だけで、`_tools/.venv`へruffとSphinxをまとめて入れる(2026-11-14のユーザー指定により`.venv`は1つに統合し、`_docs/setup.bat`は廃止した。PCの環境は変えない。Sphinx 8.2の都合でPython 3.11以上、Pythonが無ければMaya 2027〜2025のmayapyで`_tools/.mayapy-site`へ入れる)。ruffの版は`_tools/requirements-dev.txt`で固定し(`ruff==0.17.5`)、上げるときは全体を整形し直して一緒にコミットする。`.pyi`(生成物)・`_docs`・`*.md`は整形の対象外。初期化順が仕様の`__init__.py`はimportを並べ替えない(`I001`を除外)。E741(`l`等の短い名前)はMayaの短縮フラグに使うため除外する。フレームのファイル名を`os.path.normcase`で大小を無視して比べる`logger.py`・`decorator.py`は`PTH`の対象外、テストはパスをMayaのコマンドへ文字列で渡すため`PTH`の対象外、ループ内で作って同じ周回で呼び切る関数があるため`B023`も対象外とする(いずれも`ruff.toml`に理由を書く)。ruffに無い検査は`_tools/check_mlib_layout.py --check`が持ち、重複する検査は持たない(2026-11-14にruffと重なる検査を削除し、`--fix`はクラス内メンバーの順だけを直す)。2026-11-14のユーザー指定により、ルールに書いてあって誰も見ていなかった検査を同スクリプトへ追加した: 位置(L004〜L006の定数・`__all__`・`if TYPE_CHECKING:`)、クラス内メンバー順と対になる操作の隣接(L020〜L023)、内部名と function set・関数内importの理由コメント(L050〜L052)、例外の文言とUndoチャンク名・fastの受け取り(L060〜L064)、docstringの見出し・Raisesの並び・1行目の句点・fastの固定文・用語・公開定数の説明と、Args:の名前・位置引数の順・残ったTODO(L070〜L077。L076だけは内部のdef・__init__も見る。self・cls・*args・**kwargsは書いても省いてもよく、短縮名を元の名前の直後へ置くためキーワード専用引数の順は問わない。L077は情報表示)。docstringが無いdefには`--template-docstrings <ファイル>`が雛形を入れる(署名からArgs:の名前と並び、本文からReturns:/Yields:/Raises:を決め、fast・ws・値を返さないReturns:は固定文で完成させる。書けない説明のTODOは型として読まれない形にして、型スタブの生成とSphinxのビルドを止めない。既存のdocstringは書き換えない)、Python 3.7(Maya 2022)で動く書き方とpropertyのgetter(L080・L081)、入力assert(L040)と列挙(L041は確認候補)。新しい族は L05x=内部名と命名、L06x=例外とログ、L07x=docstring、L08x=Python版とpropertyで分ける。1クラス1ファイルと単数クラスの`__len__`/`__iter__`は、現状の違反がすべて意図的で許可表が要るため入れない。

- 2026-11-13のユーザー指定により、互換のために残す引数は置かない(使わなくなった引数は削除し、呼出し側・docstring・型スタブも直す)。`ruff check`の`ARG`で未使用引数を検出し、基底クラスの契約・Mayaのコールバック・差し替える関数のように「呼ぶ側が決めた引数」で必要なものだけ`# noqa: ARG00x`と理由を書いて残す(`*args`・`**kwargs`は`ignore-variadic-names`で対象外。テストは`__tests__/**`で除外)。それ以外で使わない引数は、先頭に`_`を付けるのではなく削除する。公開APIの引数を削除するときは、Maya 2027のテスト一式と利用側(`tools/run_rig_packages.py --suite all`)を通してから行う。

- 2026-10-25のユーザー指定により、公開APIの入力検証はassertでなく型付きraiseを使う（テスト・内部整合性のassertは可）。単純な番号/要素の列挙はenumerate、ファイルパスはpathlib、テキストI/Oは明示encodingを基本とする。既存layoutのL040/L043で入力assert候補/文字コード未指定、L041/L042で列挙/pathlibの確認候補を表示する。assertの修正は`--fix-asserts TypeError/ValueError`と対象ファイル・`--line`を明示し、例外型や文字コードを自動推測しない。MayaのDAG名・添字更新・テスト/内部assertを一律変換しない。検出範囲と修正条件は`docs/mlib-api-design.md`の「入力検証・列挙・ファイル操作」を参照する。

- 2026-10-25のユーザー指定により、代入・複合代入・比較演算子の前後は空白1つ、同じ行で次の項目が続くカンマの後は空白1つ、括弧内側は不要な空白なしとする。型注釈なしの既定値・キーワード指定は`fast=False`、型注釈付きの既定値は`fast: bool = False`。行末コメントの前は空白2つ以上、`#`の後は空白1つ（Sphinxの`#:`記法は維持）。名前へ直接代入するlambdaは通常のdefにし、コールバック引数等のlambdaは許可する。2026-11-13のユーザー指定により、空白の項目は`ruff format`が自動で直し、名前付きlambdaは`ruff check`の`E731`が報告する(`ruff.toml`が正本)。詳細と対象外は`docs/mlib-api-design.md`を参照する。

- 2026-10-25のユーザー指定により、mlib・`mlib_*`のimportは原則モジュールdocstringの後、定数・関数・クラス定義の前にまとめる。`from __future__`は通常importより先。標準ライブラリ → Maya等の外部 → mlib内部（相対import・`mlib.*`、拡張では自パッケージも含む）の順に分類し、グループ間に空行1行を置く。関数内importは循環参照・任意依存・Maya非依存の維持など必要な理由がある場合だけ使い、直前に短い理由コメントを付ける（同じ理由の連続したimport群は1つでよい）。`import os, sys`は分離し、`from x import A, B`は許可、`from x import *`は禁止。分類と並び替えは`ruff check --fix`(I001)が行う(初期化順が仕様の`__init__.py`は対象外)。インデントはスペース4、末尾空白なし、長い式は原則括弧内で改行する。reload・型登録等の初期化順、`TYPE_CHECKING`、対応Python構文と文字列データは保持し、一律にimportを移動しない。詳細は`docs/mlib-api-design.md`の「ファイル・クラスのレイアウト規則」を正とする。

- mlibの実行フォルダは `cmds`・`nodes`・`plugs`・`components`・`maths`・`common`・`core`・`json` とする。選択・名前空間・参照関係、単位、プラグイン導入状態、イベント・遅延実行と既存の汎用計算の型は `common` 直下へ置き、領域別のサブフォルダは増やさない。汎用UI・設定ストアは本体へ追加しない。2026-11-11のユーザー指定により、シーンのデータのJSON保存・復元の部品は `json`(数学型の変換・ヘッダー付きファイル・ノード/Plug/コンポーネントの参照と名前の対応付け・`ValidationReport`)に置き、1つのノードが持つデータ(スキンウェイト・カーブ形状・BlendShape)はそのノードクラスのメソッドに直接書く。2026-11-29のユーザー指定により、複数ノードのデータ(ポーズ・アニメーション・アトリビュート・ドリブンキー・選択)を保存・復元する `Snapshot` 系のクラスはmlibから取り出した(mlibに置かない。使う側のツールが持つ。設計の経緯は`docs/mlib-json-design.md`)。横断的に使う通知は直下の `logger.py`、デコレーター・コンテキストマネージャーとfast/safe・フラグ正規化の内部補助は直下の `decorator.py`、クラスに属さない小さな汎用関数と中立な値処理の補助は直下の `util.py`、共通基底・型判定/登録・編集基盤は `core`、文書は `_docs` に置く。`util.__all__`は`legalizeName`・`measure`・`mirrorArguments`の3件。`mlib_*` もこの責務の分類に合わせる。

- 2026-10-23のユーザー指示により、`_core`は`core`へ改名し、実行フォルダ名で公開/非公開を区分しない。正式なAPIは通常の明示import・`__all__`・文書で示し、集約した内部補助は先頭`_`で示し、既存の内部連携・登録プロトコル名は維持する。`core`内の全関数を正式APIへ拡大せず、既存の`NodeRegistry`・`reload_package`と登録用プロトコルの名前・意味を維持する。旧`mlib._core`や移動前のcommon小モジュールの互換ファイル・別名は残さない。`_docs`・`__tests__`は実行APIと別の文書・検証素材なので配置名を維持する。

- `Object` (`core/object.py`) は単数の `Node`・`Plug`・`Component` の共通基底と種類判別の入口。取得は `from mlib.core.object import Object` とし、ルートへの再公開は行わない。各型の入力解決は各基底クラス、複数入力の検証は `Nodes` に集約する。数学値・コレクション・UI・保存データを無理に継承させない。旧 `general`・`_core/coerce.py` の互換入口は置かない。拡張管理の正式入口は `from mlib.core import extensions` とし、ルート属性や旧モジュールパスは残さない。

- mlibではQt関連ライブラリ（PySide/PyQt/shiboken/qtpy等）をimportしない。Maya標準UIはcmds/melとMayaの通知APIで扱い、Qtウィジェット取得・変換は利用側のUIパッケージに置く。

- 2026-11-14のユーザー指定により、mlibの例外メッセージ・ログ・ツールの表示は日本語で書く(docstring・文書と同じ言葉に統一するため。2026-10-27の「英語に統一」を改めた)。引数名・型名・メソッド名・ノード型名などの識別子は英字のまま書き、日本語との間に空白を入れない(例: `fastはboolで指定してください`、`無効なJointのため、名前の変更はできません`、`アトリビュートが見つかりません: <名前>`)。`_tools/check_mlib_layout.py` のL060が、日本語を含まない英語の文を報告する。形式は `docs/mlib-api-design.md` の「例外の4分類と文言形式」を正とする。snapshotの報告の理由 `"locked"`・`"connected"`・`"not settable"` と、Undoチャンク名は値として決めたものなので英字のまま。Maya自身のエラーは英語のまま出る。HToolsの画面とメッセージを英語で書く指定(下記以外の項目)は変えていない。
- mlibの日本語表記では、Mayaのattributeを「アトリビュート」と呼ぶ。説明・docstring・コメント・メッセージで統一し、API識別子は変更しない。
- 2026-10-25のユーザー指定により、mlibの説明はCGWORLDのMaya記事の用語を参考にし、行列/変換行列は「マトリクス」、constraintは「コンストレイント」、四元数は「クォータニオン」とする。逆/回転/ワールド等の意味は保持し、行列式はdeterminantを指す専門語として区別する。入門の対象検索は`mlib.ls`を中心に説明し、Objectの直接呼出しを推奨例にしない。OpenMayaへの文書リンクはMaya 2027公式リファレンスを使う。API識別子・実行時の文字列・公開契約はこの文言整理で変更しない。

- mlibのクラス実装は原則1クラス1ファイルとする。ただし単数クラスと対応する複数クラスは、単数形の同じファイルにまとめる（例: joint.pyのJoint/Joints、vertex.pyのVertex/Vertices）。既存の分離済みクラスをこの規則だけで移動する必要はない。

- Aiderへの実装委譲は行わない。Maya開発時のGPU・メモリ競合を避けるため、ローカルOllamaも作業のために自動起動・モデルロードしない。実装・レビュー・検証は担当エージェントが直接行う。ユーザーが明示的に再開を指示するまで、この方針を維持する。

- C++の内製コードは日本語のDoxygen形式（`@brief`・`@param`・`@return`、必要時`@note`）でファイル・クラス・全ての名前付き関数を説明する。初心者が追えるよう、所有権・Qtシグナル/スロット・非同期処理・Maya呼出の理由もコメントする。引数や戻り値がないタグは省略し、自明な各行の逐語説明は避ける。PythonはGoogle形式docstringを使用する。詳細は `docs/cpp-documentation.md` を参照する。外部submoduleへ一括適用しない。

- mlibのAPIは「Mayaへ問い合わせる操作はメソッド」「保持する値はプロパティ」を基本とする。シーン更新は明示的なメソッドで行う。具体例と判断基準は `docs/mlib-api-design.md` を参照する。

- 外部ツールの調査メモ・比較表・候補一覧・調査インベントリは `docs/research/` にローカル保存し、Gitへ登録・プッシュしたりSphinxへ掲載したりしない。公開ドキュメントには実装済み機能の仕様・使い方を記載する。
- 動画・音声を処理するツール(`tools/video_summary.py` 等)について、Gitへ登録するもの(コード・docstring・コメント・ドキュメント・コミットメッセージ・PR・`WORK_LOG.md`)には、処理した動画の題名・イベントやカンファレンスの名前・講演者名・社名・内容を書かない。「参考事例」「試験に使った動画」「〇〇の講演で確認」のように、どの動画かを間接的に示す書き方も禁止する。使用例のファイル名は `movie.mp4` のような汎用の名前にし、動作確認は「手元の動画で確認」程度に留める。処理結果(`.maya-output/video-summary/`)はGitへ登録しない(2026-10-20 ユーザー指示)。

- このリポジトリでの説明・作業報告は日本語で行う。途中経過の報告・質問・確認・最終報告を含め、ユーザーへの返答はすべて日本語にする。英語の資料やツール出力を読んだ後、長い作業の途中、文脈が要約された後でも英語に切り替えない。コード・コマンド・識別子・ログの引用はそのままでよい。
- Claude Code / Codex / GitHub Copilot を並行運用する前提のリポジトリ。作業開始前に
  `WORK_LOG.md` を確認し、他ツールが進行中の範囲と重ならないか確認する。作業開始時に
  「進行中」へ自分の行を追加し、完了時に「完了履歴」へ移す(運用ルールは同ファイル参照)。
- 変更前に対象ファイルと近傍の実装・テストを確認し、依頼に必要な範囲だけ変更する。
- 既存の変更、未追跡ファイル、submodule の状態を保持する。無関係な修正や一括整形を行わない。
- 仕様や実行方法は `README.md` と `docs/vscode.md`、既存の実装を確認して判断する。
- Mayaで未実行の処理を動作確認済みと報告しない。

## プロジェクト構成

- `maya/inhouse/HTools/`: Mayaメニューから起動する内製ツール。
- `maya/inhouse/mlib/`: Maya API 2.0 のノード・アトリビュートラッパー、数学型、共通ユーティリティ。
- `maya/inhouse/MayaCommandPorts/`: GUI起動時のcommandPort初期化。HTools/mlibとは独立。
- `maya/inhouse/MayaCinematicCameraHUD/`: C++プラグイン(別リポジトリのsubmodule)。ビルドは `tools/build_maya_plugin.py`、ロードは `maya/modules/*.mod`。
- `maya/inhouse/integrations/`: Slack、mGearなどとの連携。
- `maya/external/`: 外部ツールのGit submodule。原則として直接編集しない。
- `maya/modules/`: Maya用 `.mod` 定義。
- `maya/maya_core.bat` と `maya/maya_*_en.bat`: Mayaの起動環境設定。
- `tools/send_to_maya.py`: 保存済みPythonファイルを起動中のMayaへ送信。

## 実装ルール

- Maya依存コードでは既存の `maya.api.OpenMaya`、ラッパー、共通ヘルパーを優先して再利用する。
- `mlib` の公開名は各パッケージの `__init__.py` で明示する。`nodes`・`plugs`・`components`・`maths`・`cmds` とルート関数は通常のimportと `__all__`、`common` は遅延公開用の `_exports` と `if TYPE_CHECKING:` を更新する。追加・削除後はMaya不要の `python maya/inhouse/mlib/_tools/check_mlib_exports.py` で公開漏れを検査する。
- Node/Plugの型対応は `nodes/__init__.py`・`plugs/__init__.py` の `_WRAPPER_CLASSES` 辞書へ明示する。公開名の宣言と型対応を分け、登録済み型からのラッパー選択は既存の `core/registry.py` の規則を維持する。デコレーターやモジュール走査で公開・型対応を追加しない。
- 複数形クラスの公開メソッドは通常の `def` で明示し、共通の引数検証・保持順実行・Undo処理へ委譲する。単数APIの自動全公開は行わず、既存の引数・戻り値・専用集約処理を維持する。
- `mlib/maths/` の値型は OpenMaya API 2.0 の型を継承する(Vector/Translation/Scale/Shear は `om2.MVector`、Quaternion は `MQuaternion`、EulerRotation は `MEulerRotation`、Matrix は `MMatrix`)。演算の意味は om2 に合わせ、値は可変・ハッシュ不可。Maya に依存しない純粋な値型へ戻さない(`easing` だけは標準 `math` のみ)。詳細は `mlib/maths/` の各公開APIのdocstringと `docs/mlib-api-design.md` を参照する。
- シーンを変更する処理は既存のUndo対応に従い、必要なら `mlib.decorator` を使う。
- HToolsの新規ツールはカテゴリ内の既存パターンと動的メニュー登録の条件に合わせる。
- UIはPySide6優先、PySide2フォールバックを維持し、対象MayaのQtで利用できるAPIだけを使う。
- 相対リソースパスは `__file__` を基準にする。ユーザー環境の `Maya.env`、認証情報、トークンを無断で変更・記録しない。
- Slackなど外部サービスへ実際に送信する処理は、明示的な依頼なしに実行しない。
- mlib内では独自のMayaプラグインを実装・同梱・自動ロードしない。`MPxCommand` / `MPxNode` / `MFnPlugin` による登録は、Undo対応やバージョン差の回避目的でも追加しない。既存の内部プラグインもこの方針の解消対象とし、残存している場合は未対応箇所を明記する。Maya標準コマンドと既存のUndo可能な処理を優先し、実現できない機能は制限・未対応として明示する。`mlib.common`による既存プラグインの状態照会・明示的なロード管理は、この禁止の対象に含めない。

## MayaとVS Codeの実行

- Mayaは `maya/maya_<version>_en.bat` から起動する。対象バージョンのインストールを確認する。
- VS Codeでは `MayaHToolsWorkspace.code-workspace` を開き、Maya GUIを起動してから保存済みPythonファイルを `Ctrl+Shift+B` で送信する。
- `mayapy.exe` は送信スクリプトを実行するだけで、対象コードは `localhost:7002` 経由で起動中のMaya GUI内に実行される。
- import済みモジュールは自動リロードされない。必要な場合は `mlib.reload()` を使用する。
- 送信の終了コードは、正常終了0、対象コードの例外1、接続・ファイル等の失敗2。タイムアウトしてもMaya側の処理がキャンセルされたとは限らない。

## 検証

- リポジトリに通常のpytest/CI工程があるとは仮定しない。対象ファイルの既存テストと実行方法を確認する。
- 数学型の変更は `maya/inhouse/mlib/__tests__/inMaya/unit/maths/test_init_valueTypes.py` をMaya経由で実行する。
- テストの置き場所と名前は `maya/inhouse/mlib/__tests__/README.md` の規則に従う(2026-11-13のユーザー指定): `noMaya/`(Maya不要)・`inMaya/unit/<ソースのパッケージ名>/`(mlib直下は `root`)・`inMaya/integration/`(フォルダーなし、名前の先頭に観点)。名前は `test_<対象>[_<話題>].py` で各部分 lowerCamelCase、対象はソースのファイル名のまま、GUIが要るものは話題 `gui`。mlrig(`__tests__/inMaya/`)・mlib_bifrost(`__tests__/inMaya/`)・`tests/mlib_integration/inMaya/`・`tools/tests/{noMaya,inMaya}/` も同じ軸と規則(2026-11-14)。全体がMaya前提の3つは `noMaya/` を作らない。調査用の使い捨てスクリプトはリポジトリに入れない。
- Maya依存コードは通常のPython環境でimportできると仮定せず、必要なら構文チェックとMaya内実行を分けて報告する。
- UI・起動処理の変更では、対象Mayaでの起動、メニュー表示、操作結果を確認する。
- 静的解析(Pylance/pyright)の設定はリポジトリ直下の `pyrightconfig.json`。`maya.cmds` 等の補完は `python tools/setup_maya_typings.py` で `typings/maya/`(Git対象外)へ型スタブを配置して有効にする。スタブ起因の指摘は警告扱いで、エラーは実際の誤り。詳細は `docs/vscode.md`。
- 静的解析には通常の明示importを公開と補完の共通入口として使う。`common` だけ遅延公開用の `_exports` と `if TYPE_CHECKING:` を両方更新する。`inMaya/unit/root/test_init_typing.py` と `maya/inhouse/mlib/_tools/check_mlib_exports.py` で不一致を検査する。
- 変更後は可能な限り対象を絞った検証を先に行い、実行できなかった検証項目と理由を明記する。

## Gitと外部依存

- 作業開始時に `git status --short` で既存の変更を確認する。
- `maya/external/` はsubmoduleであるため、変更が必要な場合は対象submoduleのガイドと状態を確認し、親リポジトリの参照更新と区別する。
- `git reset --hard`、`git checkout --`、コミット、ブランチ作成は明示的に依頼された場合だけ行う。
- `.maya-output/` の実行結果は生成物であり、コミット対象にしない。

## リグ検証の共通ワークフロー

リグの動作・計算を検証してユーザーへ見せる場合は、Codex・Claude Code・GitHub Copilot共通で、次の順序を標準とする。詳細と既存ツールの使い方は `docs/verification-videos.md` を参照する。

1. **検証リグを作成する**: 専用のMaya GUIと検証シーンを使い、期待する挙動が伝わる最小構成を作る。入力と補正後を色分けし、カメラを固定する。境界に達する動き・境界を超える入力・安全範囲への復帰を含める。作業中のユーザーシーンを破棄しない。
2. **計算式と数値を文字で表示する**: MayaのHUD等、録画対象のmodelPanelに映る表示を使う。式、変数の意味、単位、角度の基準、固定値、各フレームの入力値と実際のDG出力を表示する。度とラジアンを区別し、見やすい順序・文字サイズ・配置にする。固定の値は固定と明記し、実際に変化する値を毎フレーム更新する。
3. **動画を撮影して検証する**: `tools/verification_video.py` の `recordVideo()` を基本に、実際のMaya表示を録画する。動画と診断JSONを `.maya-output/verification/<実行ID>/` に保存する。数値判定と、完成MP4の実フレームで文字の可読性・数値の変化・動作を確認する。判定用の計算はリグ本体への追加と区別する。失敗は失敗として報告する。
4. **Google Driveへアップロードする**: 接続済みのDrive機能で、確認したMP4を `Maya検証動画` 内の対象フォルダへ保存する。新規動画を「リンクを知っている全員・閲覧者」に設定し、既存の別ファイルの権限は変えない。メタデータでサイズ・閲覧URL・共有権限を読み戻し、`attachDrive()` でローカル結果に登録する。
5. **閲覧リンクを報告する**: Driveが返したURL、動画内の色・数値の意味、検証結果と制限を簡潔に伝える。再生処理中ならその状態を伝え、iPad実機で未確認なら確認済みとしない。

このワークフローはユーザーが希望する通常のリグ検証成果物の流れとして扱い、毎回録画・Drive保存を提案だけで終えない。ユーザーがローカルのみ等を指定した場合はその指示を優先する。Drive接続や共有操作が使えない場合もローカル録画・検証まで進め、未完了の工程と理由を報告する。認証トークンをコード・ログへ保存せず、コネクター認証をスクリプトへ流用しない。動画・画像連番はGitやGitHub Pagesへ登録せず、Sphinx掲載やコミット・プッシュは別の依頼として扱う。

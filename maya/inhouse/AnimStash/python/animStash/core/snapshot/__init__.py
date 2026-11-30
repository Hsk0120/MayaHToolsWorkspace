"""複数のノードのポーズ・アニメーションを、JSONへ保存・復元する。

``PoseSnapshot`` はキーを打てるアトリビュートの値、``AnimationSnapshot`` は入力が時間のアニメカーブとアニメーションレイヤーを扱う。
流れは ``capture`` → ``save``/``load`` → ``validate``/``apply``。ファイルの形式名は ``mlib.pose``・``mlib.animation`` (以前のファイルを読めるように保つ)。
ノードの参照と名前の対応づけは ``mlib.json`` の ``NodeRef``・``PlugRef``・``NameMapping`` を使う。
"""

from .animation import AnimationSnapshot
from .base import Report, Snapshot
from .pose import PoseBlend, PoseSnapshot

__all__ = ["AnimationSnapshot", "PoseBlend", "PoseSnapshot", "Report", "Snapshot"]

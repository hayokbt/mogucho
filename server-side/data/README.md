# サーバー実行データ（C）

`server-side/`で`uv run --locked python scripts/init_db.py`を実行すると、`food_master.db`へ9テーブルを新規生成します。必要なCSVを`seed/`に置けば同一トランザクションで読み込みます。既存DBは上書きせず、失敗時は今回生成したDBを削除します。

このフォルダには食品成分表等の取込元も置けます。README以外はGit対象外です。初期seedは空なので、DBを生成しても食品・材料・価格・料理の実データは入りません。

healthの`database_ready`はスキーマの準備状態です。DBがない/不整合ならfalse、version 1・識別子・9テーブル・列定義・FKが揃えばtrueです。業務マスターの充足やモデルとのID照合は後続タスクで検証します。

利用者プロフィール・食事画像・履歴は保存しません。生成・接続の詳細は[サーバーREADME](../README.md)、出典・版・正誤表の状況は[出典台帳](../../docs/data-sources.md)へ。

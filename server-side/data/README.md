# サーバー実行データ（C）

`server-side/`で`uv run --locked python scripts/init_db.py`を実行すると、`food_master.db`へ9テーブルを新規生成します。必要なCSVを`seed/`に置けば同一トランザクションで読み込みます。既存DBは上書きせず、失敗時は今回生成したDBを削除します。

README以外はGit対象外です。`download_material_sources.py`が`sources/`へ公式資料6ファイルを取得し、`import_foods.py`・`import_materials.py`が既存DBへ食品・55材料・価格を取り込みます。DB初期化だけでは実データを入れません。C03〜C05の確認に作った`material-review.db`も共有物には含めず、他の環境では取得/取込を再実行します。

食品・材料取込後、`uv run --locked python scripts/rebuild_recipes.py --require-complete`で標準料理11品を生成します。食品・単価の再取込で関連料理は無効になるため、再計算してから詳細APIで利用します。`recipe-review.db`等の確認DBもGit対象外です。料理定義は[seed/recipes](../seed/recipes/README.md)で共有します。

healthの`database_ready`はスキーマの準備状態です。DBがない/不整合ならfalse、version 1・識別子・9テーブル・列定義・FKが揃えばtrueです。モデル照合は`import_materials.py --labels ...`、食品・価格・加工経路の充足は同CLIの55件レポートで確認します。`ingredients`にはML55件と内部の`price:*`79件が入り、モデル対象は`is_model_supported=1`だけです。C06の16食品対応を追加すると食品対応は計61件、価格は119件です。未計算成分や未知の歩留まりは0円/比率1で埋めません。モデル読込はC07です。

利用者プロフィール・食事画像・履歴は保存しません。生成・接続は[サーバーREADME](../README.md)、今回の取得版・正誤表・価格条件は[材料の出典記録](../seed/materials/README.md)を参照してください。

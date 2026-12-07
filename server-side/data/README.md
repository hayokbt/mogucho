# サーバー実行データ（C）

生成先の基本案は`food_master.db`です。食品成分表のExcel等、取込元もここに置けます。このフォルダの中身はREADMEを除きGitに含めません。

今後、Cが`scripts/`と`app/database/schema.sql`を実装してマスターを生成します。現段階ではDBはなく、healthも`database_ready: false`を返します。

利用者プロフィール・食事画像・食事履歴はここに保存しません。出典・版・正誤表の適用状況は[出典台帳](../../docs/data-sources.md)に記録します。

# アプリアイコン「たまごと芽」

2026-12-19に利用者が選んだ画像をアプリアイコンへ採用しました。内蔵の画像生成ツールで作成した原画を、再生成・描き直し・画素変更なしで移動しています。

- 原画（1254 × 1254 PNG）: [ic_launcher_artwork.png](../../app/src/main/res/drawable-nodpi/ic_launcher_artwork.png)
- 生成時のプロンプト: [generation-prompt.txt](generation-prompt.txt)

Android 8以降は、ミント色の背景と原画を中央へ配置した前景を使うAdaptive Iconです。絵柄の外周が中央の安全領域へ収まるよう、原画を72/108の幅へ配置しています。通常・丸型とも同じ絵柄を使い、ランチャーのマスクへ追従します。テーマ用には、目と口を抜いた別の単色VectorDrawableを用意しています。

Android 7.xは`mipmap-anydpi`のBitmapDrawableで原画を表示します。旧Android標準アイコンの密度別WebPは削除しました。

通常ビルドの確認は`device-side/`で`./gradlew :app:assembleDebug :app:assembleRelease :app:lintDebug`を実行します。元の`output/imagegen/`は、採用画像とプロンプトの移動後に削除しています。

Debug・ReleaseビルドとLint（エラー0件）を確認しました。Pixel 5a（Android 14）へ通常Debug版を上書きインストールし、アプリ一覧で「たまごと芽」が切れずに表示されることを確認しています。

参照: [AndroidのAdaptive Icon仕様](https://developer.android.com/develop/ui/compose/system/icon_design_adaptive)。

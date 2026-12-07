# Git入門 — もぐちょで変更を共有する

[資料の目次](README.md) / [開発・受け渡し](development.md)

このガイドは、チームのGitHubリポジトリへ共同開発者として参加する人向けです。コマンドはWindowsのGit Bash、Linux、macOSのターミナルで使えます。`git`コマンドはプロジェクト全体を管理する`mogucho/`直下で実行してください。

例では共有先を`origin`、全員の変更を集めるブランチを`main`とします。リポジトリURLと実際の既定ブランチ名はチームで確認してください。

## 1. 最初に覚える言葉

| 言葉 | 意味 |
| --- | --- |
| Git | 自分のPCでファイルの変更履歴を記録する仕組み |
| GitHub | Gitの履歴をチームで共有するサービス |
| リポジトリ | プロジェクトのファイルと変更履歴のまとまり。今回は`mogucho` |
| clone | GitHubからファイルと履歴を自分のPCへ取得すること |
| ブランチ | 作業ごとに履歴を分ける場所。例: `a/profile-screen` |
| add（ステージ） | 次に記録する変更を選ぶこと |
| commit | 選んだ変更を自分のPCの履歴へ記録すること |
| push | 自分のPCのコミットをGitHubへ送ること |
| pull | 共有先の更新を取得し、今いるブランチへ取り込むこと |
| PR（プルリクエスト） | 作業ブランチの変更を`main`へ取り込んでもらうための提案 |
| merge | 別のブランチの履歴を取り込むこと |

基本の流れは「最新のmainを取得 → 作業ブランチを作る → 編集 → add → commit → push → PR」です。保存しただけではGitに記録されず、commitしただけではGitHubに送られません。

## 2. 初回だけの準備

Gitをインストールして、次を確認します。

```bash
git --version
git config --global user.name "自分の名前"
git config --global user.email "自分のメールアドレス"
```

名前とメールはコミットに記録されます。GitHubのメール非公開用アドレスを使う場合は、自分のGitHub設定に表示される値を使ってください。`--global`はこのPCの他のリポジトリにも適用されます。もぐちょだけに設定したい場合は、clone後に`mogucho/`内で`--global`を外して設定します。

チーム管理者からリポジトリURLと招待を受け取り、GitHubで招待を承認します。URLの例の`OWNER`は実際の所有者名に置き換えます。

**まだローカルにcloneしていない人だけ**、保存先の親フォルダから実行します。

```bash
git clone https://github.com/OWNER/mogucho.git
cd mogucho
git status
git remote -v
```

`origin`がチームのURLになっていることを確認します。認証が必要な場合はGitの認証ツールやブラウザの案内に従ってログインします。認証できない場合は、招待の承認・ログイン中のアカウント・書き込み権限を確認してください。

すでにclone済みなら、既存の`mogucho/`を開いて`git status`から始めます。ZIPダウンロードではGitの履歴を取得できないので、別の空き場所へcloneし、必要な編集だけを移します。既存の作業フォルダへcloneを重ねる必要はありません。

## 3. 作業を始めるたびに

まず`git status`で、前の作業が残っていないか確認します。変更が残っている場合は、その作業ブランチでcommitするか、まだ切り替えずに続きを進めてください。

変更がない状態で、最新の`main`から新しいブランチを作ります。

```bash
git switch main
git pull --ff-only origin main
git switch -c a/profile-screen
git branch --show-current
```

`a/profile-screen`は例です。Aなら`a/…`、Bなら`b/…`、Cなら`c/…`のように、小さな作業ごとに名前を付けます。`git branch --show-current`に自分の作業ブランチ名が出たら編集を始めます。同じ名前のブランチがすでにあれば、`-c`なしの`git switch a/profile-screen`で戻れます。

`--ff-only`は、ローカルと共有先の履歴が分岐しているときに自動で統合せず止まる指定です。失敗したらエラーを残し、後述の対処を確認してください。

## 4. 変更を記録する

例としてAの担当メモを編集した場合です。実際には自分が変更したファイルのパスを指定します。

```bash
git status
git diff
git add docs/owners/A-android.md
git diff --staged
git commit -m "docs: A担当の画面設計メモを更新"
git status
```

| コマンド | 見るもの |
| --- | --- |
| `git status` | 今のブランチ、変更・新規・ステージ済みファイル |
| `git diff` | まだaddしていない既存ファイルの変更 |
| `git add ファイルのパス` | 今回のcommitへ入れるファイルを選択 |
| `git diff --staged` | 次のcommitへ実際に入る変更 |
| `git commit -m "説明"` | 何を変えたか一言添えて記録 |

新規ファイルの内容はadd前の`git diff`には出ません。エディタで中身を確認するか、add後に`git diff --staged`で確認します。addした後に再編集した場合は、もう一度addすると最新の内容が選ばれます。[Git公式: 変更の記録](https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository)

複数ファイルなら、`git add`にパスを複数指定できます。まずは自分が変更したファイルだけを指定すると確認しやすくなります。

間違ってaddしたファイルは、次でステージから外せます。**ファイルの編集内容は残ります。**

```bash
git restore --staged docs/owners/A-android.md
```

`--staged`なしの`git restore`はファイルの未コミット変更を破棄する操作になるため、取り消したい対象を確認して使います。[Git公式: restore](https://git-scm.com/docs/git-restore)

## 5. GitHubへ送り、PRを作る

初めてその作業ブランチを送るとき:

```bash
git push -u origin a/profile-screen
```

GitHubで送ったブランチからPRを作ります。取り込み先（base）を`main`、変更元（compare）を自分の作業ブランチにして、タイトルと説明を書きます。

```text
変更内容: プロフィール画面の入力項目を追加
確認したこと: Androidビルド成功、エミュレーターで表示確認
相手に確認してほしいこと: Cが保存する項目と一致しているか
```

レビューで修正を頼まれたら、**同じ作業ブランチ**で編集→add→commit→`git push`を行います。そのPRへ更新が反映されます。確認後の取り込み（merge）はチームで決めた担当者が行います。[GitHub公式: PRの基本](https://docs.github.com/en/pull-requests/get-started/pull-request-quickstart)

PRが取り込まれたら、作業ファイルに変更がないことを確認し、次の作業を始めます。

```bash
git status
git switch main
git pull --ff-only origin main
git switch -c a/next-task
```

取り込み済みブランチの削除は急がなくて構いません。次の作業は最新の`main`から別のブランチを作ります。

## 6. 作業途中でmainの変更を取り込む

自分の変更を作業ブランチでcommitしてから実行します。`git branch --show-current`で**自分の作業ブランチにいること**を確認してください。

```bash
git branch --show-current
git fetch origin
git merge --no-edit origin/main
```

競合せず完了したら、必要なビルド・テストを確認して`git push`します。これは`main`の更新を自分のブランチへ取り込む操作です。自分の変更を共有の`main`へ反映するには、前述のPRを使います。

## 7. 競合（conflict）が出たら

同じ箇所を別々に編集すると、自動で統合できず止まることがあります。

1. `git status`で競合ファイルを確認する。
2. エディタで`<<<<<<<`・`=======`・`>>>>>>>`の間にある両方の変更を確認する。
3. 相手の意図を確認し、必要な内容を残して競合マーカーを取り除く。
4. ファイルを保存し、ビルド・テストなどで内容を確認する。
5. 解決したファイルをaddしてmergeを完了する。

```bash
git add 競合を解決したファイルのパス
git commit -m "merge: mainの変更を取り込み競合を解消"
git push
```

判断できないときは、ファイルとエラーをチームに共有してください。上のmergeをいったん中止して開始前へ戻す場合は`git merge --abort`を使います。merge前に自分の変更をcommitしておくと、戻る場所が明確になります。

## 8. よくあるつまずき

| 表示・状況 | 対処 |
| --- | --- |
| `not a git repository` | `mogucho/`にいるか確認する。ZIP取得やGit情報が使えない環境なら、Git管理できるclone先で作業する |
| `Author identity unknown` | 初回設定の名前・メールを設定してcommitし直す |
| `nothing to commit` | 記録する変更がない状態。保存・add・現在のブランチを確認する |
| ブランチ切替で変更が上書きされると言われる | 今のブランチで変更をcommitしてから切り替える |
| `non-fast-forward`などでpushできない | 自分のブランチにも共有先の更新がある可能性。force pushせず、ブランチ名とエラーを担当者に共有して取り込み方を確認する |
| `pull --ff-only`が失敗する | ローカルの履歴が分岐している可能性。`git status`と`git log --oneline --graph -10`で状況を確認し、チームへ相談する |
| 新しいファイルがstatusに出ない | `.gitignore`の対象か確認。例: `git check-ignore -v ファイルのパス` |

この実行環境ではプロジェクトのGitメタデータが利用できませんでした。プロジェクト自体へ`git init`・commit・pushは行っていません。この状態だけを理由に、既存リポジトリを初期化し直す必要はありません。GitHubリポジトリが未作成なら、管理者が初期公開とメンバー招待を済ませてから参加者がcloneします。

## 9. もぐちょで共有するファイル

ソース・`docs/`・Gradle Wrapper・依存設定と`uv.lock`・今後作る共有可能なDDL/seed/生成スクリプトを共有します。

`local.properties`、`.venv/`、ビルド出力、学習データ、重み、生成DB、個人の環境設定は`.gitignore`で除外しています。すでに追跡済みのファイルは除外設定を追加しただけでは追跡解除されないので、意図しないものがcommitに入っていたら担当者と確認してください。

作業フォルダと役割は[担当一覧](roles.md)、共有前の動作確認は[テスト記録](testing.md)を参照してください。

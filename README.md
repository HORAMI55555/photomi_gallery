# PHOTOMI GALLERY

日本語と英語の写真作品集。静的ファイルをGitHub Pagesの `main` ブランチ・`/docs` から配信します。

## Macで開く

- サイトを見るには `Open_Preview.command` を開きます。Python 3を使用します。
- 写真を編集するには `Open_Studio.command` を開きます。Python 3.12以降とPillowが必要です。初回のみ隣の `photomi_gallery-private/.venv` に依存関係をインストールします。
- 画像を選択し、日英のタイトル・説明・altとカテゴリーを入力して保存します。「公開用に含める」を選んだ作品を「公開用ファイルを生成」で `docs/` に書き出します。
- `Open_Studio.command` はGitHubへ送信しません。公開するタイミングで変更をcommit・pushします。

## 構成

| 場所 | 内容 |
| --- | --- |
| `docs/` | 生成済みの公開サイト。`ja/`・`en/` に個別HTML、`data/` にJSONとTableau用作品CSV、`media/` にWebP、`share/` に個別OGPを収録 |
| `site/assets/` | ブランド画像・フォント・CSS・JavaScriptの編集元 |
| `config/site.json` | 公開URL、専用GoatCounter、連絡先、SNS、姉妹サイトのリンク |
| `site/catalog/photos.json` | 公開作品の日英タイトル・説明・タグ・撮影情報。編集室で生成すると同期されます。別のMacでも公開版WebPを使って編集を引き継げます |
| `config/collections.json` | 写真集の条件・収録ID・表紙・日英文 |
| `config/taxonomy.json` | 国・地域、タグ、カテゴリーの辞書 |
| `studio/` | Mac上の編集サーバー、画像変換、静的ページ生成 |
| `../photomi_gallery-private/` | 下書き、編集用JSON、変換画像、バックアップ。リポジトリの外に自動作成 |

公開中のロサンゼルス作品は `site/catalog/photos.json` と `docs/media/` に収録しています。写真の差分を取り込んだMacでは、編集室を初めて開いたときに新しい作品IDをローカルの編集データに追加します。既存の下書きも編集できます。作品を編集・取り下げた際は、編集室の「公開用ファイルを生成」で公開カタログと日英ページを更新します。

`config/collections.json` の Los Angeles は国コード `US` と都市の英語名 `Los Angeles` が一致する作品を自動で収録します。仮展示は無効です。専用GoatCounterや問い合わせ先を設定したら、編集室で公開用ファイルを再生成します。

仮想環境を作成済みなら `../photomi_gallery-private/.venv/bin/python studio/build.py` でも生成できます。生成後は `git status --short` またはGitHub Desktopで差分を確認します。公開に使うのは `docs/` です。プロジェクト単位のGitHub Pages、独自ドメイン、静的ホスティングへ同じレイアウトで配置できます。

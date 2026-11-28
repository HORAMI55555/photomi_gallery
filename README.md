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
| `config/collections.json` | 写真集の条件・収録ID・表紙・日英文 |
| `config/taxonomy.json` | 国・地域、タグ、カテゴリーの辞書 |
| `studio/` | Mac上の編集サーバー、画像変換、静的ページ生成 |
| `../photomi_gallery-private/` | 下書き、編集用JSON、変換画像、バックアップ。リポジトリの外に自動作成 |

初回納品ZIPの `START_HERE.html` に公開・問い合わせ・GoatCounterの操作手順、`analytics.html` にイベント定義があります。プレビュー素材は納品フォルダの `preview_samples/` にあります。公開URLを設定して再生成すると仮展示は除外されます。公開データのみに戻す場合は `config/site.json` の `showPreviewSamples` を `false` にして生成してください。

仮想環境を作成済みなら `../photomi_gallery-private/.venv/bin/python studio/build.py` でも生成できます。生成後は `git status --short` またはGitHub Desktopで差分を確認します。公開に使うのは `docs/` です。プロジェクト単位のGitHub Pages、独自ドメイン、静的ホスティングへ同じレイアウトで配置できます。

# InfiniteTrain

VRChatのホームワールド「InfiniteTrain」のUnityプロジェクト。

## 設定資料の正本はNotion

コンセプト、エリアの仕様、モデル一覧、作業のチェックリストは、Notionの「VRChatホームワールド（巨大構造体・列車）設定資料集」が正本です。

https://app.notion.com/p/43e9044ad9ce818fa54dcaca33bca246

- 世界観、寸法、モデル、演出に関わる作業は、始める前にNotionを読む。
- このリポジトリの内容とNotionが食い違うときは、Notionを正とする。
- 設定を変えることが決まったら、Notionを更新する。リポジトリ内に設定資料の写しを作らない。

## モデルを変更したらGoogle Driveにもアップロードする

モデル（`.obj`、`.mtl`）やそのテクスチャを追加・変更したら、次のフォルダにアップロードします。

https://drive.google.com/drive/folders/1riDrFkoh47Q4UYZBMD317Ysr4n6atd-Q

- ZIPなどに圧縮せず、ファイルのままアップロードする。
- `Assets/InfiniteTrain/` 以下のフォルダ構造（`Models/TrackModules/`、`Textures/` など）をそのまま保つ。
- Unityの `.meta` ファイルは含めない。

モデルを変更したら `python tools/check_models.py` を実行する。向き、材質、電車との接触、つなぎ目を検査する。問題が出たら直す。

## 変更はmainに直接pushする

- 原則としてPRは不要。変更は `main` に直接pushする。Unityでの確認は、手元のPCで取り込んでから行う。
- PRを作るのは、頼まれたときだけ。ドラフトPRは禁止で、最初から通常のPR（レビュー可能な状態）で作る。

## Codex Cloud・Claudeのクラウド環境で作業するとき

UnityとVRChat SDKがない環境で扱えるのは、U#のコード、OBJ・MTL・テクスチャの作成と検査、Notionの設定資料まで。

- モデル検査にはPythonの標準ライブラリだけを使う。リポジトリのルートで `python3 tools/check_models.py` を実行する。セットアップの成功条件にはしない。
- コンパイル、見た目、動作は確認できない。確認していないことを、報告に書く。
- `.unity`、`.asset`、`.mat`、`.prefab` を手で編集しない。必要な変更は、Unityでの手順として書き残す。
- 新しいファイルの `.meta` を手で作らない。手元のUnityが作ったものをコミットする。既存のファイルを移動・削除するときは、`.meta` も一緒に動かす。
- 新しいU#スクリプトには、手元のUnityでU#のProgram Assetを作る必要がある。
- NotionやGoogle Driveに接続できないときは、推測で進めず、残った作業を報告する。

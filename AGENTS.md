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
- `Assets/InfiniteTrain/` 以下のフォルダ構造（`Models/Modules/`、`Textures/` など）をそのまま保つ。
- Unityの `.meta` ファイルは含めない。

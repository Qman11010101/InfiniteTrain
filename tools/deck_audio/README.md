# 3号車デッキの音響試聴

Unity 2022.3.22f1 とプロジェクトの VRChat Worlds SDK を使用する。音源と試聴シーンはローカル専用。元音源のある Sonniss GDC 2019 フォルダを指定し、リポジトリ直下で Python 3、NumPy、SciPy、FFmpeg を使って生成する。

```powershell
python tools/deck_audio/render.py "D:/sound_material/gdc2019-sonniss"
```

本編の `Assets/Scenes/InfiniteTrain.unity` では、再生開始時とビルド時に `Train/Car3/Deck Audio` 以下の各 AudioSource と同名の WAV を割り当てる。編集時の AudioClip 欄は空でよい。本編では3号車の後方へ移動すると音が聞こえる。

OA の遠い設備音は `Open.wav`、OAH の低いうねりと金属音は `OpenHanging.wav` に収録する。両方とも31秒のステレオループで、上の生成コマンドに `--abyss-only` を付けるとこの2本だけを更新する。

Unity の「InfiniteTrain → Build local deck audio scenes」で `Assets/DeckAudioLocal` の試聴シーン3本を再生成する。同名の試聴シーンは上書きされる。元の走行テストと本編シーンは保存しない。

- StOaRideTest は床下走行で ST と OA を往復する。
- StOahRideTest は ST 内で床下と屋根の走行音を切り替える。
- StMtRideTest は ST、MT、ST、MTH、ST の順に通る。

ClientSim の開始位置は3号車のデッキ中央。音量は Train/Car3/Deck Audio の Volume で調節する。デッキ中央から頭部まで8 m以内は等音量、14 mで消音する。通常速度120 km/hでの試聴用で、停止・変速に合わせた音程制御は含まない。

Unity のバッチ実行で `-executeMethod DeckAudioBuilder.Verify` を指定すると、試聴シーンを再生成し、保存後の参照と各区間の音量を検査する。

## 1号車の乗務員扉の開閉音

`DoorOpen.wav`（レバーとラッチが外れる音）と `DoorClose.wav`（扉が枠に当たり、ラッチが掛かる音）を作る。

```powershell
python tools/deck_audio/door.py "D:/sound_material/gdc2019-sonniss"
```

割り当ては上と同じで、`Train/Car1/Crew Doors` 以下の同名の AudioSource に、再生開始時とビルド時に入る。

# guitar_lab(版 202612271450)

キー・スケール・コード進行を、指板の図と音で確かめるアプリ。タブは 指板・コード・曲 の3つ。

- 指板: キーとスケールの音を指板に出して練習する
- コード: キーを選んでダイアトニックコード(番号・役割・構成音)を確かめる。「コード進行集」はキーに合わせてコードが変わり、自分の進行を足す・直す・消すことができる。1コードの長さは 1・2・4・8拍
- 曲: 最初は「譜面作成」と「譜面確認」の2つ。作成 = 取り込み・小節の編集(音・長さ・ここで止める・コード名・小節の足し引き)・部分の合体。確認 = 曲を選んで鳴らし、指板・五度圏・コード進行(指板のすぐ下)を出し分けて見る
- 指板の丸を押すと、音名・度数・弦とフレットの吹き出しが出る
- 同じ弦で次の音が鳴るまで、音は約1小節伸びる。長さの付いた音はその長さ。質問文の返事に長さ・休符があれば取り込む(例 `5:3(8)` `r(4)`)
- 同じ曲の同じ小節は、新しい方が出る。上書きされた1つ前の版には「直前の版に戻す」で戻れる

- 公開ページ: https://gitwallaby.github.io/guitar_lab/
- Android アプリ: Actions の「APKを作る」→ Run workflow。固定の鍵(Secrets の GL_KEYSTORE_B64 / GL_KEYSTORE_PASSWORD)があると Releases に付く。パッケージ名 com.gitwallaby.guitarlab
- 中身は index.html の1枚(外部の部品なし)。`/* ===== part:名前 ===== */` の見出しで部品に分けてある
  - 画面を持たない: Theory(音)・Chord(コード1つ)・Harmony(キーの中での番号・働き・使える音)・Guitar(弦の高さ・弾く位置・押さえ方)・TabReader(譜面の読み取り)・KeyFinder(キー候補と理由)・Progressions(コード進行集)・ProgText(進行を番号やコード名の文字と行き来)・Motion(前のコードからの動き・進行の判定・聞こえ方)・ChordFinder(音からコードをさがす)・Song(1曲の分析・部分をつなぐ)・Score(小節の中身を直す)・Rhythm(長さの付いた小節の鳴らす順)・Played(弾いている音の度数)・Tension(コードに無い音の読み)・Points(読みどころ)・Store(端末内の gl_data_v1・gl_songs_v1・gl_progs_v1(自分の進行)。曲は最大200件。部分は name・from・to、取り込んだ日時 t を持ち、直した小節は edits・直した日時は at・足し引きした小節の並びは seq)・State
  - 音: Sound(弦の音を計算で作る)・Player(順に鳴らす・一時停止・前後への移動)・Jam(鳴らしながら指板に出す)
  - 共通の道具: Theme・Ui・Btn(ボタンは全部ここで作る)・Seg・Tunings・Clip
  - 画面: Fretboard・Stage(上の指板・出し分け・吹き出し)・Transport(下の大きなボタンと速さ)・ScaleView・ChordView・SongView・Strip(直している小節の図)・EditView(小節の編集)・Circle(五度圏の図)・ChordCard(コードの札)・CircleDesk(上の欄の五度圏)・SettingsView・Nav
- 色・文字の大きさ(3段)・余白(3段)・角の丸みは `<style>` の先頭の変数で決める
- 試験: `CHROME=/usr/bin/google-chrome python3 test/check.py [前の版のindex.html]`(部分ごとに3つずつ同時に回る。`PART=名前` で1つだけ)
- 直した小節の形: `edits = {小節の名札(0からの番号。足した小節は "n…"): [{n:[[弦,フレット]…], c:コード名, u:1(コード名を直した), o:元のコード名, h:ここで止めるまでの長さ, r:1(休符), when:小節の頭からの時刻, len:長さ}]}`。4分音符=48。when と len が無い小節は等間隔で鳴る
- 版を上げるときは index.html(2か所)・sw.js・manifest.webmanifest・README.md の番号をまとめて直す
- 著作権のある譜面・画像はここに置かない

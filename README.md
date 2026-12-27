# guitar_lab(版 202612271122)

キー・スケール・コード進行を、指板の図と音で確かめるアプリ。tab 譜を貼ると、キー・小節ごとのコード・進行の名前・読みどころが出る。弾いている弦とフレットを、コード内とスケール内の度数で見られる。曲は2通りで鳴らせる(「通して鳴らす」=譜面の音を書いた順に、「コード進行を鳴らす」=各小節の押さえ方のまま全部の弦を一度に)。コードを鳴らしている間は、どの画面でも五度圏にコードと前からの動き・聞こえ方が出る(止めると元の表示)。動きは直前の2コードまで見て判定し、Ⅱ→Ⅴ→Ⅰ・マイナーⅡ→Ⅴ→Ⅰ・平行調のⅡ→Ⅴ→Ⅰ は3つまとめて示す。コードに無い音は add9・経過音・テンションなどの読みも出す。キーの外のコードはセカンダリードミナント・借用和音・裏コード・経過ディミニッシュ・別の役割に分けて示す。譜面は「曲の名前・小節の範囲」で部分ごとに保存し、まとめて1曲にできる。五度圏は、キーの中の7つのコードを役割の3色(Ⅰ・Ⅲ・Ⅵ=安定、Ⅱ・Ⅳ=浮遊、Ⅴ・Ⅶ=緊張)に分ける。続けて鳴らす間は一時停止・再開・戻す・進めるができる。曲の小節を押すと、そのコードの札(名前・役割・度数・構成音・前後の動き)が五度圏と並んで出て、「編集」から音・長さ・タイミング・休符を直せる。

- 公開ページ: https://gitwallaby.github.io/guitar_lab/
- Android アプリ: Actions の「APKを作る」→ Run workflow。固定の鍵(Secrets の GL_KEYSTORE_B64 / GL_KEYSTORE_PASSWORD)があると Releases に付く。パッケージ名 com.gitwallaby.guitarlab
- 中身は index.html の1枚(外部の部品なし)。`/* ===== part:名前 ===== */` の見出しで部品に分けてある
  - 画面を持たない: Theory(音)・Chord(コード1つ)・Harmony(キーの中での番号・働き・使える音)・Guitar(弦の高さ・弾く位置・押さえ方)・TabReader(譜面の読み取り)・KeyFinder(キー候補と理由)・Progressions(よくある進行)・Motion(前のコードからの動き・進行の判定・聞こえ方)・ChordFinder(音からコードをさがす)・Song(1曲の分析・部分をつなぐ)・Score(小節の中身を直す)・Rhythm(長さの付いた小節の鳴らす順)・Played(弾いている音の度数)・Tension(コードに無い音の読み)・Points(読みどころ)・Store(端末内の gl_data_v1 と gl_songs_v1(曲は最大200件。部分は name・from・to、直した小節は edits を持つ))・State
  - 音: Sound(弦の音を計算で作る)・Player(順に鳴らす・一時停止・前後への移動)・Jam(鳴らしながら指板に出す)
  - 共通の道具: Theme・Ui・Btn(ボタンは全部ここで作る)・Seg・Tunings・Clip
  - 画面: Fretboard・Stage(上の指板)・Transport(下の大きなボタンと速さ)・ScaleView・ChordView・SongView・Strip(直している小節の図)・EditView(小節の編集)・Circle(五度圏の図)・ChordCard(コードの札)・CircleDesk(上の欄の五度圏)・TheoryView・SettingsView・Nav
- 色・文字の大きさ(3段)・余白(3段)・角の丸みは `<style>` の先頭の変数で決める
- 試験: `CHROME=/usr/bin/google-chrome python3 test/check.py [前の版のindex.html]`(部分ごとに3つずつ同時に回る。`PART=名前` で1つだけ)
- 直した小節の形: `edits = {小節の番号(0から): [{n:[[弦,フレット]…], c:コード名, r:1(休符), when:小節の頭からの時刻, len:長さ}]}`。4分音符=48。when と len が無い小節は等間隔で鳴る
- 版を上げるときは index.html(2か所)・sw.js・manifest.webmanifest・README.md の番号をまとめて直す
- 著作権のある譜面・画像はここに置かない

# guitar_lab(版 202612251323)

キーとスケールを選ぶと、指板の上に音名・度数・役割が光り、そのキーのダイアトニックコードが出るアプリ。

- 公開ページ: https://gitwallaby.github.io/guitar_lab/ (Settings → Pages で main / (root) を選ぶと開ける)
- Android アプリ: Actions の「APKを作る」→ Run workflow。固定の鍵(Secrets の GL_KEYSTORE_B64 / GL_KEYSTORE_PASSWORD)があると Releases に付く。パッケージ名 com.gitwallaby.guitarlab
- 中身は index.html の1枚(外部の部品なし)。`/* ===== part:名前 ===== */` の見出しで部品に分けてある
  - 画面を持たない: Theory(音の計算)・KeyFinder(貼った番号からキー候補)・Store(端末内のキー gl_data_v1)・State(いま選んでいるもの)
  - 共通の道具: Ui・Btn(ボタンは全部ここで作る)・Seg(選ぶボタンの並び)・Tunings(調弦の一覧)・Clip(コピー)
  - 画面: Fretboard(指板の図)・BoardView・ScaleView・ChordView・MainView・SettingsView・FindView・Nav(画面の切り替え)
- 色と見た目は `<style>` にだけ書く(指板の図も class で指定)
- 版を上げるときは index.html・sw.js・manifest.webmanifest・README.md の番号をまとめて直す
- 著作権のある譜面・画像はここに置かない

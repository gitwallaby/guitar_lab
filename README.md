# guitar_lab(版 202612250204)

キーとスケールを選ぶと、指板の上に音名・度数・役割が光り、そのキーのダイアトニックコードが出るアプリ。

- 公開ページ: https://gitwallaby.github.io/guitar_lab/ (Settings → Pages で main / (root) を選ぶと開ける)
- Android アプリ: Actions の「APKを作る」→ Run workflow。固定の鍵(Secrets の GL_KEYSTORE_B64 / GL_KEYSTORE_PASSWORD)があると Releases に付く。パッケージ名 com.gitwallaby.guitarlab
- 中身は index.html の1枚(外部の部品なし)。音の計算=Theory、設定の保存=Store(端末内のキー gl_data_v1)、ボタンの並び=Seg、指板の図=Fretboard
- 版を上げるときは index.html・sw.js・manifest.webmanifest・README.md の番号をまとめて直す
- 著作権のある譜面・画像はここに置かない

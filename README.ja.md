# SHISAKU

[English](README.md) · [レビューの全文](examples/reading/out/report.md) · [採点の内訳](examples/reading/ballots.json)

**5分経ったら、読みかけのページも「読了」にしていい？**

あと2段落を残してタイマーが鳴る。前のページには戻れるのに、読了の記録は取り消せない。読書アプリを題材にした[作例](examples/reading/out/report.md)では、5分の合図は残し、「読み続ける」「読了にして進む」を読者が選び、後から取り消せるようにする案が出ました。

「タイマーが測ったのは何か」「中断した読者には何ができるか」。SHISAKUでは、哲学者や表現者の著作を手がかりに、一つの画面を違う問いから検討します。

## 一人が欠席していたら、判断は変わる？

```sh
python3 -B skills/shisaku/scripts/shisaku.py stress examples/reading/ballots.json
```

Python 3.10以上でリポジトリ直下から試せます。作例ではどちらの評者が欠けても過半数に届きません。最も意見が割れたのは一貫性で、15点中0点と4点。あと2段落で読書を中断してもらい、アプリの記録と本人が記録されたと思う内容を比べてみてください。

自分の採点票を渡すと、`without` で選出人数と重大な指摘を保ったまま有効票を一つずつ保留します。過半数が欠ければ点数は null です。目標判定は丸め前の中央値を使います。`widest` は未評価を除き、点差を各軸の満点で割って比べます。もともと過半数がなければ両方とも空になります。ファイルは書き換えず、正式な採点には全票を残します。

### 全員が満点を付けても、誰も評価していない観点がある

作例の `coverage_gaps` では独創性が0人、幸福が1人。2人の評者がいても、独創性についてはまだ比較対象すらありません。次に「普通のしおりで再開する場合と比べて、何が新しいか」を試せます。

`assessed` は有効票のうち、その観点に点を付けた人数です。0点も数え、未評価は除きます。`needed` は元の評者数の過半数に届くまでの不足人数。変更前後の比較では、新しい出力先を指定して `python3 -B skills/shisaku/scripts/shisaku.py report new.json --before old.json --out results` を実行します。生成された `results/report.json` の `paired_gaps` で、同じ評者が両案で採点した観点の不足を確認できます。有効票そのものが過半数に届かなければ null、全観点に過半数の採点があれば空の配列です。採点の範囲から意見の一致は推測できません。点数と目標判定は変わりません。

## 導入

スキルとサブエージェントを使える環境で、次のコマンドを実行します。

```sh
npx skills add nomuman/shisaku --skill shisaku
```

手動で配置する場合は [skills/shisaku](skills/shisaku) をフォルダごとコピーします。

| 環境 | 呼び出し例 |
| --- | --- |
| Codex CLI・IDE | `$shisaku review --quick この画面を初めて使う人の視点でレビューして` |
| Claude Code | `/shisaku invent --pick kukai,sato 楽譜を使わずにリズムを教える方法を考えて` |
| OpenCode | `@shisaku compare 2つの初回登録フローを比較して` |

エージェントが独立したレビューと原典確認を担当し、Python 3.10以上の標準ライブラリで集計とレポート作成を行います。補助スクリプトは外部通信を行いません。AIサービスの通信・費用は利用環境によります。

## できること

- `review` は対象を変更せず、根拠、対立点、改善案、検証方法を示します。
- `invent` は独立した着想と思想を組み合わせた案を作り、別の評者が検討します。
- `compare` は同じ評者が確認できた共通項目で比較します。
- `improve` は明示した範囲で変更し、別の担当が評価します。目標は90点、上限は3回です。重大な問題が残れば目標達成としません。

Quickは3人、標準は5人、Deepは14人。議論は順に0回、1回、2回です。人数制限がある環境では分割実行を記録します。単一の文脈で役を分けた場合は参考扱いです。

## 結果の読み方

共通7項目は100点満点です。判断材料のない項目を分母から外し、確認できた配点が70％未満なら参考点とします。独立して原典確認を通過した有効採点が選出人数の過半数に達した場合に、その中央値を総合点にします。各評者の固有の評価は別に示します。

Aは本人の記述、Bは間接資料、Cは研究者の解釈、Dは現代への応用です。製品への提案はSHISAKUが作った仮説です。

## 作例を再生する

```sh
mkdir -p out
folder=$(mktemp -d out/reading.XXXXXX) &&
  python3 -B skills/shisaku/scripts/shisaku.py report examples/reading/ballots.json --out "$folder" &&
  printf '%s\n' "$folder/report.html"
```

表示されたパスのHTMLか、手元の[作例](examples/reading/out/report.html)を開きます。英語の作例は「Reviewers」で指摘へ、「Evidence and scores」で出典と採点の内訳へ進みます。表の並び替えは評者の切り替え順にも反映されます。印刷には全員分の根拠が入ります。

計算結果は毎回 `out/` の別フォルダに保存します。[検証記録](docs/validation.md)には、実行済みの点検と今後の検証を分けて記載しています。700問は用意した問題の数です。

[出典と利用条件](docs/sources.md) · [評者の追加](skills/shisaku/references/contributing.md) · [MITライセンス](LICENSE)

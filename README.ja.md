# SHISAKU

[English](README.md) · [レビューの全文](examples/reading/out/report.md) · [採点の内訳](examples/reading/ballots.json)

**5分経ったら、読みかけのページも「読了」にしていい？**

あと2段落を残してタイマーが鳴る。前のページには戻れるのに、読了の記録は取り消せない。読書アプリを題材にした[作例](examples/reading/out/report.md)では、5分の合図は残し、「読み続ける」「読了にして進む」を読者が選び、後から取り消せるようにする案が出ました。

「タイマーが測ったのは何か」「中断した読者には何ができるか」。SHISAKUでは、哲学者や表現者の著作を手がかりに、一つの画面を違う問いから検討します。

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

最後に表示されたパスのHTMLを開きます。手元の[作例](examples/reading/out/report.html)をそのまま開いても読めます。英語の作例では「Next steps」で検証の手順へ、「Reviewers」で指摘と出典へ移ります。表を並べ替えると「Next reviewer」もその順に切り替わります。印刷には全員分が入ります。

計算結果は毎回 `out/` の別フォルダに保存します。[検証記録](docs/validation.md)には、実行済みの点検と今後の検証を分けて記載しています。700問は用意した問題の数です。

[出典と利用条件](docs/sources.md) · [評者の追加](skills/shisaku/references/contributing.md) · [MITライセンス](LICENSE)

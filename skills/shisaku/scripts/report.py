"""Build a self-contained, printable SHISAKU report from a scored review."""
from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from html import escape
from math import cos, pi, sin
from pathlib import Path
from string import Template
from urllib.parse import urlsplit


def _text(value) -> str:
    return escape(str(value), quote=True)


def _number(value) -> str:
    return "—" if value is None else _text(f"{value:.1f}".removesuffix(".0"))


def coverage_notice(data: dict, paired=False) -> str:
    gaps = data.get("paired_gaps" if paired else "coverage_gaps")
    if not gaps:
        return ""
    counts = " · ".join(f"{g['axis']} {g['assessed']}/{data['pool']}" for g in gaps)
    if data["lang"] == "ja":
        scope = "両案の共通項目" if paired else "今回の採点"
        return f"{scope}で有効な評価が過半数に届かなかった観点　{counts}。この観点で判断する前に、根拠を確かめてください。"
    scope = "on both versions" if paired else "in this review"
    return f"No majority of valid marks {scope} for {counts}. Check the evidence before relying on these criteria."


def comparison_notice(data: dict) -> str:
    if not data["comparison"] or data["comparison"][0]["score"] is not None:
        return ""
    total = data["pool"]
    matched = len(data["pairs"])
    needed = total // 2 + 1
    if data["lang"] == "ja":
        return (f"比較は保留です。両案で採点が有効で、共通する評価項目が配点の70%以上ある評者は"
                f"{total}人中{matched}人です。比較には{needed}人以上必要です。")
    return (f"Comparison held. {matched} of {total} reviewer{'s' if total != 1 else ''} "
            f"gave valid scores on both versions with at least 70% of the weight in common. "
            f"At least {needed} must qualify.")


def _citation(source: dict) -> str:
    """Untrusted links become plain text unless they are absolute web URLs."""
    title = _text(source["work"])
    url = source["url"] or ""
    try:
        parts = urlsplit(url)
        if (parts.scheme in {"https", "http"} and parts.hostname
                and parts.username is None and parts.port != 0 and "\\" not in url
                and url.isprintable() and not any(c.isspace() for c in url)):
            title = f'<a href="{_text(url)}" target="_blank" rel="noopener noreferrer">{title} →</a>'
    except ValueError:
        pass  # Malformed netloc or port.
    locator = " · ".join(_text(source[k]) for k in ("edition", "locator") if source.get(k))
    return f'<strong>{title}</strong><p class="muted">{locator}</p><p>{_text(source["note"])}</p>'


def _radar(scores: list, weights: list) -> str:
    # The accompanying numbered list gives the exact values in reading order.
    def xy(i, ratio):
        angle = i * 2 * pi / len(weights)
        return (f"{130 + 99 * ratio * sin(angle):.2f}", f"{130 - 99 * ratio * cos(angle):.2f}")

    def ring(ratio):
        return " ".join(",".join(xy(i, ratio)) for i in range(len(weights)))

    svg = ['<svg class="radar" viewBox="0 0 260 260" aria-hidden="true">']
    for level in (1, .75, .5, .25):
        svg.append(f'<polygon class="grid" points="{ring(level)}"/>')
    for i in range(len(weights)):
        x, y = xy(i, 1)
        tx, ty = xy(i, 1.19)
        svg.append(f'<path class="grid" d="M130 130 L{x} {y}"/>'
                   f'<text x="{tx}" y="{ty}" dy=".35em">{i + 1}</text>')

    points = [xy(i, n / weights[i]) if n is not None else None for i, n in enumerate(scores)]
    if all(points):
        shape = " ".join(",".join(pt) for pt in points)
        svg.append(f'<polygon class="shape" points="{shape}"/>')
    else:
        # Leave gaps at unassessed axes. Closing the shape implies a score.
        for i, pt in enumerate(points):
            previous = points[i - 1]
            if previous and pt:
                svg.append(f'<path class="segment" d="M{" ".join(previous)} L{" ".join(pt)}"/>')
    for pt in points:
        if pt:
            svg.append(f'<circle cx="{pt[0]}" cy="{pt[1]}" r="4"/>')
    return "".join(svg) + "</svg>"


def render_html(data: dict) -> str:
    """Return standalone HTML. All calculations and verdicts come from the review."""
    ja = data["lang"] == "ja"

    def tr(en, jp):
        return jp if ja else en

    labels = {
        "review": "レビュー", "invent": "発明", "improve": "改善", "compare": "比較",
        "custom": "カスタム", "standard": "標準", "quick": "クイック", "deep": "詳細",
        "parallel": "並列実行", "batched": "分割実行", "sequential": "逐次実行",
        "simulation": "シミュレーション", "valid": "有効", "reference": "参考点", "held": "採点保留",
    }

    def label(key):
        return _text(labels.get(key, key) if ja else key.capitalize())

    def status(review):
        return f'<span class="status {_text(review["status"])}">{label(review["status"])}</span>'

    def metric(title, value):
        return f'<div><dt>{title}</dt><dd>{value}</dd></div>'

    def section(title, body, kind=""):
        attrs = f' id="{kind}" class="{kind}" tabindex="-1"' if kind else ""
        return f'<section{attrs}><h2>{title}</h2>{body}</section>' if body else ""

    def listing(key, title, kind=""):
        items = "".join(f"<li>{_text(s)}</li>" for s in data[key])
        return section(title, f"<ul>{items}</ul>", kind) if items else ""

    def note(title, value, heading="h4"):
        return f'<div><{heading}>{title}</{heading}><p>{_text(value)}</p></div>' if value else ""

    def heading(title, sort_key, desc=False):
        sort = ' aria-sort="descending"' if desc else ""
        return (f'<th scope="col"{sort}><button data-sort="{sort_key}" disabled>'
                f'{title}<span aria-hidden="true"></span></button></th>')

    reviews = sorted(data["reviews"], key=lambda r: (
        ("valid", "reference", "held").index(r["status"]), -(r["score"] or 0)))
    valid = data["valid"]
    reference = sum(r["status"] == "reference" for r in reviews)
    held = sum(r["status"] == "held" for r in reviews)
    missing = data["pool"] - len(reviews)
    counts = metric(tr("Valid reviews", "有効な採点"), f'{_number(valid)} / {_number(data["pool"])}')
    if reference:
        counts += metric(label("reference"), reference)
    if held:
        counts += metric(label("held"), held)
    if missing:
        counts += metric(tr("Missing", "未提出"), missing)
    if data.get("rounds"):
        counts += metric(tr("Initial median", "初回の中央値"), _number(data.get("initial_score")))
    if data.get("spread") is not None:
        counts += metric(tr("Score spread", "最高点と最低点の差"), _number(data["spread"]))
    overall = label("held")
    if data["score"] is not None:
        overall = f'{_number(data["score"])} <small>/ 100</small>'
    group = " · ".join(label(data[key]) for key in ("operation", "mode", "execution"))
    if data.get("rounds"):
        group += tr(" · Discussion rounds ", " · 議論の回数 ") + _number(data["rounds"])
    notices = []
    if data["score"] is None:
        notices.append(tr("A majority of the panel must have valid scores for an overall score.",
                          "有効な共通点数が選出した評者の過半数に届かないため、総合点は保留です。"))
    if coverage_notice(data):
        notices.append(_text(coverage_notice(data)))
    if data["execution"] == "simulation":
        notices.append(tr("Simulated reviews yield reference scores only.",
                          "シミュレーションの点数は参考点として扱います。"))
    if data.get("missing"):
        notices.append(tr("Missing reviews · ", "未提出 · ") + ", ".join(map(_text, data["missing"])))
    title = _text(data["title"])
    common = tr("Common score", "共通点数")
    personal = tr("Personal score", "評者別点数")
    coverage = tr("Coverage", "評価範囲")
    unavailable = tr("Unassessed", "評価不能")
    rows, panels = [], []
    rank = 0
    for i, review in enumerate(reviews):
        score = review["score"]
        if i == 0 or score != reviews[i-1]["score"]:
            rank = i + 1
        place = f"{rank:02}" if review["status"] == "valid" else "—"
        name = _text(review["name"])
        active = ' aria-current="true"' if i == 0 else ""
        rows.append(f'''<tr data-score="{_number(score)}" data-coverage="{_number(review["coverage"])}"
                data-status="{_text(review["status"])}">
            <td>{place}</td><th scope="row"><a href="#review-{i}"{active}>{name}</a></th>
            <td><strong>{_number(score)}</strong></td>
            <td>{_number(review["coverage"])}%</td><td>{status(review)}</td></tr>''')

        axes = []
        # The JSON may retain unverified raw points for audit. A held
        # review must not display those points as an assessed result.
        scores = review["scores"] if review["status"] != "held" else [None] * len(data["axes"])
        for axis, weight, points in zip(data["axes"], data["weights"], scores):
            value = (f'<b>{_number(points)}</b> / {_number(weight)}'
                     if points is not None else f'<small>{unavailable}</small>')
            axes.append(f'<li><span>{_text(axis)}</span><span>{value}</span></li>')
        radar = _radar(scores, data["weights"])
        personal_value = _number(review["personal"])
        if review["personal"] is not None and review["personal_coverage"] < 70:
            personal_value += ' · ' + label("reference")
        details = metric(common, _number(score)) + metric(personal, personal_value)
        if data.get("rounds"):
            details = metric(tr("Initial", "初回"), _number(review["initial_score"])) + details
        if review.get("personal_coverage") is not None and review["personal"] is not None:
            details += metric(tr("Personal coverage", "評者別の評価範囲"),
                              _number(review["personal_coverage"]) + "%")
        personal_list = ''
        if review['status'] != 'held' and review.get('personal_rubric'):
            body = ''.join(f'<li>{_text(c["criterion"])} · <b>{_number(x)} / {c["max"]}</b></li>'
                           for c,x in zip(review['personal_rubric'],review['personal_scores']))
            personal_list = f'<div><h4>{personal}</h4><ol>{body}</ol></div>'
        evidence = note(tr("Observation", "対象の観察"), review["evidence"])
        reason = note(tr("Reasoning", "判断の理由"), review["reason"])
        change = note(tr("Reassessment", "再採点の理由"), review["change"])
        check = note(tr("Source check", "原典検証"), review["verification"])
        source = review["source"]
        kind = _text(source["kind"])
        panels.append(f'''<article id="review-{i}" class="panel" tabindex="-1" aria-labelledby="name-{i}">
            <div class="panel-head">
              <h3 id="name-{i}">{name}</h3>{status(review)}<dl>{details}</dl>
            </div>
            <div class="reading">
              <h4>D · {tr("Application", "現代への応用")}</h4>
              <p class="finding">{_text(review["finding"])}</p>
            </div>
            <details open>
              <summary>{tr("Evidence and scores", "根拠と採点の内訳")}</summary>
              <div class="evidence">{evidence}{reason}{change}{personal_list}</div>
              <div class="source"><h4>{kind} · {tr("Source", "出典")}</h4>{_citation(source)}{check}</div>
              <figure>{radar}<ol class="axes">{"".join(axes)}</ol>
                <figcaption>{tr("Each axis shows points earned as a share of its maximum. Gaps mark unassessed criteria.",
                                "各軸は配点に対する得点の割合です。空白は評価不能です。")}</figcaption>
              </figure>
            </details>
        </article>''')

    comparisons = "".join(
        f'<li><h3>{_text(c["title"])}</h3><b>{_number(c["score"]) if c["score"] is not None else label("held")}</b>'
        f'<p>{_text(c["notes"])}</p></li>' for c in data["comparison"])
    versions = f'<ol class="versions">{comparisons}</ol>' if comparisons else ""
    notice = comparison_notice(data) or coverage_notice(data, paired=True)
    if notice:
        versions = f'<div><p>{_text(notice)}</p>{versions}</div>'
    comparison = section(tr("Paired comparison", "変更前後・案の比較"), versions)
    impact_titles = tr(("Ease for people", "Ease for AI", "Capacity", "Agency"),
                       ("人間の使いやすさ", "AIの処理しやすさ", "能力の拡張", "本人の判断機会"))
    impact = "".join(note(k, v or tr("Unknown", "未確認"), "h3") for k, v in zip(impact_titles, data["impact"]))
    next_title = tr("Next steps", "次に試すこと")
    actions = ""
    if data["actions"]:
        first, *rest = data["actions"]
        steps = f"<ol><li>{_text(first)}</li></ol>"
        if rest:
            caption = tr(f"More steps ({len(rest)})", f"残りの手順（{len(rest)}件）")
            items = "".join(f"<li>{_text(item)}</li>" for item in rest)
            steps += f'<details open><summary>{caption}</summary><ol start="2">{items}</ol></details>'
        actions = section(next_title, f"<div>{steps}</div>", "actions")
    reviewer_title = tr("Reviewers", "評者と根拠")
    brief_title = tr("Review brief", "レビュー対象")
    discussion = "".join((
        listing("agreements", tr("Agreement", "合意点")),
        listing("tensions", tr("Points of tension", "対立点")),
        listing("minority", tr("Minority views", "少数意見")),
    ))
    notes = comparison
    if discussion:
        title_discussion = tr("Discussion", "評者ごとの意見の違い")
        notes += f'<details open><summary>{title_discussion}</summary>{discussion}</details>'
    if impact:
        title_impact = tr("Human and AI impact", "人間とAIへの影響")
        notes += (f'<details open><summary>{title_impact}</summary>'
                  f'<div class="impact">{impact}</div></details>')
    skill = Path(__file__).resolve().parents[1]
    template = (skill / "references" / "report.html").read_text(encoding="utf-8")
    # Keep the exported HTML portable, including when opened directly via file://.
    font = (skill / "assets" / "LINESeedJP-Regular.woff2").read_bytes()
    license_text = (skill / "LINE-Seed-JP-OFL.txt").read_text(encoding="utf-8")
    script = template.split("<script>", 1)[1].split("</script>", 1)[0]
    digest = b64encode(sha256(script.encode("utf-8")).digest()).decode("ascii")
    return Template(template).substitute(
        font_data=b64encode(font).decode("ascii"), font_license=license_text,
        lang=tr("en", "ja"), digest=digest, title=title, group=group,
        subject=_text(data["subject"]), summary=_text(data["summary"]),
        actions=actions, next_link=f'<a id="steps-link" href="#actions">{next_title}</a>' if actions else "",
        brief_title=brief_title, contents=tr("In this report", "レポート内の移動"),
        notices="".join(f'<p class="notice">{msg}</p>' for msg in notices),
        print_label=tr("Print", "印刷"), overall=overall, counts=counts,
        overall_label=tr("Median common score", "総合点 · 共通点数の中央値"),
        critical=listing("critical", tr("Critical issues", "重大な問題"), "critical"),
        reviews_label=reviewer_title,
        guidance=tr("Only valid common scores count toward rank.", "順位は有効な共通点数の順です。"),
        prev_label=tr("Previous reviewer", "前の評者"), next_label=tr("Next reviewer", "次の評者"),
        list_label=tr("List", "一覧へ"),
        reviewer=tr("Reviewer", "評者"), score_header=heading(common, "score", True),
        coverage_header=heading(coverage, "coverage"), status=tr("Status", "判定"),
        rows="".join(rows), panels="".join(panels), notes=notes,
        disclaimer=tr("AI wrote these reviews using the cited works. The authors did not participate.",
                      "AIが原典をもとに作成しました。著者本人は参加していません。"),
    )

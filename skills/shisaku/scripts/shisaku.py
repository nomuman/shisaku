#!/usr/bin/env python3
"""Offline helpers. The host agent handles dispatch, judgement and source reading."""
import argparse
import html
import os
import re
import sqlite3
import sys
from pathlib import Path

from catalog import CORE, NAMES, dump, load, require, roster, rows, search, validate
from report import comparison_notice, coverage_notice, render_html
from scoring import MODES, OPS, aggregate, compare, draft, stress


def md(s):
    return re.sub(r'([\\\\\[\]*_`!|#>~])', r'\\\1',html.escape(str(s))).replace('\n',' ')


def markdown(data):
    ja=data['lang']=='ja'
    def t(en,jp):
        return jp if ja else en
    def num(n):
        return '—' if n is None else f'{n:.1f}'.removesuffix('.0')
    def add(items):
        lines.extend(['- '+md(x) for x in items])
    grade = f"{num(data['score'])} / 100" if data['score'] is not None else t('Held', '保留')
    count = f"{data['valid']}/{data['pool']} " + t('valid', '有効')
    lines = ['# SHISAKU · ' + md(data['title']), '', md(data['summary']), '',
             f"**{t('Overall', '総合点')} {grade}** · {count}"]
    if data['execution'] == 'simulation':
        lines.extend(['', t('Simulated scores are for reference only.', 'シミュレーションの点数は参考点です。')])
    elif data['score'] is None:
        lines.extend(['', t('An overall score requires valid scores from a majority of reviewers.',
                            '選出した評者の過半数から有効な採点を得られなかったため、総合点を保留しました。')])

    if coverage_notice(data):
        lines.extend(["", md(coverage_notice(data))])
    if data['missing']:
        lines.extend(['', t('Missing — ', '未提出 — ') + ', '.join(data['missing'])])
    for k,h in [('critical',t('Critical','重大な問題')),('actions',t('Next steps','次に試すこと')),
                ('agreements',t('Where reviewers agree','合意点')),('tensions',t('Where reviewers differ','対立点')),
                ('minority',t('Minority views','少数意見'))]:
        if data[k]:
            lines.extend(['','## '+h,''])
            add(data[k])
    lines.extend(['','## '+t('Human and AI impact','人間とAIへの影響'),''])
    add([f'{k} — {v}' for k,v in zip(t(['Human ease','AI ease','Capacity','Agency'],
        ['人間の使いやすさ','AIの処理しやすさ','能力の拡張','判断の機会']),data['impact'])])
    if data['comparison']:
        lines.extend(['','## '+t('Paired comparison','共通項目による比較'),''])
        notice = comparison_notice(data) or coverage_notice(data, paired=True)
        if notice:
            lines.extend([notice, ''])
        for version in data['comparison']:
            score = version['score']
            grade = f'{num(score)} / 100' if score is not None else t('Held', '保留')
            add([f"{version['title']} · {grade} · {version['notes']}"])
    headers = t(['Reviewer', 'Common', 'Coverage', 'Personal', 'Status'],
                ['評者', '共通点数', '評価範囲', '固有点数', '状態'])
    if data['rounds']:
        headers.insert(1, t('Initial', '初回'))
    lines.extend(['', '## ' + t('Reviewer scores', '評者ごとの採点'), '',
                  '| ' + ' | '.join(headers) + ' |', '|---|' + '---:|' * (len(headers) - 2) + '---|'])

    ranked=sorted(data['reviews'],key=lambda r:(r['status']!='valid',-(r['score'] or 0)))
    for r in ranked:
        personal=num(r['personal'])
        if r['personal'] is not None and r['personal_coverage']<70:
            personal+=t(' (reference)','（参考）')
        state={'valid':'有効','held':'保留','reference':'参考'}[r['status']] if ja else r['status']
        cells = [md(r['name']), num(r['score']), f"{r['coverage']}%", personal, state]
        if data['rounds']:
            cells.insert(1, num(r['initial_score']))
        lines.append('| ' + ' | '.join(cells) + ' |')

    for r in ranked:
        s=r['source']
        lines+=['','### '+md(r['name']),'','**'+md(r['finding'])+'**','',
                md(r['evidence']),'','D · '+md(r['reason']),'',
                ' · '.join(f'{a} {num(v)}/{m}' for a,v,m in zip(data['axes'],r['scores'],data['weights'])) if r['status']!='held' else '—',
                '',f"{s['kind']} · [{md(s['work'])}](<{s['url']}>) · {md(s['edition'])} · {md(s['locator'])}",
                '',md(r['verification'])]
        if r['status']!='held':
            lines+=['',t('Personal criteria','固有の評価基準')+f" · {r['personal_coverage']}%",'']
            add([f"{c['criterion']} · {num(v)} / {c['max']}" for c,v in zip(r['personal_rubric'],r['personal_scores'])])
        if r['change']:
            lines+=['',md(r['change'])]
    method = " · ".join(data[k] for k in ("operation", "mode", "execution"))
    if data["rounds"]:
        method += t(" · Discussion rounds ", " · 議論の回数 ") + num(data["rounds"])
    lines.extend(["", "## " + t("What was reviewed", "レビュー対象"), "", md(data["subject"]), "", method])
    return "\n".join(lines)+"\n"


def write_reports(data, out):
    pages={'report.json':dump(data)+'\n','report.md':markdown(data),'report.html':render_html(data)}
    out=Path(out)
    out.mkdir(mode=0o700,parents=True,exist_ok=True)
    for name in pages:
        if os.path.lexists(out / name):
            raise ValueError(f"{name} already exists. Choose a fresh directory with --out.")
    for name,body in pages.items():
        with open(out/name,'x',encoding='utf-8',opener=lambda path,flags:os.open(path,flags,0o600)) as f:
            f.write(body)
    return {k:data[k] for k in ('valid','pool','score','missing','target_met')}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    h=p.add_subparsers(dest='cmd',required=True)
    h.add_parser('list')
    v=h.add_parser('validate')
    v.add_argument('reviewers',nargs='*')
    q=h.add_parser('search')
    q.add_argument('query')
    q.add_argument('--who',choices=roster())
    q.add_argument('--texts',type=Path)
    d=h.add_parser('draft')
    d.add_argument('--pick',required=True,help='comma-separated panel IDs or all')
    d.add_argument('--lang',default='ja',choices=['en','ja'])
    d.add_argument('--mode',default='custom',choices=MODES)
    d.add_argument('--operation',default='review',choices=OPS)
    probe = h.add_parser('stress', help='Test missing votes, coverage gaps and the widest disagreement')
    probe.add_argument('ballots', help='Raw ballots from one review')
    r=h.add_parser('report')
    r.add_argument('ballots')
    r.add_argument('--before',help='Earlier raw ballots from the same panel')
    r.add_argument('--out',required=True,help='directory with no existing report files')
    e=h.add_parser('exam')
    e.add_argument('reviewer',choices=roster())
    e.add_argument('--key',action='store_true',help='Show grading guidance separately')
    args=p.parse_args()
    if args.cmd=='validate':
        return {x:validate(x) for x in args.reviewers or roster()}
    if args.cmd=='list':
        return {x:NAMES.get(x,(x,x)) for x in roster()}
    if args.cmd=='search':
        return search(args.query,args.who,args.texts)
    if args.cmd=='exam':
        return [{k:v for k,v in x.items() if args.key or k in ('id','prompt')}
                for x in rows(args.reviewer,'evals')]
    if args.cmd=='draft':
        panel=list(CORE) if args.pick=='all' and args.mode=='deep' else (roster() if args.pick=='all' else args.pick.split(','))
        return draft(panel,args.mode,args.lang,args.operation)
    if args.cmd == 'stress':
        return stress(load(args.ballots))
    result=aggregate(load(args.ballots))
    if args.before:
        result=compare(aggregate(load(args.before)),result)
    return write_reports(result,args.out)


if __name__=='__main__':
    try:
        print(dump(main()))
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as exc:
        sys.exit(f'SHISAKU · {exc}')

"""Contract and boundary checks, independent of network/model access."""
import json
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'shisaku'
if not SKILL.exists():
    import os
    SKILL = Path(os.environ['SHISAKU_SRC'])
sys.path.insert(0, str(SKILL/'scripts'))
from catalog import CORE, search, sources, roster, validate, rows, NAMES
from scoring import aggregate, compare, draft, points, WEIGHTS
from new_reviewer import scaffold
from shisaku import write_reports, markdown
from report import render_html


def example(n=3):
    ids = ['spinoza','kukai','sato','aristotle','socrates'][:n]
    a = draft(ids)
    a.update(summary='A < B',title='Review',subject='App',impact=['a','b','c','d'],execution='parallel')
    for i, r in enumerate(a['reviews']):
        r.update(source_id=next(iter(sources(r['id']))),checked=True,
                 verification='Synthetic fixture',evidence='Brief',reason='D',finding='Test',
                 worker=f'test-{i}',verifier='other',scores=WEIGHTS.copy())
    return a


class Data(unittest.TestCase):
    def test_self_contained_typeface(self):
        import base64
        page = render_html(aggregate(example()))
        self.assertIn("font-src data:;", page)
        self.assertIn('font-family:"LINE Seed JP"', page)
        data = page.split("data:font/woff2;base64,", 1)[1].split(")", 1)[0]
        self.assertTrue(base64.b64decode(data, validate=True) == (SKILL / "assets/LINESeedJP-Regular.woff2").read_bytes())
        self.assertIn("© LY Corporation", page)

    def test_published_reading_example(self):
        sample = ROOT / 'examples' / 'reading'
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'replay'
            subprocess.run([sys.executable, '-B', str(SKILL/'scripts/shisaku.py'),
                            'report', str(sample / 'ballots.json'), '--out', str(output)],
                           check=True, capture_output=True)
            for ext in ('md', 'html', 'json'):
                name = f'report.{ext}'
                with self.subTest(name=name):
                    self.assertEqual((sample / 'out' / name).read_text(encoding='utf-8'),
                                     (output / name).read_text(encoding='utf-8'))

    def test_occupied_output_leaves_all_files_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            reserved = output / "report.md"
            try:
                reserved.symlink_to("missing.md")
            except (NotImplementedError, OSError):
                self.skipTest("symlinks unavailable")
            sample = ROOT / "examples" / "reading" / "ballots.json"
            run = subprocess.run(
                [sys.executable, "-B", str(SKILL / "scripts/shisaku.py"),
                 "report", str(sample), "--out", str(output)],
                text=True, capture_output=True,
            )
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(list(output.iterdir()), [reserved])
            self.assertTrue(reserved.is_symlink())
            self.assertIn("--out", run.stderr)

    def test_commands(self):
        for args in (['list'],['draft','--pick','all','--mode','deep'],['exam','kukai'],
                     ['search','conatus','--who','spinoza']):
            data=json.loads(subprocess.check_output([sys.executable,'-B',str(SKILL/'scripts/shisaku.py')]+args))
            self.assertTrue(data)
            if args[0]=='exam':
                self.assertNotIn('expected',data[0])

    def test_pack(self):
        self.assertEqual(set(roster()),set(NAMES))
        self.assertGreaterEqual(sum(validate(w) for w in roster()),700)

    def test_template(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'new'
            scaffold('new',out)
            self.assertEqual(len(list(out.iterdir())),7)
            with self.assertRaises(FileExistsError):
                scaffold('new',out)

    def test_search(self):
        self.assertTrue(search('六塵','kukai'))
        self.assertTrue(search('CONATUS','spinoza'))
        with self.assertRaises(ValueError):
            search('x','../')

    def test_local_text(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)/'sato'
            root.mkdir()
            key=next(iter(sources('sato')))
            (root/(key+'.txt')).write_text('header\nOffLineTest',encoding='utf-8')
            self.assertEqual(search('offlinetest','sato',d)[0]['origin'],'local:2')

    def test_sato_weights(self):
        self.assertEqual([x['max'] for x in rows('sato','rubric')],[20,20,15,15,10,10,10])


class Scoring(unittest.TestCase):
    def test_median(self):
        d=example(2)
        d['reviews'][0]['scores']=[0]*7
        self.assertEqual(aggregate(d)['score'],50)

    def test_zero_not_missing(self):
        self.assertEqual(points([0]*7),(0,100))
        self.assertEqual(points([None]*7),(None,0))

    def test_missing_quorum(self):
        d=example(5)
        d['reviews']=d['reviews'][:2]
        out=aggregate(d)
        self.assertIsNone(out['score'])
        self.assertEqual(len(out['missing']),3)

    def test_threshold(self):
        d=example()
        d['reviews'][0]['scores']=[20,15,15,None,None,10,10]
        d['reviews'][1]['scores']=[20,None,None,None,None,None,None]
        out=aggregate(d)
        self.assertEqual(out['valid'],2)
        self.assertEqual(out['reviews'][1]['status'],'reference')

    def test_simulation(self):
        d=example()
        d['execution']='simulation'
        out=aggregate(d)
        self.assertIsNone(out['score'])
        self.assertFalse(out['target_met'])

    def test_no_source(self):
        d=example(2)
        d['reviews'][0]['checked']=False
        out=aggregate(d)
        self.assertIsNone(out['score'])
        self.assertIsNone(out['reviews'][0]['score'])
        self.assertEqual(out['reviews'][0]['status'],'held')

    def test_scholarship_alone(self):
        d=example(1)
        d['reviews'][0]['source_id']=next(key for key,s in sources('spinoza').items() if s['kind']=='C')
        self.assertIsNone(aggregate(d)['score'])

    def test_invalid_scores(self):
        for x in (-1,21,False,'1',float('nan'),float('inf')):
            with self.assertRaises(ValueError):
                points([x]+[0]*6)

    def test_agent_reuse(self):
        for k in ('worker','verifier'):
            d=example()
            d['reviews'][0][k]='test-1'
            with self.assertRaises(ValueError):
                aggregate(d)

    def test_critical(self):
        d=example()
        d['critical']=['Hidden disclosure']
        self.assertFalse(aggregate(d)['target_met'])

    def test_reassessment(self):
        d=example(1)
        r=d['reviews'][0]
        r['initial']=[0]*7
        d['rounds']=1
        with self.assertRaises(ValueError):
            aggregate(d)
        r['change']='Changed due to an objection'
        self.assertEqual(aggregate(d)['initial_score'],0)

    def test_bad_source(self):
        a=example()
        a['reviews'][0]['source_id']='made-up-source'
        with self.assertRaises(ValueError):
            aggregate(a)

    def test_duplicate_panel(self):
        with self.assertRaises(ValueError):
            draft(['sato','sato'])

    def test_modes(self):
        with self.assertRaises(ValueError):
            draft(['kukai','spinoza'],'standard')
        self.assertEqual(len(draft(list(CORE),'deep')['reviews']),14)

    def test_perfect_median_with_an_unseen_axis(self):
        from scoring import stress
        raw = example(5)
        raw["reviews"] = raw["reviews"][:4]
        raw["reviews"][-1]["checked"] = False
        for ballot in raw["reviews"][:3]:
            ballot["scores"][4] = None
        raw["reviews"][0]["scores"][1] = 0
        raw["reviews"][1]["scores"][1] = None
        out = aggregate(raw)
        self.assertEqual(out["score"], 100)
        self.assertTrue(out["target_met"])
        expected = [{"axis": "自律性・倫理", "assessed": 0, "needed": 3},
                    {"axis": "一貫性", "assessed": 2, "needed": 1}]
        self.assertEqual(out["coverage_gaps"], expected)
        self.assertEqual(stress(raw)["coverage_gaps"], expected)
        for render in (markdown, render_html):
            self.assertIn("自律性・倫理 0/5", render(out))
        raw["execution"] = "simulation"
        self.assertIsNone(stress(raw)["coverage_gaps"])

    def test_common_evidence_can_be_sparse_even_when_each_panel_covers_the_axis(self):
        a, b = example(), example()
        a["lang"] = b["lang"] = "en"
        a["reviews"][0]["scores"][2] = None
        b["reviews"][1]["scores"][2] = None
        result = compare(aggregate(a), aggregate(b))
        self.assertEqual(result["coverage_gaps"], [])
        self.assertEqual(result["paired_gaps"], [{"axis": "Usability", "assessed": 1, "needed": 1}])
        self.assertEqual(result["comparison"][1]["score"], 100)
        for render in (markdown, render_html):
            self.assertIn("Usability 1/3", render(result))
        for voter in a["reviews"]:
            voter["scores"][0] = None
            voter["scores"][1] = None
        self.assertIsNone(compare(aggregate(a), aggregate(b))["paired_gaps"])

    def test_paired_mask(self):
        a,b=example(),example()
        for x,y in zip(a['reviews'],b['reviews']):
            x['scores'][1]=None
            y['scores'][2]=None
            y['scores'][1]=0
        out=compare(aggregate(a),aggregate(b))
        self.assertEqual(out['comparison'][1]['score'],100)
        self.assertEqual(out['pairs'][0]['coverage'],70)

    def test_pair_below_threshold(self):
        a,b=example(),example()
        for x,y in zip(a['reviews'],b['reviews']):
            x['scores'][0]=None
            y['scores'][2]=None
        out=compare(aggregate(a),aggregate(b))
        self.assertIsNone(out['comparison'][1]['score'])
        self.assertFalse(out['target_met'])

    def test_low_standalone_score(self):
        a,b=example(),example()
        for x,y in zip(a['reviews'],b['reviews']):
            x['scores'][1]=None
            y['scores'][1]=0
        out=compare(aggregate(a),aggregate(b))
        self.assertEqual(out['comparison'][1]['score'],100)
        self.assertFalse(out['target_met'])

    def test_private_fields_stripped(self):
        a=example()
        a['reviews'][0]['private_id']='sensitive'
        self.assertNotIn('sensitive',json.dumps(aggregate(a)))
        self.assertNotIn('test-0',json.dumps(aggregate(a)))

    def test_disguised_worker(self):
        a=example()
        a['reviews'][0]['verifier']=' TEST-0 '
        with self.assertRaises(ValueError):
            aggregate(a)

    def test_same_panel_required(self):
        with self.assertRaises(ValueError):
            compare(aggregate(example()),aggregate(example(2)))


class Rendering(unittest.TestCase):
    def test_both_languages(self):
        for lang in ('ja','en'):
            a=example()
            a['lang']=lang
            a['title']='<script>alert(77)</script>'
            out=aggregate(a)
            self.assertNotIn(a['title'],render_html(out))
            self.assertNotIn(a['title'],markdown(out))
            self.assertIn('100',markdown(out))

    def test_report_navigation_matches_language(self):
        for lang, label in [('en', 'Next reviewer'), ('ja', '次の評者')]:
            ballot = example()
            ballot['lang'] = lang
            page = render_html(aggregate(ballot))
            self.assertIn(f'id="next-review">{label}</button>', page)
            self.assertIn('id="ranking" tabindex="-1"', page)
            self.assertIn('id="review-list"', page)

    def test_report_opens_with_the_decision_and_links_only_to_available_tests(self):
        ballot = example()
        ballot.update(summary="Keep the reminder", actions=["Track recovery"])
        out = aggregate(ballot)
        page = render_html(out)
        self.assertLess(page.index("Keep the reminder"), page.index('id="ranking"'))
        self.assertLess(page.index("Track recovery"), page.index('id="ranking"'))
        self.assertIn('href="#actions"', page)
        self.assertIn('id="actions"', page)
        self.assertIn('href="#brief"', page)
        self.assertLess(page.index('class="finding"'), page.index('<figure>'))
        self.assertLess(markdown(out).index("Keep the reminder"), markdown(out).index("App"))
        ballot["actions"] = []
        self.assertNotIn('href="#actions"', render_html(aggregate(ballot)))

    def test_next_steps_show_the_first_action_and_keep_the_order_of_the_rest(self):
        ballot = example()
        ballot["actions"] = ["Ask a reader", "Log the result", "Compare & report"]
        page = render_html(aggregate(ballot))
        steps = page.split('id="actions"', 1)[1].split("</section>", 1)[0]
        self.assertLess(steps.index("Ask a reader"), steps.index("<details"))
        self.assertIn('<ol start="2"><li>Log the result</li><li>Compare &amp; report</li></ol>', steps)
        ballot["actions"] = ["Test one change"]
        steps = render_html(aggregate(ballot)).split('id="actions"', 1)[1].split("</section>", 1)[0]
        self.assertNotIn("<details", steps)

    def test_report_keeps_the_finding_visible_before_the_supporting_detail(self):
        for lang, heading in [('en', 'Evidence and scores'), ('ja', '根拠と採点の内訳')]:
            ballot = example()
            ballot['lang'] = lang
            ballot['reviews'][0].update(finding='Visible finding', evidence='Observed behavior')
            page = render_html(aggregate(ballot))
            review = page.split("Visible finding", 1)[1].split("</article>", 1)[0]
            self.assertIn(f"<summary>{heading}</summary>", review)
            details = review.split("</summary>", 1)[1].split("</details>", 1)[0]
            self.assertIn("Observed behavior", details)
            self.assertIn('class="source"', details)
            self.assertIn('<figure>', details)
            self.assertIn('class="axes"', details)

    def test_simulated_review_labels_withheld_and_reference_scores(self):
        ballot = example()
        ballot["execution"] = "simulation"
        out = aggregate(ballot)
        self.assertNotIn("— / 100", markdown(out))
        self.assertIn("参考点", markdown(out))
        self.assertIn("採点保留", render_html(out))

    def test_comparison_explains_why_two_valid_totals_cannot_be_compared(self):
        for lang, reason in [('en', '1 of 3 reviewers'), ('ja', '3人中1人')]:
            before, after = example(), example()
            before['lang'] = after['lang'] = lang
            for old, new in zip(before['reviews'][1:], after['reviews'][1:]):
                old['scores'][0] = None
                new['scores'][2] = None
            result = compare(aggregate(before), aggregate(after))
            self.assertEqual(result['score'], 100)
            self.assertIsNone(result['comparison'][1]['score'])
            for page in (markdown(result), render_html(result)):
                self.assertNotIn('— / 100', page)
                self.assertIn(reason, page)
                self.assertIn('70%', page)
            comparable = compare(aggregate(before), aggregate(before))
            for page in (markdown(comparable), render_html(comparable)):
                self.assertNotIn(reason, page)

    def test_comparison_cli_writes_paired_gaps_to_report_json(self):
        before, after = example(), example()
        before["reviews"][0]["scores"][2] = None
        after["reviews"][1]["scores"][2] = None
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name, sample in (("old.json", before), ("new.json", after)):
                (root / name).write_text(json.dumps(sample), encoding="utf-8")
            subprocess.run([sys.executable, "-B", SKILL / "scripts/shisaku.py", "report",
                            "new.json", "--before", "old.json", "--out", "results"],
                           cwd=root, capture_output=True, check=True)
            result = json.loads((root / "results/report.json").read_text(encoding="utf-8"))
            self.assertEqual(result["coverage_gaps"], [])
            self.assertEqual(result["paired_gaps"], [{"axis": "使いやすさ", "assessed": 1, "needed": 1}])

    def test_files(self):
        with tempfile.TemporaryDirectory() as d:
            out=aggregate(example())
            write_reports(out,d)
            self.assertEqual(len(list(Path(d).iterdir())),3)
            self.assertEqual(json.loads((Path(d)/'report.json').read_text(encoding='utf-8')),out)
            with self.assertRaises(ValueError):
                write_reports(out,d)


class StressTest(unittest.TestCase):
    def test_stress_keeps_equal_relative_gaps_with_fractional_marks(self):
        from scoring import stress
        raw = example()
        for review in raw["reviews"]:
            review["scores"] = [1, 3, 0, 0, 0, 0, 0]
        raw["reviews"][1]["scores"][:2] = [1.2, 3.15]
        self.assertEqual([item["axis"] for item in stress(raw)["widest"]], ["本質的価値", "一貫性"])

    def test_stress_uses_the_original_quorum_and_critical_blockers(self):
        from scoring import stress
        raw = example()
        raw["reviews"][0]["scores"][0] = 0
        raw["reviews"][0]["scores"][1] = 0
        raw["summary"] = "private text"
        before = json.dumps(raw)
        check = stress(raw)
        self.assertTrue(check["target_met"])
        self.assertEqual([v["target_met"] for v in check["without"]], [True, False, False])
        self.assertEqual(check["widest"][0]["axis"], "本質的価値")
        self.assertEqual(len(check["widest"]), 2)
        self.assertNotIn("private text", json.dumps(check))
        self.assertEqual(json.dumps(raw), before)
        raw["critical"] = ["major issue"]
        self.assertFalse(any(v["target_met"] for v in stress(raw)["without"]))
        raw["reviews"][0]["checked"] = False
        check = stress(raw)
        self.assertEqual(check["valid"], 2)
        self.assertEqual(len(check["without"]), 2)
        self.assertTrue(all(v["score"] is None for v in check["without"]))
        self.assertEqual(check["widest"], [])

    def test_no_quorum_or_simulation_cannot_generate_a_result(self):
        from scoring import stress
        for mode in ("simulation", "parallel"):
            raw = example()
            raw["execution"] = mode
            raw["reviews"] = raw["reviews"][:1]
            check = stress(raw)
            self.assertIsNone(check["score"])
            self.assertEqual((check["without"], check["widest"]), ([], []))

    def test_unobserved_axes_are_not_zeros_and_90_is_not_rounded_up(self):
        from scoring import stress
        raw = example()
        raw["reviews"][0]["scores"][-1] = None
        for review in raw["reviews"][1:]:
            review["scores"][0] = 9.99999999
        check = stress(raw)
        self.assertEqual(check["widest"][0]["axis"], "本質的価値")
        self.assertFalse(check["target_met"])
        self.assertFalse(check["without"][0]["target_met"])

    def test_reading_example_is_an_offline_experiment(self):
        raw = ROOT / "examples" / "reading" / "ballots.json"
        data = json.loads(subprocess.check_output(
            [sys.executable, "-B", str(SKILL/"scripts/shisaku.py"), "stress", str(raw)]))
        self.assertFalse(data["target_met"])
        self.assertEqual(data["widest"][0]["axis"], "Coherence")
        self.assertEqual([v["score"] for v in data["without"]], [None, None])


if __name__=='__main__':
    unittest.main()

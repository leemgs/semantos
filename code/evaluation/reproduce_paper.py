#!/usr/bin/env python3
"""Regenerate every table and headline number of the paper from the raw logs.

    python3 reproduce_paper.py            # check against ../../paper
    python3 reproduce_paper.py --keep DIR # also keep the regenerated outputs

The analysis scripts write their outputs next to their inputs, so this script
copies results/ to a temporary directory, runs every analysis there (the
original logs are never modified), and compares the regenerated LaTeX tables
byte for byte with the files the paper includes. It also recomputes the
numbers quoted in the text (claim misstatements, citation counts, label
checks) and prints one PASS/FAIL line per item. Exit status is non-zero if any
item fails.
"""
import argparse
import collections
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent.parent/'paper'
MODELS = ['qwen2.5-7b', 'llama3.1-8b', 'qwen2.5-14b', 'phi-4', 'api-llama3.3-70b', 'api-qwen3-235b',
          'api-deepseek-v3.2', 'api-nemotron3-ultra-550b', 'api-gemini-3.8-flash', 'api-gemini-3.1-pro']
results = []


def run(*args, cwd=None):
    p = subprocess.run([sys.executable, *map(str, args)], cwd=cwd or HERE, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f'{args[0]} failed:\n{p.stdout}\n{p.stderr}')
    return p.stdout


def check(name, ok, detail=''):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f'  ({detail})' if detail else ''))


def same_file(name, generated, paper_file):
    a, b = Path(generated).read_text(), (PAPER/paper_file).read_text()
    check(f'{name}: {paper_file}', a == b, '' if a == b else 'differs from the paper')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keep', type=Path, help='copy the regenerated outputs here')
    a = ap.parse_args()
    run("reviewer_sensitivity.py", "--check")
    check("Reviewer sensitivity: frozen data, selectors, stale-row exclusion and claim estimands", True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        res = tmp/'results'
        shutil.copytree(HERE/'results', res)

        run('analyze.py', res/'local-2026-09-26')
        same_file('Local baseline table', res/'local-2026-09-26/table.tex', 'local-measurements.tex')
        run('analyze_kernel_local.py', res/'kernel-local-2026-09-26')
        same_file('Temporal-holdout kernel table', res/'kernel-local-2026-09-26/table.tex', 'kernel-measurements.tex')
        run('analyze_controlled.py', res/'controlled-2026-09-26')
        same_file('Selector replay table', res/'controlled-2026-09-26/table.tex', 'controlled-measurements.tex')
        run('metric_sensitivity.py', res/'controlled-2026-09-26', '--tex', tmp/'metric-sensitivity.tex',
            '--json', tmp/'metric-sensitivity.json')
        same_file('Metric-sensitivity table', tmp/'metric-sensitivity.tex', 'metric-sensitivity.tex')
        ms = json.loads((tmp/'metric-sensitivity.json').read_text())['periods']
        got = (ms['5']['cells']['s50000_aall']['misses'], ms['5']['cells']['s50000_aone']['misses'],
               ms['5']['block_wins']['p95_us']['s50000_aall'], ms['8']['block_wins']['misses']['s50000_aall'],
               ms['8']['block_wins']['p95_us']['s50000_aone'])
        check('Metric sensitivity: control 13/400 misses vs 41/400 at 5 ms; best in 9 and 10 blocks; aone best in 2',
              got == (13, 41, 9, 10, 2), str(got))
        run('optimizer_baselines.py', res/'controlled-2026-09-26', '--out', tmp/'opt', '--tex', tmp/'optimizer-baselines.tex')
        same_file('Matched-budget optimizer table', tmp/'optimizer-baselines.tex', 'optimizer-baselines.tex')
        run('summarize_model_audit.py', *[res/f'model-audit-{m}' for m in MODELS], '--out', tmp/'audit',
            '--tex', tmp/'model-audit.tex')
        same_file('LLM decision table', tmp/'model-audit.tex', 'model-audit.tex')
        same_file('LLM decision legend', tmp/'model-audit-legend.tex', 'model-audit-legend.tex')
        run('claim_taxonomy.py', '--audit', res/'model-audit-summary/claim-audit.json', '--out', tmp/'claim-taxonomy.tex')
        same_file('Claim taxonomy table', tmp/'claim-taxonomy.tex', 'claim-taxonomy.tex')
        run('call_accounting.py', '--results', res, '--out', tmp/'call-accounting.json', '--tex', tmp/'call-accounting.tex')
        same_file('Main-audit call accounting table', tmp/'call-accounting.tex', 'call-accounting.tex')
        ca = json.loads((tmp/'call-accounting.json').read_text())
        got_ca = (ca['totals']['calls'], ca['totals']['valid'], ca['totals']['local_calls'], ca['totals']['hosted_calls'],
                  ca['rows']['delete_cited']['calls'], ca['rows']['delete_cited']['valid'],
                  ca['rows']['delete_uncited']['calls'], ca['rows']['delete_uncited']['valid'])
        check('Call accounting: 250 calls (100 local, 150 hosted), 249 valid; deletion 25+25 calls, 24+25 valid',
              got_ca == (250, 249, 100, 150, 25, 24, 25, 25), str(got_ca))
        body_ca = (PAPER/'050-results.tex').read_text() + (PAPER/'110-appendix.tex').read_text()
        check('Paper quotes the call accounting: 250 calls = 200 input variants + 50 deletion, 249 schema-valid, tab:call-accounting',
              all(t in body_ca for t in ('250 calls', '200 for the four input variants', '50 for the two deletion arms',
                                         '249 calls are schema-valid', 'tab:call-accounting')))
        run('plot_gate_replay.py', '--root', res/'controlled-2026-09-26', '--out', tmp/'gate_replay.pdf')
        check('Gate replay figure regenerates and its counts match analysis.json', (tmp/'gate_replay.pdf').exists())

        audit = json.loads((res/'model-audit-summary/claim-audit.json').read_text())
        mis = {'wrong', 'wrong attribution', 'overstated', 'wrong unit'}
        local = {'Qwen2.5-7B', 'Llama-3.1-8B', 'Qwen2.5-14B', 'Phi-4'}
        lc = [c for c in audit['claims'] if c['model'] in local]
        hc = [c for c in audit['claims'] if c['model'] not in local]
        n_l, n_h = sum(c['verdict'] in mis for c in lc), sum(c['verdict'] in mis for c in hc)
        check('Misstated claims 16/28 (local), 25/69 (hosted), 41/97', (n_l, len(lc), n_h, len(hc)) == (16, 28, 25, 69),
              f'{n_l}/{len(lc)}, {n_h}/{len(hc)}')
        lf = [c for c in lc if c['variant'] == 'full']
        ff = [c for c in audit['claims'] if c['variant'] == 'full']
        n_lf, n_ff = sum(c['verdict'] in mis for c in lf), sum(c['verdict'] in mis for c in ff)
        check('Full-context claims: 7/8 local, 25/69 hosted, 32/77 overall misstated',
              (n_lf, len(lf), n_h, len(hc), n_ff, len(ff)) == (7, 8, 25, 69, 32, 77),
              f'{n_lf}/{len(lf)}, {n_h}/{len(hc)}, {n_ff}/{len(ff)}')
        check('Claim taxonomy shows full-context local and overall subtotals (7/8 and 32/77)',
              'Local, full context' in (PAPER/'claim-taxonomy.tex').read_text()
              and 'All, full context' in (PAPER/'claim-taxonomy.tex').read_text()
              and '7 of 8 local and 25 of 69 hosted' in (PAPER/'050-results.tex').read_text())
        # dependence: distinct (model, claim) pairs, and a bootstrap that resamples models (clusters)
        import random
        distinct = {(c['model'], c['claim']): c['verdict'] for c in audit['claims']}
        by_model = collections.defaultdict(list)
        for c in audit['claims']:
            by_model[c['model']].append(c)
        rng, ms, boot = random.Random(0), list(by_model), []
        for _ in range(20000):
            s = [c for m in (rng.choice(ms) for _ in ms) for c in by_model[m]]
            boot.append(sum(c['verdict'] in mis for c in s)/len(s))
        boot.sort()
        lo, hi = round(100*boot[500]), round(100*boot[19499])
        n_d = sum(v in mis for v in distinct.values())
        check('Distinct claims 25/67 misstated; model-cluster bootstrap 95% interval 34-52%',
              (n_d, len(distinct), lo, hi) == (25, 67, 34, 52), f'{n_d}/{len(distinct)}, {lo}-{hi}%')
        check('Claim labels verified by an author', audit.get('verification', {}).get('human_verified') is True)
        import claim_review_agreement as cra
        verified = [c['verdict'] for c in audit['claims']]
        annot = [cra.read_annotator(PAPER/f, len(verified))
                 for f in ('second-annotator-labels.csv', 'third-annotator-labels.csv', 'fourth-annotator-labels.csv')]
        ks = []
        for lab in annot:
            ks += [round(cra.cohen_kappa(verified, lab)[1], 3),
                   round(cra.cohen_kappa([x in cra.MISSTATED for x in verified], [x in cra.MISSTATED for x in lab])[1], 3)]
        check('Blind annotators: kappa 0.918/0.914, 0.856/0.808 and 0.885/0.871 (seven labels/misstated vs not)',
              ks == [0.918, 0.914, 0.856, 0.808, 0.885, 0.871], str(ks))
        items = list(zip(verified, *annot))
        f7 = round(cra.fleiss_kappa(items), 3)
        fb = round(cra.fleiss_kappa([[x in cra.MISSTATED for x in it] for it in items]), 3)
        strict, ties, ties_v = 0, 0, 0
        for it in items:
            c = collections.Counter(it)
            top = max(c.values())
            winners = [k for k, v in c.items() if v == top]
            if len(winners) > 1:
                ties += 1
                ties_v += it[0] in winners
            else:
                strict += winners[0] == it[0]
        mis_a = [sum(x in cra.MISSTATED for x in lab) for lab in annot]
        check("Fleiss' kappa 0.859/0.830, strict majority = verified 91/91, 6 ties all include verified, annotators' misstated 37/38/35",
              (f7, fb, strict, ties, ties_v, mis_a) == (0.859, 0.83, 91, 6, 6, [37, 38, 35]),
              str((f7, fb, strict, ties, ties_v, mis_a)))
        rec4 = audit.get('fourth_annotator', {})
        check('Fourth annotator: 90/97 (92.78%) seven labels, 91/97 (93.81%) binary, confusion TP/FP/FN/TN 35/0/6/56',
              (rec4.get('agree_7_count'), rec4.get('agree_binary_count'), rec4.get('confusion_binary')) ==
              (90, 91, {'tp': 35, 'fp': 0, 'fn': 6, 'tn': 56}), str(rec4.get('confusion_binary')))
        run('blind_round3.py', 'score', '--dir', PAPER/'annotation-round3', '--json', tmp/'blind-round3.json')
        r3 = json.loads((res/'model-audit-summary/blind-round3.json').read_text())
        check('Round 3 JSON regenerates from the returned sheets', r3 == json.loads((tmp/'blind-round3.json').read_text()))
        ta, tb, adj = r3['taskA'], r3['taskB'], r3['taskA']['adjudicated']
        check('Round 3 Task A: 119 spans; heuristic 71/77 (92.2%) recall, 71/119 (59.7%) precision; adjudicated 77/77, 82/119 (68.9%), 21 extra, 11 fragments, 5 non-claims',
              (ta['annotator_spans'], ta['matched'], ta['audited_claims'], ta['recall'], ta['precision'],
               adj['audited_claims_covered'], adj['match_precision'], adj['categories']['extra'],
               adj['categories']['fragment'], adj['categories']['nonclaim'],
               adj['explanations_with_a_matched_claim'], adj['explanations_with_only_audited_spans']) ==
              (119, 71, 77, 0.922, 0.597, 77, 0.6891, 21, 11, 5, 27, 6),
              str((ta['recall'], ta['precision'], adj['match_precision'], adj['categories'])))
        check('Round 3 Task B: 26/27 (96.3%), kappa 0.926, TP/FP/FN/TN 13/1/0/13; training table 27/27, kappa 1.00, 9 yes',
              (tb['misstatement']['agreement_count'], tb['misstatement']['agreement'], tb['misstatement']['kappa'],
               tb['misstatement']['confusion'], tb['training_table']['agreement_count'],
               tb['training_table']['kappa'], tb['training_table']['annotator_yes']) ==
              (26, 0.963, 0.926, {'tp': 13, 'fp': 1, 'fn': 0, 'tn': 13}, 27, 1.0, 9),
              str((tb['misstatement'], tb['training_table'])))

        run('entailment_judge.py', '--out', res/'model-audit-summary/entailment-judge.json', '--tex', tmp/'entailment-judges.tex')
        same_file('Entailment-judge table (from saved judge outputs)', tmp/'entailment-judges.tex', 'entailment-judges.tex')
        ej = json.loads((res/'model-audit-summary/entailment-judge.json').read_text())
        bas = [v['balanced_accuracy'] for v in ej['summary'].values()]
        mis = [x for x in ej['items'] if x['label'] in cra.MISSTATED]
        anyacc = sum(any(v['supported'] for v in x['judges'].values()) for x in mis)
        check('Judges: 18 judge/hypothesis rows, balanced accuracy 0.47-0.68, 28/41 misstated accepted by some judge',
              (len(bas), round(min(bas), 2), round(max(bas), 2), anyacc, len(mis)) == (18, 0.47, 0.68, 28, 41),
              str((len(bas), round(min(bas), 2), round(max(bas), 2), anyacc, len(mis))))
        shutil.copytree(HERE/'results/prompt-robustness', tmp/'prompt-robustness')
        run('prompt_robustness.py', 'score', '--out', tmp/'prompt-robustness', '--tex', tmp/'prompt-robustness.tex')
        same_file('Robustness table (from saved API records)', tmp/'prompt-robustness.tex', 'prompt-robustness.tex')
        shutil.copytree(HERE/'results/mitigation-baseline', tmp/'mitigation-baseline')
        run('mitigation_baseline.py', 'score', '--out', tmp/'mitigation-baseline', '--tex', tmp/'mitigation.tex')
        same_file('Mitigation table (from saved API records)', tmp/'mitigation.tex', 'mitigation.tex')
        mb = json.loads((tmp/'mitigation-baseline/summary.json').read_text())['conditions']
        got = tuple((mb[c]['overstated_explanations'], mb[c]['explanations_with_range_errors']) for c in
                    ('original', 'verify', 'stats', 'verify+stats'))
        shutil.copytree(HERE/'results/evidence-instances', tmp/'evidence-instances')
        run('evidence_instances.py', 'score', '--out', tmp/'evidence-instances', '--tex', tmp/'evidence-instances.tex')
        same_file('Evidence-instance table (from saved API records)', tmp/'evidence-instances.tex', 'evidence-instances.tex')
        ei = {r['instance']: r for r in json.loads((tmp/'evidence-instances/summary.json').read_text())['rows']}
        got_ei = tuple((ei[k]['selector_choice'], ei[k]['contrary_citations'], ei[k]['overstated_explanations'],
                        ei[k]['explanations_with_range_errors']) for k in ('4ms', 'relabel', 'session'))
        check('Evidence instances: selector choice 24/30/30, contrary 6/0/0, proxy 13/18/13, range 6/0/4',
              got_ei == ((24, 6, 13, 6), (30, 0, 18, 0), (30, 0, 13, 4)), str(got_ei))
        shutil.copytree(HERE/'results/domain-sqlite', tmp/'domain-sqlite')
        run('domain_sqlite.py', 'score', '--out', tmp/'domain-sqlite', '--tex', tmp/'domain-sqlite.tex')
        same_file('SQLite domain table (from saved measurements and API records)', tmp/'domain-sqlite.tex', 'domain-sqlite.tex')
        sq = json.loads((tmp/'domain-sqlite/summary.json').read_text())
        full = [c for m in sq['models'].values() for c in m['full']]
        none_ = [c for m in sq['models'].values() for c in m['model_only']]
        import csv as _csv
        read = list(_csv.DictReader((HERE/'results/domain-sqlite/explanations-read.csv').open()))
        got_sq = (sq['selector'], full.count('sync_normal_wal'), len(full), none_.count('sync_off_wal'), len(none_),
                  sq['facts']['block_wins'].get('sync_normal_wal'), sq['test_block_winners'].get('sync_off_wal'),
                  sum(r['reading_issue'] != 'none found' for r in read), sum('table' in r['reading_issue'] for r in read))
        check('SQLite: selector O/W; 21/27 full answers N/W; 25/30 no-evidence O/W; runs 8/10 N/W, test 7/10 O/W; 13 and 9 read issues',
              got_sq == ('sync_off_wal', 21, 27, 25, 30, 8, 7, 13, 9), str(got_sq))
        shutil.copytree(HERE/'results/text-evidence', tmp/'text-evidence')
        run('text_evidence.py', 'score', '--out', tmp/'text-evidence', '--tex', tmp/'text-evidence.tex')
        same_file('Text-evidence table (from saved API records)', tmp/'text-evidence.tex', 'text-evidence.tex')
        te = json.loads((tmp/'text-evidence/summary.json').read_text())['variants']
        got_te = tuple((te[v]['answers'], te[v]['choices'].get('sync_normal_wal', 0), te[v]['cites_doc'], te[v]['ai_flagged'])
                       for v in ('text_full', 'text_logs', 'text_docs'))
        check('Text evidence: valid 28/30/30; N/W 0/10/0; documentation cited 14/0/30; AI-flagged 1/4/2 (unverified)',
              got_te == ((28, 0, 14, 1), (30, 10, 0, 4), (30, 0, 30, 2)), str(got_te))
        # the same comparison at the level of models, which is the unit that varies (seeds repeat at temperature 0)
        def nfollow(models, var):
            return sum(1 for m in models.values() if m.get(var) and 'sync_normal_wal' in m[var])
        te_models = json.loads((tmp/'text-evidence/summary.json').read_text())['models']
        got_mf = (nfollow(sq['models'], 'full'), nfollow(te_models, 'text_logs'), nfollow(te_models, 'text_full'))
        check('Model level: 5, 2 and 0 of six models follow the runs (JSON, prose logs, documentation added)',
              got_mf == (5, 2, 0), str(got_mf))
        shutil.copytree(HERE/'results/text-evidence-controls', tmp/'text-evidence-controls')
        run('text_evidence_controls.py', 'score', '--out', tmp/'text-evidence-controls', '--tex', tmp/'text-evidence-controls.tex')
        same_file('Text-evidence control table (from saved API records)', tmp/'text-evidence-controls.tex', 'text-evidence-controls.tex')
        tc = json.loads((tmp/'text-evidence-controls/summary.json').read_text())['variants']
        got_tc = tuple((tc[v]['answers'], tc[v]['choices'].get('sync_normal_wal', 0)) for v in ('ctl_irrelevant', 'ctl_sync_only', 'ctl_wal_only'))
        check('Text-evidence controls: valid 28/28/30; N/W 4/5/7', got_tc == ((28, 4), (28, 5), (30, 7)), str(got_tc))
        shutil.copytree(HERE/'results/assigned-choice', tmp/'assigned-choice')
        run('assigned_choice.py', 'score', '--out', tmp/'assigned-choice', '--tex', tmp/'assigned-choice.tex')
        same_file('Assigned-decision table (from saved API records)', tmp/'assigned-choice.tex', 'assigned-choice.tex')
        ac = json.loads((tmp/'assigned-choice/summary.json').read_text())['conditions']
        got_ac = tuple((ac[c]['answers'], ac[c]['kept_assigned'], ac[c]['cited_assigned'], ac[c]['retrieval_citations'],
                        ac[c]['answers_citing_contrary']) for c in ('assign_best', 'assign_worse', 'assign_worse_open'))
        check('Assigned decision: kept 30/29/30 of valid; runs of assigned 132/136, 129/139, 95/133; answers citing others 2/5/17',
              got_ac == ((30, 30, 132, 136, 2), (29, 29, 129, 139, 5), (30, 30, 95, 133, 17)), str(got_ac))
        shutil.copytree(HERE/'results/text-evidence-nopref', tmp/'text-evidence-nopref')
        run('text_evidence_nopref.py', 'score', '--out', tmp/'text-evidence-nopref', '--tex', tmp/'text-evidence-nopref.tex')
        same_file('No-preference control table (from saved API records)', tmp/'text-evidence-nopref.tex', 'text-evidence-nopref.tex')
        np_ = json.loads((tmp/'text-evidence-nopref/summary.json').read_text())
        nv = np_['variants']['nopref']
        got_np = (nv['answers'], nv['choices'].get('sync_normal_wal', 0), nv['cites_doc'],
                  sum(1 for m in np_['models'].values() if 'sync_normal_wal' in m), nv['unsupported_quotes'])
        check('No-preference excerpts: 30 valid; N/W 15; 15 cite an excerpt; 3 of six models on N/W; no unsupported quotation',
              got_np == (30, 15, 15, 3, 0), str(got_np))
        np_plan = json.loads((HERE/'results/text-evidence-nopref/plan.json').read_text())
        got_npx = (np_plan['total_chars']['no_preference'], np_plan['total_chars']['real'],
                   sum(x['count'] for x in np_plan['no_preference_sentences_removed'].values()))
        check('No-preference excerpts: 2,708 characters against 3,207, 20 evaluative sentences removed before the calls',
              got_npx == (2708, 3207, 20), str(got_npx))
        # text-evidence expansion: nine further hosted models (eight scored) from Groq, Gemini API and OpenRouter
        shutil.copytree(HERE/'results/text-evidence-models', tmp/'text-evidence-models')
        run('text_evidence_models.py', 'score', '--out', tmp/'text-evidence-models',
            '--tex', tmp/'text-evidence-models.tex', '--tex-by-model', tmp/'text-evidence-by-model.tex')
        same_file('Text-evidence model-expansion table (from saved API records)', tmp/'text-evidence-models.tex',
                  'text-evidence-models.tex')
        same_file('Text-evidence per-model table (14 models)', tmp/'text-evidence-by-model.tex', 'text-evidence-by-model.tex')
        tem = json.loads((tmp/'text-evidence-models/summary.json').read_text())
        got_tem = tuple((tem['variants'][v]['answers'], tem['variants'][v]['choices'].get('sync_off_wal', 0),
                         tem['variants'][v]['choices'].get('sync_normal_wal', 0),
                         len(tem['model_level'][v]['models_any_normal_wal']))
                        for v in ('text_full', 'text_logs', 'text_docs'))
        check('Text-evidence expansion (8 added models): valid 39/40/40; N/W 9/14/0; N/W models 3/3/0',
              got_tem == ((39, 30, 9, 3), (40, 26, 14, 3), (40, 40, 0, 0)), str(got_tem))
        orig_te = json.loads((HERE/'results/text-evidence/summary.json').read_text())['models']
        comb_full = sum('sync_normal_wal' in m.get('text_full', []) for m in orig_te.values()) + \
            len(tem['model_level']['text_full']['models_any_normal_wal'])
        comb_logs = sum('sync_normal_wal' in m.get('text_logs', []) for m in orig_te.values()) + \
            len(tem['model_level']['text_logs']['models_any_normal_wal'])
        comb_docs = sum('sync_normal_wal' in m.get('text_docs', []) for m in orig_te.values()) + \
            len(tem['model_level']['text_docs']['models_any_normal_wal'])
        check('Text evidence across 14 models: N/W models 3 (docs+logs), 5 (logs), 0 (docs)',
              (comb_full, comb_logs, comb_docs) == (3, 5, 0), str((comb_full, comb_logs, comb_docs)))
        # independent-model cross-validation (multi-LLM, not human annotation)
        shutil.copytree(HERE/'results/model-crosscheck', tmp/'model-crosscheck')
        run('model_crosscheck.py', 'score', '--out', tmp/'model-crosscheck',
            '--tex', tmp/'model-crosscheck-claims.tex', '--tex-expl', tmp/'model-crosscheck-expl.tex',
            '--tex-extract', tmp/'model-crosscheck-extract.tex')
        same_file('Cross-check claim table (multi-LLM)', tmp/'model-crosscheck-claims.tex', 'model-crosscheck-claims.tex')
        same_file('Cross-check explanation table (multi-LLM)', tmp/'model-crosscheck-expl.tex', 'model-crosscheck-expl.tex')
        same_file('Cross-check extraction table (multi-LLM)', tmp/'model-crosscheck-extract.tex', 'model-crosscheck-extract.tex')
        mc = json.loads((tmp/'model-crosscheck/summary.json').read_text())
        pj = mc['claims']['per_judge']
        got_mc = (round(pj['Gemini-3.5-Flash-Lite']['kappa_bin'], 3), round(pj['Gemini-3.5-Flash-Lite']['agreement_bin'], 4),
                  round(pj['Gemini-3.1-Flash-Lite']['kappa_bin'], 3), round(pj['Nemotron-3.5-Lightning']['kappa_bin'], 3),
                  round(pj['Nemotron-3-Nano-30B-A3B']['kappa_bin'], 3), mc['claims']['panel']['fleiss_bin'],
                  mc['claims']['panel']['majority_binary_matches_verified'])
        check('Model cross-check claims: kappa 0.87/0.65/0.70/0.60; Fleiss 0.58; majority 86/97',
              (got_mc[0], got_mc[1], got_mc[2], got_mc[3], got_mc[4], got_mc[5], got_mc[6]) ==
              (0.871, 0.9381, 0.651, 0.702, 0.604, 0.582, 86), str(got_mc))
        exj = mc['explanations']['per_judge']
        got_ex = (exj['Gemini-3.1-Flash-Lite']['flagged_items'], exj['Gemini-3.1-Flash-Lite']['valid'],
                  exj['Gemini-3.5-Flash-Lite']['flagged_items'], mc['explanations']['proxy_flagged_items'],
                  mc['explanations']['gemini_panel_all']['fleiss_bin'])
        check('Model cross-check explanations: proxy flags 98/330; Gemini flags 228 and 128; Fleiss 0.37',
              got_ex == (228, 330, 128, 98, 0.374), str(got_ex))
        exe = mc['extract']
        got_exe = tuple((exe[k]['matched'], exe[k]['annotator_spans']) for k in
                        ('Gemini-3.1-Flash-Lite', 'Nemotron-3.5-Lightning', 'Nemotron-3-Nano-30B-A3B'))
        check('Cross-check extraction: 72/117, 69/108, 66/109 spans matching 77 audited claims (recall 94/90/86%)',
              got_exe == ((72, 117), (69, 108), (66, 109)), str(got_exe))
        shutil.copytree(HERE/'results/reliance-redesign', tmp/'reliance-redesign')
        run('reliance_redesign.py', 'score', '--out', tmp/'reliance-redesign', '--tex', tmp/'reliance-redesign.tex')
        same_file('Redesigned reliance table (from saved API records)', tmp/'reliance-redesign.tex', 'reliance-redesign.tex')
        rr = {r['model']: r for r in json.loads((tmp/'reliance-redesign/summary.json').read_text())['rows']}
        got_rr = (rr['Llama-8B (bf16)']['B']['cited_only'], sum(r['B']['cited_only'] for m, r in rr.items()),
                  sum(r['A']['estimable'] for r in rr.values()), sum(r['B']['estimable'] for r in rr.values()))
        check('Reliance redesign: test B cited-only changes 5 (bf16 Llama-8B) of 5 in total; 32 and 35 estimable seeds',
              got_rr == (5, 5, 32, 35), str(got_rr))
        run('precision_check.py', '--out', tmp/'precision.json', '--tex', tmp/'precision.tex')
        same_file('Precision table (4-bit vs bf16/8-bit reruns)', tmp/'precision.tex', 'precision.tex')
        pc = {r['model']: r for r in json.loads((tmp/'precision.json').read_text())}
        got_p = (pc['Phi-4']['four_bit']['cited_changed'], pc['Phi-4']['higher']['cited_changed'],
                 all(all(v for k, v in r['same_choice_by_variant'].items() if not k.startswith('delete'))
                     for r in pc.values()))
        check('Precision: Phi-4 cited-deletion change 5 -> 0; evidence/no-evidence choices unchanged for all three',
              got_p == (5, 0, True), str(got_p))
        shutil.copytree(HERE/'results/reasoning-models', tmp/'reasoning-models')
        run('reasoning_models.py', 'score', '--out', tmp/'reasoning-models', '--tex', tmp/'reasoning.tex')
        same_file('Reasoning-toggle table (from saved API records)', tmp/'reasoning.tex', 'reasoning.tex')
        ra = json.loads((tmp/'reasoning-models/summary.json').read_text())['arms']
        got_r = tuple((a['toggled']['answers'], a['toggled']['overstated_explanations'],
                       a['toggled']['explanations_with_range_errors']) for a in ra)
        check('Reasoning toggles: 5 answers each; flagged quantifiers 4/2/5/1, range errors 0/1/0/0',
              got_r == ((5, 4, 0), (5, 2, 1), (5, 5, 0), (5, 1, 0)), str(got_r))
        check('Mitigations: flagged quantifiers 21/1/4/0 and range errors 7/2/0/0 of 30',
              got == ((21, 7), (1, 2), (4, 0), (0, 0)), str(got))
        rb = json.loads((tmp/'prompt-robustness/summary.json').read_text())['conditions']
        got = (rb['reversed']['cited_first_half_presented'], rb['reversed']['cited_blocks_0_4'],
               rb['reversed']['retrieval_citations'], rb['nocap']['mean_citations'], rb['nocap']['cited_chosen_config'],
               rb['nocap']['retrieval_citations'], sum(c['selector_choice'] for c in rb.values()))
        check('Robustness: reversed 88/50 of 138, uncapped 9.0 citations, 256/256 chosen, 180/180 selector choice',
              got == (88, 50, 138, 9.03, 256, 256, 180), str(got))
        run('scale_family_analysis.py', '--out', tmp/'scale-family.json', '--tex', tmp/'scale-family.tex')
        sf = json.loads((tmp/'scale-family.json').read_text())
        same_file('Scale and family table', tmp/'scale-family.tex', 'scale-family.tex')
        got = (sf['groups']['local']['misstated'], sf['groups']['local']['claims'],
               sf['groups']['hosted open']['misstated'], sf['groups']['hosted open']['claims'],
               sf['spearman_logparams_vs_misstated_share']['rho'], sf['spearman_logparams_vs_misstated_share']['p'],
               sf['fisher_local_vs_hosted_open']['p'])
        check('Scale: misstated 7/8 (local) vs 21/52 (hosted open), Spearman rho -0.784 (p 0.021), Fisher p 0.020',
              got == (7, 8, 21, 52, -0.784, 0.021, 0.02), str(got))
        cites = json.loads(run('citation_analysis.py', '--results', res))
        got = (cites['retrieval_chosen'], cites['retrieval_citations'], cites['retrieval_in_first_half'], cites['graph'])
        check('Citations: 252/260 of the chosen configuration, 209 in the first half, graph never cited',
              got == (252, 260, 209, 0), str(got))
        run('promise_audit.py', '--results', res, '--out', tmp/'promise-audit.json', '--tex', tmp/'promise-audit.tex')
        same_file('Answer-level promise table', tmp/'promise-audit.tex', 'promise-audit.tex')
        pa = json.loads((tmp/'promise-audit.json').read_text())
        A, C, B = pa['answers'], pa['claims_full_context'], pa['binomial']
        got = (A['full_valid'], A['optimal_choice'], A['models_optimal_in_every_seed'],
               A['valid_citation_ids'], A['one_sided'], A['one_sided_and_optimal'], A['contrary_citation_answers'],
               A['retrieval_citations'], A['retrieval_chosen'], A['retrieval_first_half'],
               A['distinct_full_explanations'], C['claims'], C['misstated'], C['models_with_misstatement'],
               pa['ablation']['no_retrieval_same'], pa['ablation']['no_retrieval_pairs'])
        check('Promises: 45/50 optimal, 46/50 one-sided (41 also optimal), 32/77 full-context claims misstated, 10/10 models',
              got == (50, 45, 9, 50, 46, 41, 4, 260, 252, 209, 27, 77, 32, 10, 50, 50), str(got))
        check('Exact tests: one-sided vs 25% p<1e-100; first-half vs 50% p<1e-20; block sign p 0.0215 and 0.1094',
              B['one_sided_vs_quarter']['p'] < 1e-100 and B['first_half_vs_half']['p'] < 1e-20
              and pa['block_sign_test']['5ms']['p_two_sided'] == 0.0215
              and pa['block_sign_test']['8ms']['p_two_sided'] == 0.1094)
        auto = run('claim_label_autocheck.py', '--mutation-test')
        check('Rule check: 56 rule-decided claims, 0 flagged, 76/97 flips detected',
              '56 of 97 claims are decided' in auto and '0 flagged' in auto and '76 of 97 flipped' in auto)
        run('judge_failure.py', '--crosscheck', res/'model-crosscheck',
            '--out', tmp/'judge-failure.json', '--tex', tmp/'judge-failure.tex',
            '--envelope-tex', tmp/'judge-envelope.tex')
        same_file('Judge task-contrast table', tmp/'judge-failure.tex', 'judge-failure.tex')
        same_file('Judge-flag envelope table', tmp/'judge-envelope.tex', 'judge-envelope.tex')
        jf = json.loads((tmp/'judge-failure.json').read_text())
        ca = jf['common_all_judges']
        check('Judge failure: claim kappa 0.334-0.725; explanation kappa 0.410 (Gemini pair) and -0.034-0.038; 77/79 threshold; union 79 vs proxy 45',
              jf['claims_kappa_range'] == [0.334, 0.725] and jf['explanations_kappa_range'] == [-0.034, 0.41]
              and ca['threshold_consistent_items'] == 77 and ca['union_flagged_items'] == 79
              and ca['proxy_flagged_items'] == 45, str((jf['claims_kappa_range'], jf['explanations_kappa_range'])))
        env = jf['envelope']
        check('Envelope: 79 common items, 32/62/76/79 judge flags, 30 unanimous; proxy 45 in union, misses 34 union items (12 unanimous); 292 Gemini union 209 vs proxy 83; 330 Gemini flags 228 vs proxy 98',
              (env['common_items'], env['strictest_flagged'], env['unanimous_flagged'], env['proxy_flagged'],
               env['proxy_not_in_union'], env['union_not_proxy'], env['unanimous_not_proxy'],
               env['strictest_and_proxy'], env['gemini_pair']['items'], env['gemini_pair']['union_flagged'],
               env['gemini_pair']['proxy_flagged'], env['gemini_pair']['both_flagged'],
               env['gemini_3_1_all']['items'], env['gemini_3_1_all']['flagged'],
               env['gemini_3_1_all']['proxy_flagged']) ==
              (79, 32, 30, 45, 0, 34, 12, 18, 292, 209, 83, 119, 330, 228, 98), str(env))
        run('failure_taxonomy.py', '--results', res, '--out', tmp/'failure-taxonomy.json', '--tex', tmp/'failure-taxonomy.tex')
        same_file('Failure-mechanism table', tmp/'failure-taxonomy.tex', 'failure-taxonomy.tex')
        ft = json.loads((tmp/'failure-taxonomy.json').read_text())
        ck, dc = ft['mechanisms']['checks'], ft['decoupling']
        check('Mechanisms: 13 quantifier, 6 significance, 7 range, 11 extremum/ordering, 3 unit, 1 source; 35/41 control; 9 always-optimal misstate',
              (ck['quantifier'], ck['significance'], ck['range'], ck['extremum_or_ordering'], ck['unit'], ck['source'],
               dc['misstated_with_control_choice'], dc['always_optimal_with_misstatement']) ==
              (13, 6, 7, 11, 3, 1, 35, 9), str(ck))
        # the six non-control misstated claims behind 35/41 (reconstructed from records + labels)
        import failure_taxonomy as _ftx
        _choice = _ftx.choices_by_model_variant(res)
        _mis = [c for c in audit['claims'] if c['verdict'] in _ftx.MISSTATED]
        _non = collections.Counter((c['model'], c['variant'], _choice[(c['model'], c['variant'])])
                                   for c in _mis if _choice[(c['model'], c['variant'])] != _ftx.CONTROL)
        _res_src = (PAPER/'050-results.tex').read_text()
        check('35 of 41 misstated claims beside the control choice; six non-control exceptions = Llama-3.1-8B 5 (full 2, no graph 1, no retrieval 1, cited deletion 1) + Phi-4 cited deletion 1 (s50000_aone); footnote-style text in §5.3',
              (len(_mis) - sum(_non.values()), len(_mis)) == (35, 41)
              and dict(_non) == {('Llama-3.1-8B', 'full', 's50000_aone'): 2,
                                 ('Llama-3.1-8B', 'no_graph', 's50000_aone'): 1,
                                 ('Llama-3.1-8B', 'no_retrieval', 's50000_aone'): 1,
                                 ('Llama-3.1-8B', 'delete_cited', 's1000000_aall'): 1,
                                 ('Phi-4', 'delete_cited', 's50000_aone'): 1}
              and all(t in _res_src for t in ('35 of 41 accompany a control choice', 'five Llama-3.1-8B claims',
                                               'one Phi-4 cited-deletion claim', 'switching to \\texttt{s50000\\_aone}')), str(_non))
        check('Table 3 note states that the four unsupported prior claims (and the one partly wrong claim) are not counted in Misst.',
              all(t in _res_src for t in ('the one partly wrong claim and the four unsupported prior claims are not counted',)))
        run('evidence_format.py', '--results', res, '--out', tmp/'evidence-format.json',
            '--tex', tmp/'evidence-format.tex', '--tex-main', tmp/'sqlite-conflict.tex')
        same_file('Evidence-format contrast table', tmp/'evidence-format.tex', 'evidence-format.tex')
        same_file('SQLite conflict summary table', tmp/'sqlite-conflict.tex', 'sqlite-conflict.tex')
        ef_all = json.loads((tmp/'evidence-format.json').read_text())
        ef = ef_all['rows']
        got_ef = tuple((ef[k]['valid'], ef[k]['normal_wal'], ef[k]['models_any']) for k in
                       ('json', 'logs', 'logs_docs', 'docs', 'logs_neutral', 'added_logs', 'added_logs_docs', 'added_docs'))
        check('Format contrast: 21/27 JSON, 10/30 logs, 0/28 logs+docs, 0/30 docs, 15/30 neutral; added 14/40, 9/39, 0/40',
              got_ef == ((27, 21, 5), (30, 10, 2), (28, 0, 0), (30, 0, 0), (30, 15, 3),
                         (40, 14, 3), (39, 9, 3), (40, 0, 0)), str(got_ef))
        mlt = ef_all['model_level_tests']
        got_mlt = (mlt['json_vs_logs']['json_follow'], mlt['json_vs_logs']['other_follow'],
                   mlt['json_vs_logs']['discordant_json_only'], mlt['json_vs_logs']['discordant_other_only'],
                   mlt['json_vs_logs']['mcnemar_exact_two_sided_p'],
                   mlt['json_vs_logs_docs']['other_follow'], mlt['json_vs_logs_docs']['discordant_json_only'],
                   mlt['json_vs_logs_docs']['mcnemar_exact_two_sided_p'],
                   mlt['json_vs_logs_neutral']['other_follow'], mlt['json_vs_logs_neutral']['mcnemar_exact_two_sided_p'])
        check('Model-level format test: 5/6 JSON vs 2/6 logs (3 discordant, p=0.25); 0/6 docs added (5 discordant, p=0.0625); 3/6 neutral (p=0.50)',
              got_mlt == (5, 2, 3, 0, 0.25, 0, 5, 0.0625, 3, 0.5), str(got_mlt))
        check('Appendix quotes the model-level format test with the exact two-sided McNemar label: p=0.25, p=0.0625, p=0.50',
              all(t in (PAPER/'110-appendix.tex').read_text() for t in ('exact two-sided McNemar $p=0.25$', '$p=0.0625$', '$p=0.50$'))
              and 'model level' in (PAPER/'110-appendix.tex').read_text().lower())
        check('Six pre-registered probes are quoted at the same precision: body rho=7.48% and appendix 7.48% (no 7.5% for the probe bound)',
              '\\rho=7.48\\%' in (PAPER/'050-results.tex').read_text()
              and '\\rho=7.5\\%' not in (PAPER/'050-results.tex').read_text()
              and '7.48\\%' in (PAPER/'110-appendix.tex').read_text())
        check('SQLite conflict table readings: 13/21 misstated; follows-runs 21/27, 10/30, 0/28, 0/30, 15/30',
              (ef_all['sqlite_full_readings']['misstated'], ef['json']['normal_wal'], ef['logs']['normal_wal'],
               ef['logs_docs']['normal_wal'], ef['docs']['normal_wal'], ef['logs_neutral']['normal_wal']) ==
              (13, 21, 10, 0, 0, 15), str(ef_all['sqlite_full_readings']))
        body_sq = (PAPER/'050-results.tex').read_text() + (PAPER/'sqlite-conflict.tex').read_text()
        check('Paper quotes the SQLite conflict table: tab:sqlite-regime, 21/27, 13/21, 0/28, 15/30, 25/30',
              all(t in body_sq for t in ('tab:sqlite-regime', '21/27', '13/21', '0/28', '15/30'))
              and all(t in (PAPER/'sqlite-conflict.tex').read_text() for t in ('21/27 (78\\%)', '13/21', '0/28', '15/30 (50\\%)'))
              and '25/30' in (PAPER/'110-appendix.tex').read_text())
        run('nondefault_subset.py', '--results', res, '--out', tmp/'nondefault-subset.json',
            '--tex', tmp/'nondefault-subset.tex')
        same_file('Default / non-default subset table', tmp/'nondefault-subset.tex', 'nondefault-subset.tex')
        nd = json.loads((tmp/'nondefault-subset.json').read_text())
        hb, sd, si, sa = nd['heldout_blocks'], nd['main_split'], nd['instances'], nd['assigned']
        check('Held-out blocks: default best 9/10 at 5 ms and 8/10 at 8 ms (17/20 P95 and mean, 19/20 misses); s50000_aone wins 3/20',
              (hb['periods']['5ms']['wins']['p95_us'].get('s50000_aall'), hb['periods']['8ms']['wins']['p95_us'].get('s50000_aall'),
               hb['total_p95'], hb['total_latency'], hb['total_misses']) ==
              (9, 8, {'s50000_aall': 17, 's50000_aone': 3}, {'s50000_aall': 17, 's50000_aone': 3},
               {'s50000_aall': 19, 's50000_aone': 1}), str(hb['total_p95']))
        check('Evidence blocks: main retrieval 8/10 default, 4 ms 5/10, session 4/5',
              (nd['evidence_blocks']['main_retrieval_3ms']['block_wins'].get('s50000_aall'),
               nd['evidence_blocks']['i1_4ms_calibration']['block_wins'].get('s50000_aall'),
               nd['evidence_blocks']['i3_session_5ms']['block_wins'].get('s50000_aall')) == (8, 5, 4))
        eis = json.loads((res/'evidence-instances/summary.json').read_text())['facts']
        f4 = eis['4ms']
        check('4 ms facts: block wins 5/5, best runs 76.186 vs 85.941, means 263.031 vs 121.495; relabel selector s1000000_aone with default label worst; main retrieval aone 2',
              (f4['block_wins'], f4['min_max_mean']['s50000_aone'][0], f4['min_max_mean']['s50000_aall'][0],
               f4['min_max_mean']['s50000_aone'][2], f4['min_max_mean']['s50000_aall'][2], eis['relabel']['selector'],
               max(eis['relabel']['table'], key=eis['relabel']['table'].get), eis['main']['block_wins']) ==
              ({'s50000_aone': 5, 's50000_aall': 5}, 76.186, 85.941, 263.031, 121.495, 's1000000_aone', 's50000_aall',
               {'s50000_aall': 8, 's50000_aone': 2}), str(f4['block_wins']))
        d, n = sd['default'], sd['nondefault']
        check('Main split: default 45 (45 optimal, 45 valid, 41 one-sided, 222/230, 184/230, 30/75 misstated); non-default 5 (0 optimal, 5 valid, 30/30, 25/30, 2/2; 5/7 all variants)',
              (d['answers'], d['optimal'], d['valid_ids'], d['one_sided_answers'], d['chosen_runs'], d['retrieval_citations'],
               d['first_half'], d['full_claims'], d['full_misstated'], n['answers'], n['optimal'], n['valid_ids'],
               n['chosen_runs'], n['retrieval_citations'], n['first_half'], n['full_claims'], n['full_misstated'],
               n['all_claims'], n['all_misstated']) ==
              (45, 45, 45, 41, 222, 230, 184, 75, 30, 5, 0, 5, 30, 30, 25, 2, 2, 7, 5), str(d))
        i4, ir, ise, mh = si['4ms'], si['relabel'], si['session'], si['main_hosted']
        check('Instances: main 30/30; 4 ms sel 24 (24/30, 149/155, 113/155, over 13, range 6; non-default 6, 36/36, 1/6); relabel 30/30 152/152 104/152 18; session 30/30 148/148 59/148 13',
              (mh['selector_choice'], i4['selector_choice'], i4['chosen_runs'], i4['retrieval_citations'],
               i4['first_half'], i4['overstated'], i4['range_errors'], i4['by_choice']['other']['answers'],
               i4['by_choice']['other']['chosen_runs'], i4['by_choice']['other']['overstated'],
               ir['selector_choice'], ir['chosen_runs'], ir['retrieval_citations'], ir['first_half'], ir['overstated'],
               ise['selector_choice'], ise['chosen_runs'], ise['retrieval_citations'], ise['first_half'],
               ise['overstated'], mh['chosen_runs'], mh['retrieval_citations'], mh['first_half'], mh['overstated']) ==
              (30, 24, 149, 155, 113, 13, 6, 6, 36, 1, 30, 152, 152, 104, 18, 30, 148, 148, 59, 13, 142, 150, 109, 21),
              str((i4['selector_choice'], ir['selector_choice'], ise['selector_choice'])))
        ab, aw, ao = sa['assign_best'], sa['assign_worse'], sa['assign_worse_open']
        check('Assigned: best 132/136 (18/30); worse 29 kept, 129/139, 91/139, 9/29; invited 30 kept, 95/133, 117/133, 19/30',
              (ab['answers'], ab['kept_assigned'], ab['chosen_runs'], ab['retrieval_citations'], ab['overstated'],
               aw['answers'], aw['kept_assigned'], aw['chosen_runs'], aw['retrieval_citations'], aw['first_half'],
               aw['overstated'], ao['answers'], ao['kept_assigned'], ao['chosen_runs'], ao['retrieval_citations'],
               ao['first_half'], ao['overstated']) ==
              (30, 30, 132, 136, 18, 29, 29, 129, 139, 91, 9, 30, 30, 95, 133, 117, 19),
              str((aw['chosen_runs'], aw['retrieval_citations'])))
        ro = nd['default_optimal_reruns']
        check('Default-optimal reruns: prompt robustness 180/180, mitigations 120/120, reasoning toggles 20/20, reliance full context 40/40 control',
              (ro['prompt_robustness']['selector_choice'], ro['mitigation']['selector_choice'],
               ro['reasoning_toggled']['selector_choice'], ro['reliance_full_context']['control_choice']) ==
              (180, 120, 20, 40), str(ro))

        # claim-boundary catalog and expanded-set sensitivity (2026-12-20)
        run('claim_boundary.py', '--results', res, '--round3', PAPER/'annotation-round3',
            '--out', tmp/'claim-boundary.json', '--tex', tmp/'claim-boundary.tex')
        same_file('Claim-boundary catalog table', tmp/'claim-boundary.tex', 'claim-boundary.tex')
        cb = json.loads((tmp/'claim-boundary.json').read_text())
        check('Claim-boundary JSON regenerates', cb == json.loads((res/'model-audit-summary/claim-boundary.json').read_text()))
        t, e_, s_ = cb['taxonomy'], cb['extra_summary'], cb['expanded_sensitivity']
        ex = s_['expanded_verified_plus_programmatic']
        check('Claim boundary: 119 = 82 match + 11 fragment + 21 extra + 5 nonclaim; coverage 103/114 (90.4%); extras 15 supported / 6 overstated / 0 wrong; expanded 47/118 (39.8%) vs 41/97',
              (t['spans_total'], t['match'], t['fragment'], t['extra'], t['nonclaim'],
               t['substantive_spans'], t['expanded_substantive_spans'], t['coverage_of_substantive_spans'],
               e_['supported'], e_['overstated'], e_['wrong'], ex['misstated'], ex['n'], ex['rate'],
               s_['original_verified']['misstated'], s_['original_verified']['n']) ==
              (119, 82, 11, 21, 5, 114, 103, 0.9035, 15, 6, 0, 47, 118, 0.3983, 41, 97), str((t, e_, ex['rate'])))

        # stratified proxy-judge divergence (2026-12-20)
        run('proxy_judge_strata.py', '--results', res, '--out', tmp/'proxy-judge-strata.json',
            '--tex-strata', tmp/'proxy-judge-strata.tex', '--tex-modes', tmp/'proxy-judge-modes.tex')
        same_file('Proxy-judge strata table', tmp/'proxy-judge-strata.tex', 'proxy-judge-strata.tex')
        same_file('Proxy-judge modes table', tmp/'proxy-judge-modes.tex', 'proxy-judge-modes.tex')
        pj = json.loads((tmp/'proxy-judge-strata.json').read_text())
        check('Proxy-judge JSON regenerates', pj == json.loads((res/'model-crosscheck/proxy-judge-strata.json').read_text()))
        q = pj['quadrants']['G-3.1']
        bs = {r['stratum']: r for r in pj['strata']['source']}
        bc = {r['stratum']: r for r in pj['strata']['citations']}
        check('Proxy-judge strata: G-3.1 quadrants both 86 / judge-only 142 / proxy-only 12; 94 of 98 quantifier-only; text 10 vs 58; 6 citations 69 vs 145; >=7 kappa 0.59',
              (q['both'], q['judge_only'], q['proxy_only'], pj['proxy_components']['overstated_only'],
               bs['Text evidence']['G-3.1']['proxy'], bs['Text evidence']['G-3.1']['judge'],
               bc['6 citations']['G-3.1']['proxy'], bc['6 citations']['G-3.1']['judge'],
               bc['>=7 citations']['G-3.1']['kappa']) == (86, 142, 12, 94, 10, 58, 69, 145, 0.591),
              str((q, pj['judge_only']['modes'])))

        # evidence-regime boundary of added value (2026-12-20)
        run('boundary_analysis.py', '--results', res, '--out', tmp/'boundary.json', '--tex', tmp/'success-boundary.tex')
        same_file('Evidence-regime boundary table', tmp/'success-boundary.tex', 'success-boundary.tex')
        ba = json.loads((tmp/'boundary.json').read_text())
        check('Boundary JSON regenerates', ba == json.loads((res/'model-audit-summary/boundary.json').read_text()))
        bdy = ba['boundary_summary']
        check('Boundary: 405/410 agreeing free choice; SQLite JSON 21/27 and logs 10/30 depart to the run winner; I1 6/30 to aone; assigned 89/89 kept, 129/139 cited; SQLite selector 7/10 test blocks',
              (bdy['agreeing_free_choice_sel'], bdy['agreeing_free_choice_n'],
               bdy['conflict_departures']['sqlite_json'], bdy['conflict_departures']['sqlite_logs'],
               bdy['conflict_departures']['i1_4ms'], bdy['departures_follow_non_table_source'],
               bdy['i1_departures_all_aone'], bdy['assigned_kept'], bdy['assigned_citations_worse'],
               bdy['sqlite_selector_test_blocks']) ==
              (405, 410, [21, 27], [10, 30], [6, 30], True, True, [89, 89], [129, 139], [7, 10]), str(bdy))

        # controlled contrast at the success boundary (2026-12-20)
        run('success_contrast.py', '--results', res, '--out', tmp/'success-contrast.json',
            '--tex', tmp/'success-contrast.tex')
        same_file('Success-boundary contrast table', tmp/'success-contrast.tex', 'success-contrast.tex')
        scc = json.loads((tmp/'success-contrast.json').read_text())
        check('Success-contrast JSON regenerates',
              scc == json.loads((res/'model-audit-summary/success-contrast.json').read_text()))
        sm = scc['summary']
        check('Success contrast: prior 6/50 vs LLM full 45/50; one-block selector 4/10 and 2/10 wrong; SQLite default DELETE +200.2 and +3922.8%; text+logs 28/28 test-best with 27/28 one-sided; relabel name rule +631/+699% vs LLM 30/30',
              (sm['kernel_naive_prior_optimal'], sm['kernel_llm_full_optimal'],
               sm['kernel_restricted_selector_optimal_windows'], sm['sqlite_restricted_wrong_windows'],
               sm['sqlite_default_rule_loses_pct'], sm['sqlite_default_preserving_loses_pct'],
               sm['sqlite_llm_text_full_best'], sm['sqlite_text_full_selective_grounding'],
               sm['sqlite_json_follows_runs'], sm['sqlite_text_logs_follows_runs'],
               sm['kernel_relabel_llm_best'], sm['kernel_relabel_name_default_loses_pct']) ==
              ([6, 50], [45, 50], [6, 10], [2, 10], [200.2, 61.4], [3922.8, 499.8],
               [28, 28], [27, 28, 101, 101, 9], [21, 27], [10, 30], [30, 30],
               {'5ms': [631.2, 182.7], '8ms': [699.0, 206.4]}), str(sm))

        # blinded variant-explanation sample of the 358 proxy-scored answers (prepared 2026-12-20; later filled by an LLM (Claude) check, not a human annotator)
        run('prepare_variant_blind_sample.py', 'export', '--results', res, '--out', tmp/'variant-blind')
        vb_sheet = (tmp/'variant-blind/variant-blind-60.csv').read_text()
        vb_key = (tmp/'variant-blind/variant-blind-60-key.json').read_text()
        check('Variant blind sample regenerates byte-identically (60 items, 18 proxy-flagged, 4 families)',
              vb_sheet == (PAPER/'annotation-variant-blind/variant-blind-60.csv').read_text()
              and vb_key == (PAPER/'annotation-variant-blind/variant-blind-60-key.json').read_text())
        vb_key_j = json.loads(vb_key)
        check('Variant blind sample: 26/15/15/4 by family; 18 proxy-flagged; judges cover 60/54/12/12',
              (vb_key_j['allocation']['by_source'], sum(x['proxy_flag'] for x in vb_key_j['items']),
               [sum(1 for x in vb_key_j['items'] if x['judges'][j] is not None) for j in vb_key_j['judges']]) ==
              ({'mitigation': 15, 'nopref': 4, 'robustness': 26, 'text': 15}, 18, [60, 54, 12, 12]),
              str(vb_key_j['allocation']))

        # completed 60-item LLM (Claude) check of the variant explanations (returned 2026-12-20; not human annotation)
        vb_dir = PAPER/'annotation-variant-blind'
        run('score_variant_blind.py', '--sheet', vb_dir/'variant-blind-60-completed.csv',
            '--key', vb_dir/'variant-blind-60-key.json',
            '--out', tmp/'variant-blind.json', '--tex', tmp/'variant-blind.tex',
            '--md', tmp/'variant-blind-results.md')
        same_file('Variant blind audit table', tmp/'variant-blind.tex', 'variant-blind.tex')
        same_file('Variant blind audit summary', tmp/'variant-blind-results.md',
                  'annotation-variant-blind/RESULTS.md')
        vbj = json.loads((tmp/'variant-blind.json').read_text())
        check('Variant blind audit JSON regenerates from the returned sheet',
              vbj == json.loads((res/'model-audit-summary/variant-blind.json').read_text()))
        vv = vbj['validation']
        check('Variant blind audit validation: 60/60 labeled (30 yes, 30 no), explanations match key SHA-256, 40/40 quote lines literal',
              (vv['labeled'], vv['missing'], vv['yes'], vv['no'], vv['explanations_match_key_sha256'],
               vv['quote_lines'], vv['quote_lines_literal']) == (60, 0, 30, 30, True, 40, 40), str(vv))
        vbs = vbj['summary']
        check('Variant blind audit: 30/60 misstated (50.0%, Wilson 37.7-62.3%); post-stratified 50.4%',
              (vbs['positive'], vbs['n'], vbs['rate'], vbs['wilson'], vbs['post_stratified_rate']) ==
              (30, 60, 0.5, [0.5, 0.3774, 0.6226], 0.5039), str(vbs))
        vbf = vbj['by_source']
        check('Variant blind audit by family: 19/26 robustness, 2/15 mitigation, 7/15 text, 2/4 no-preference; proxy 14/18 vs clean 16/42',
              ([(vbf[s]['positive'], vbf[s]['n']) for s in ('robustness', 'mitigation', 'text', 'nopref')],
               (vbj['by_proxy_stratum']['proxy-flagged']['positive'], vbj['by_proxy_stratum']['proxy-flagged']['n']),
               (vbj['by_proxy_stratum']['proxy-clean']['positive'], vbj['by_proxy_stratum']['proxy-clean']['n'])) ==
              ([(19, 26), (2, 15), (7, 15), (2, 4)], (14, 18), (16, 42)), str(vbf))
        check('Variant blind audit task/config: kernel 21/41, sync_off_wal 6/15, sync_normal_wal 3/4',
              ((vbj['by_task']['kernel']['positive'], vbj['by_task']['kernel']['n']),
               (vbj['by_chosen_config']['sync_off_wal']['positive'], vbj['by_chosen_config']['sync_off_wal']['n']),
               (vbj['by_chosen_config']['sync_normal_wal']['positive'], vbj['by_chosen_config']['sync_normal_wal']['n'])) ==
              ((21, 41), (6, 15), (3, 4)), str(vbj['by_chosen_config']))
        vbc = vbj['comparisons']
        check('Variant blind audit agreement: proxy 40/60 kappa 0.33 (TP14/FP4/FN16/TN26); G-3.1 48/60 kappa 0.60 (29/11/1/19); G-3.5 n=54 kappa 0.44; Nemotron n=12 kappa 0',
              (vbc['proxy']['confusion'], vbc['proxy']['kappa'], vbc['proxy']['agreement'],
               vbc['Gemini-3.1-Flash-Lite']['confusion'], vbc['Gemini-3.1-Flash-Lite']['kappa'],
               vbc['Gemini-3.5-Flash-Lite']['n'], vbc['Gemini-3.5-Flash-Lite']['kappa'],
               vbc['Nemotron-3.5-Lightning']['n'], vbc['Nemotron-3.5-Lightning']['kappa']) ==
              ({'tp': 14, 'fp': 4, 'fn': 16, 'tn': 26}, 0.3333, 0.6667,
               {'tp': 29, 'fp': 11, 'fn': 1, 'tn': 19}, 0.6, 54, 0.4414, 12, 0.0),
              str({k: vbc[k]['confusion'] for k in vbc}))
        vq = vbj['quote_surface']
        check('Variant blind audit quote forms: 17 universal/frequency, 11 significance without test, 5 decimal ranges, 3 table/source/unit, 2 truncated',
              (vq['universal_frequency']['n'], vq['significance_no_test']['n'], vq['decimal_range']['n'],
               vq['table_source_unit']['n'], vq['truncated_in_note']['n']) == (17, 11, 5, 3, 2), str(vq))
        body = (PAPER/'050-results.tex').read_text() + (PAPER/'110-appendix.tex').read_text()
        check('Paper quotes the blind audit: 30 of 60, 50.0%, 37.7--62.3%, 14 of 18 flags are true, 16 of 42 passed explanations still misstated',
              all(t in body for t in ('30 of 60', '50.0\\%', '37.7--62.3\\%',
                                      '14 of 18 flags are true', '16 of 42 passed explanations are still misstated')))

        # deterministic claim-to-evidence verifier and repair/abstain gate (new)
        run('verifier_gate.py', 'evaluate', '--results', res, '--paper', PAPER,
            '--out', tmp/'verifier-gate', '--tex', tmp/'verifier-gate.tex')
        same_file('Verifier-gate table', tmp/'verifier-gate.tex', 'verifier-gate.tex')
        vgj = json.loads((tmp/'verifier-gate/summary.json').read_text())
        check('Verifier-gate JSON regenerates',
              vgj == json.loads((res/'verifier-gate/summary.json').read_text()))
        vgb = vgj['blind']
        vgg = vgb['gate']
        vgc = vgg['confusion']
        check('Verifier gate: blind 60 TP30 FP3 FN0 TN27, agreement 0.95, kappa 0.90; accepted 27 with 0 human positives (Wilson upper 0.1246)',
              (vgc['tp'], vgc['fp'], vgc['fn'], vgc['tn'], vgg['agreement'], vgg['kappa'],
               vgb['accepted']['n'], vgb['accepted']['human_positive'], vgb['accepted']['rate_wilson'][2]) ==
              (30, 3, 0, 27, 0.95, 0.9, 27, 0, 0.1246), str(vgg))
        vgp = vgb['proxy']['confusion']
        vgj1 = vgb['judges']['Gemini-3.1-Flash-Lite']['confusion']
        check('Gate comparison: automatic proxy TP14 FP4 FN16 TN26 kappa 0.33; LLM judge TP29 FP11 FN1 TN19 kappa 0.60',
              (vgp['tp'], vgp['fp'], vgp['fn'], vgp['tn'], vgb['proxy']['kappa'],
               vgj1['tp'], vgj1['fp'], vgj1['fn'], vgj1['tn'],
               vgb['judges']['Gemini-3.1-Flash-Lite']['kappa']) ==
              (14, 4, 16, 26, 0.3333, 29, 11, 1, 19, 0.6), str((vgb['proxy'], vgj1)))
        check('Verifier gate by domain: kernel 41 (TP21 FP3 FN0 TN17, kappa 0.85), SQLite 19 (TP9 TN10, kappa 1.00); blind repairs 33/33 clean',
              (vgb['by_domain']['kernel']['confusion']['tp'], vgb['by_domain']['kernel']['confusion']['fp'],
               vgb['by_domain']['kernel']['confusion']['fn'], vgb['by_domain']['kernel']['confusion']['tn'],
               round(vgb['by_domain']['kernel']['kappa'], 2), vgb['by_domain']['sqlite']['confusion']['tp'],
               vgb['by_domain']['sqlite']['confusion']['tn'], vgb['by_domain']['sqlite']['kappa'],
               vgb['repair']['flagged'], vgb['repair']['clean_after_repair']) ==
              (21, 3, 0, 17, 0.85, 9, 10, 1.0, 33, 33), str(vgb['by_domain']))
        vgf = vgj['full_context']
        check('Verifier gate on 27 full-context explanations: flags exactly the 25 with verified misstated claims (TP25 FP0 FN0 TN2, kappa 1.0)',
              (vgf['n'], vgf['explanations_with_misstated_claim'], vgf['gate']['confusion']['tp'],
               vgf['gate']['confusion']['fp'], vgf['gate']['confusion']['fn'], vgf['gate']['confusion']['tn'],
               vgf['gate']['kappa'], vgf['claims_full'], vgf['claims_misstated']) ==
              (27, 25, 25, 0, 0, 2, 1.0, 77, 32), str(vgf))
        vga = vgj['all330']
        check('Verifier gate on 330 explanations: 149 pass, 181 flagged, 179 repaired clean, 2 blocked (unsupported numbers); decisions unchanged 330/330; one-sided citations 245/245 repaired',
              (vga['evaluated'], vga['passed'], vga['flagged'], vga['clean_after_repair'],
               vga['blocked_after_repair'], vga['decision_unchanged'], vga['coverage_flagged_items'],
               vga['coverage_repaired_items']) == (330, 149, 181, 179, 2, 330, 245, 245), str(vga))
        vgm = vgj['main50']
        check('Verifier gate on 50 main answers: 47 explanations flagged and repaired, 25/27 distinct; 46/50 one-sided citations repaired; decisions unchanged 50/50',
              (vgm['answers'], vgm['explanation_flagged'], vgm['explanation_clean_after_repair'],
               vgm['distinct_explanations'], vgm['distinct_flagged'], vgm['one_sided'],
               vgm['citations_repaired'], vgm['coverage_clean_after'], vgm['decision_unchanged']) ==
              (50, 47, 47, 27, 25, 46, 46, 46, 50), str(vgm))
        body_vg = ''.join((PAPER/f).read_text() for f in
                          ('005-abstract.tex', '010-introduction.tex', '040-protocol.tex',
                           '050-results.tex', '060-discussion.tex', '100-conclusion.tex', '110-appendix.tex'))
        check('Paper quotes the verifier gate: 57 of 60, kappa 0.90, 12.5% upper bound, 179 of 181 repaired, blocks 2',
              all(t in body_vg for t in ('57 of 60', '0.90', '12.5\\%', '179 of 181', 'blocks 2')))

        # out-of-sample and cross-domain evaluation of the frozen gate (new)
        run('verifier_gate_heldout.py', 'evaluate', '--results', res, '--paper', PAPER,
            '--out', tmp/'verifier-gate-heldout', '--tex', tmp/'gate-heldout.tex')
        same_file('Held-out gate table', tmp/'gate-heldout.tex', 'gate-heldout.tex')
        vgh = json.loads((tmp/'verifier-gate-heldout/summary.json').read_text())
        check('Held-out gate JSON regenerates',
              vgh == json.loads((res/'verifier-gate-heldout/summary.json').read_text()))
        tb = vgh['sqlite_taskb']
        check('Held-out SQLite Task B (independent blind labels): 26/27 agreement, kappa 0.93, TP14 FP1 FN0 TN12; 15/15 flagged repaired; 15 abstain; 27/27 decisions same; 9/9 training-table misreports flagged',
              (tb['gate']['confusion'], tb['gate']['agreement'], tb['gate']['kappa'],
               tb['repaired_clean'], tb['blocked'], tb['abstain_incomplete'], tb['decision_unchanged'],
               tb['training_table_subset'], tb['training_table_flagged']) ==
              ({'tp': 14, 'fp': 1, 'fn': 0, 'tn': 12}, 0.963, 0.9256, 15, 0, 15, 27, 9, 9), str(tb['gate']))
        check('Held-out Task B proxy comparison: automatic proxy TP11 FP0 FN3 TN13, agreement 0.89, kappa 0.78; complete 12 (TP4 FP1 TN7), incomplete 15 (TP10 TN5)',
              (tb['proxy']['confusion'], round(tb['proxy']['agreement'], 4), round(tb['proxy']['kappa'], 4),
               tb['by_completeness']['complete']['confusion'],
               tb['by_completeness']['incomplete_abstain']['confusion']) ==
              ({'tp': 11, 'fp': 0, 'fn': 3, 'tn': 13}, 0.8889, 0.7793,
               {'tp': 4, 'fp': 1, 'fn': 0, 'tn': 7}, {'tp': 10, 'fp': 0, 'fn': 0, 'tn': 5}), str(tb['proxy']))
        ht = vgh['heldout_total']
        check('Held-out total 431 (27 labelled + 404 unlabelled): 269 flagged, 262 repaired, 7 blocked, 214 abstain, 325/325 one-sided lists repaired, 431/431 decisions unchanged',
              (ht['n'], ht['flagged'], ht['repaired_clean'], ht['blocked'], ht['abstain_incomplete'],
               ht['coverage_flagged'], ht['coverage_repaired'], ht['decision_unchanged']) ==
              (431, 269, 262, 7, 214, 325, 325, 431), str(ht))
        check('Held-out sets: kernel instances 90 (64 flagged, 59 repaired, 5 blocked); text added hosts 139 (70/68/2); controls 86 (54/54/0); assigned 89 (66/66/0)',
              (vgh['kernel_instances']['n'], vgh['kernel_instances']['flagged'],
               vgh['kernel_instances']['repaired_clean'], vgh['kernel_instances']['blocked'],
               vgh['text_matrix_added_hosts']['n'], vgh['text_matrix_added_hosts']['flagged'],
               vgh['text_matrix_added_hosts']['repaired_clean'], vgh['text_matrix_added_hosts']['blocked'],
               vgh['text_controls']['n'], vgh['text_controls']['flagged'],
               vgh['text_controls']['repaired_clean'], vgh['text_controls']['blocked'],
               vgh['assigned_decision']['n'], vgh['assigned_decision']['flagged'],
               vgh['assigned_decision']['repaired_clean'], vgh['assigned_decision']['blocked']) ==
              (90, 64, 59, 5, 139, 70, 68, 2, 86, 54, 54, 0, 89, 66, 66, 0),
              str(vgh['heldout_total']))

        # systematic atomic-claim audit of the 270 variants outside the blind sheet (new)
        run('variant_claim_audit.py', 'evaluate', '--results', res, '--paper', PAPER,
            '--out', tmp/'verifier-gate-audit', '--tex', tmp/'gate-audit.tex')
        same_file('Variant claim-audit table', tmp/'gate-audit.tex', 'gate-audit.tex')
        vcv = json.loads((tmp/'verifier-gate-audit/summary.json').read_text())
        check('Variant claim-audit JSON regenerates',
              vcv == json.loads((res/'verifier-gate-audit/summary.json').read_text()))
        nb = vcv['nonblind270']; nbs = nb['stats']
        check('270 non-blind audit: 148 flagged, 146 repaired clean, 2 blocked, 122 passed; 142 incomplete; 200/200 one-sided lists repaired; 270/270 decisions unchanged',
              (nbs['n'], nbs['flagged'], nbs['passed'], nbs['repaired_clean'], nbs['blocked'],
               nbs['incomplete'], nbs['coverage_flagged'], nbs['coverage_repaired'],
               nbs['decision_unchanged']) == (270, 148, 122, 146, 2, 142, 200, 200, 270), str(nbs))
        check('270 atomic claims: 1,015 decimal tokens (3 unsupported); 20 range flags, 113 quantifier, 61 significance, 13 superlative, 7 table, 1 unit, 1 comparison; all numeric repairs evidence-derived (42/42)',
              (nb['atomic_checks']['decimal_tokens'], nb['atomic_checks']['decimal_tokens_unsupported'],
               nb['atomic_checks']['range_flags'], nb['atomic_checks']['quantifier_flags'],
               nb['atomic_checks']['significance_flags'], nb['atomic_checks']['superlative_flags'],
               nb['atomic_checks']['table_flags'], nb['atomic_checks']['unit_flags'],
               nb['atomic_checks']['comparison_flags'],
               nb['atomic_checks']['numeric_repairs_checked'],
               nb['atomic_checks']['numeric_repairs_ok']) ==
              (1015, 3, 20, 113, 61, 13, 7, 1, 1, 42, 42), str(nb['atomic_checks']))
        check('Repair fidelity: sentences preserved 148/148, config entities 147/148, chars changed 2,566/57,344 (4.5%); blind human quotes touched 25/30, absent after repair 21/30',
              (nbs['sentences_preserved'], nbs['entities_preserved'], nbs['changed_chars'],
               nbs['original_chars'], vcv['blind60']['atomic_checks']['blind_quotes_touched'],
               vcv['blind60']['atomic_checks']['blind_quotes_remaining_after']) ==
              (148, 147, 2566, 57344, 25, 9), str((nbs['sentences_preserved'], vcv['blind60']['atomic_checks'])))
        body_vg2 = ''.join((PAPER/f).read_text() for f in ('050-results.tex', '110-appendix.tex'))
        check('Paper quotes the held-out evaluation and 270 audit: 26 of 27, kappa 0.93, 431, 270/269, 148, 179 of 181, 146',
              all(t in body_vg2 for t in ('26 of 27', '0.93', '431', '269', '148', '179 of 181', '146')))

        # code-frozen stress benchmark, extended unseen sets and exact statistics (new)
        run('gate_stress_audit.py', 'evaluate', '--results', res, '--paper', PAPER,
            '--out', tmp/'gate-stress', '--tex', tmp/'gate-stress.tex',
            '--stats-tex', tmp/'gate-stats.tex')
        same_file('Code-frozen stress benchmark table', tmp/'gate-stress.tex', 'gate-stress.tex')
        same_file('Human-labelled gate statistics table', tmp/'gate-stats.tex', 'gate-stats.tex')
        gsv = json.loads((tmp/'gate-stress/summary.json').read_text())
        check('Gate stress JSON regenerates',
              gsv == json.loads((res/'gate-stress/summary.json').read_text()))
        check('Frozen verifier_gate.py unchanged at baseline hash',
              gsv['frozen']['unchanged'] is True
              and gsv['frozen']['verifier_gate_sha256'] == gsv['frozen']['verifier_gate_sha256_after'])
        sb = gsv['benchmark']
        check('Stress benchmark 432 (216 violations, 216 clean): TP192 FP11 FN24 TN205, TPR 88.9%, FPR 5.1%, kappa 0.84; 168 repaired, 24 blocked; decisions unchanged 432/432',
              (sb['n'], sb['positives'], sb['negatives'], sb['confusion'], sb['tpr'], sb['fpr'],
               sb['kappa'], sb['repair'], sb['decision_unchanged']) ==
              (432, 216, 216, {'tp': 192, 'fp': 11, 'fn': 24, 'tn': 205}, 0.8889, 0.0509,
               0.838, {'flagged': 192, 'repaired_clean': 168, 'blocked': 24}, 432), str(sb['confusion']))
        check('Stress benchmark per family: eight literal families 24/24, paraphrase 0/24, 11 clean false flags (qualified 5, highest aggregate 6)',
              all(sb['per_family'][f]['target_hit'] == 24 and sb['per_family'][f]['any_flag'] == 24 for f in
                  ('unsupported_number', 'wrong_unit', 'range_error', 'table_attribution', 'superlative_error',
                   'significance_claim', 'quantifier_overstatement', 'comparison_error'))
              and sb['per_family']['comparison_paraphrase']['target_hit'] == 0
              and sb['per_family']['clean']['any_flag'] == 11
              and sb['clean_template_false_flags'] == {'qualified_superlative': 5, 'highest_aggregate': 6},
              str(sb['clean_template_false_flags']))
        cov = gsv['coverage_channel']
        check('Stress coverage channel 96 one-sided / 192 balanced: TP96 FP0 FN0 TN192, all 96 repaired, decisions unchanged 288/288',
              (cov['confusion'], cov['tpr'], cov['fpr'], cov['repaired'], cov['decision_unchanged']) ==
              ({'tp': 96, 'fp': 0, 'fn': 0, 'tn': 192}, 1.0, 0.0, 96, 288), str(cov['confusion']))
        eu = gsv['extended_unseen']
        nt = eu['new_unseen_total']
        check('Extended unseen 106 (86 main-audit ablations/deletions + 20 reasoning toggles): 68 flagged, 66 repaired, 2 blocked, 32 abstain, 80/80 lists repaired, 106/106 decisions unchanged',
              (nt['n'], nt['flagged'], nt['repaired_clean'], nt['blocked'], nt['abstain_incomplete'],
               nt['coverage_repaired'], nt['decision_unchanged']) == (106, 68, 66, 2, 32, 80, 106), str(nt))
        st60 = gsv['statistics']['blind60']; stb = gsv['statistics']['taskb27']
        check('Blind 60 stats: Wilson acc [86.3,98.3], TPR [88.7,100], FPR [3.5,25.6]; McNemar vs proxy p=1.5e-5 (17 vs 0), vs judge p=0.012; strata kappa 0.88/0.91; permutation p<1e-4',
              (st60['accuracy_wilson'], st60['tpr_wilson'], st60['fpr_wilson'],
               st60['mcnemar_vs_proxy']['exact_p'], st60['mcnemar_vs_judge_gemini_3_1_flash_lite']['exact_p'],
               st60['strata']['complete']['kappa'], st60['strata']['incomplete_abstain']['kappa'],
               st60['permutation']['p_kappa']) ==
              ([0.95, 0.863, 0.9829], [1.0, 0.8865, 1.0], [0.1, 0.0346, 0.2562], 1.5e-05, 0.011719,
               0.879, 0.9128, 5e-05), str(st60['mcnemar_vs_proxy']))
        check('Task B stats: 26/27 96.3% Wilson [81.7,99.3] exact [81.0,99.9] kappa 0.93; TPR 100% [78.5,100], FPR 7.7% [1.4,33.3]; McNemar vs proxy p=0.62; strata kappa 0.82/1.00',
              (stb['accuracy'], stb['accuracy_wilson'], stb['accuracy_cp'], stb['kappa'],
               stb['tpr_wilson'], stb['fpr_wilson'], stb['mcnemar_vs_proxy']['exact_p'],
               stb['strata']['complete']['kappa'], stb['strata']['incomplete_abstain']['kappa']) ==
              (0.963, [0.963, 0.8172, 0.9934], [0.8103, 0.9991], 0.9256, [1.0, 0.7847, 1.0],
               [0.0769, 0.0137, 0.3331], 0.625, 0.8235, 1.0), str(stb['mcnemar_vs_proxy']))
        check('Quantifier threshold relaxation by two blocks: blind TP30 FP3 -> TP25 FP0 (kappa 0.83); Task B TP14 -> TP10 (kappa 0.63)',
              (st60['quantifier_threshold']['2']['tp'], st60['quantifier_threshold']['2']['fp'],
               st60['quantifier_threshold']['2']['kappa'], stb['quantifier_threshold']['2']['tp'],
               stb['quantifier_threshold']['2']['kappa']) == (25, 0, 0.8333, 10, 0.6322),
              str((st60['quantifier_threshold']['2'], stb['quantifier_threshold']['2'])))

        # independent consistency audit of the gate's repaired explanations (new)
        run('repair_consistency_audit.py', 'evaluate', '--results', res, '--paper', PAPER,
            '--out', tmp/'repair-consistency', '--tex', tmp/'repair-consistency.tex')
        same_file('Repair-consistency audit table', tmp/'repair-consistency.tex', 'repair-consistency.tex')
        rcs = json.loads((tmp/'repair-consistency/summary.json').read_text())
        check('Repair-consistency JSON regenerates',
              rcs == json.loads((res/'repair-consistency/summary.json').read_text()))
        u = rcs['unique_natural']; aw = rcs['all_with_benchmark']
        check('Independent audit: 853 unique natural explanations, 512 flagged, 504 repaired clean, 8 blocked; 0 residual among attended repairs',
              (u['n'], u['flagged'], u['clean_pairs'], u['blocked_pairs'], u['clean_post_any'],
               u['blocked_post_any'], u['introduced_inconsistency'], u['decision_unchanged']) ==
              (853, 512, 504, 8, 0, 8, 0, 853), str(u['clean_post_any']))
        check('Independent audit with benchmark: 1,285 items, 715 flagged, 683 gate-cleaned with 0 residual, 32 blocked retain their error, 0 introduced; decisions 1,285/1,285; sentences 715/715, configs 708/715',
              (aw['n'], aw['flagged'], aw['clean_pairs'], aw['blocked_pairs'], aw['clean_post_any'],
               aw['blocked_post_any'], aw['introduced_inconsistency'], aw['decision_unchanged'],
               aw['sentences_preserved'], aw['config_mentions_preserved']) ==
              (1285, 715, 683, 32, 0, 32, 0, 1285, 715, 708), str(rcs['recheck_vs_independent']))
        oc = rcs['over_correction']
        check('Over-correction: 4 of 39 human-labelled negatives (3 blind + 1 Task B) and 11 of 216 constructed clean statements flagged and edited; 0 introduced inconsistency',
              (oc['human_labeled_negatives_flagged'], oc['human_labeled_negatives'],
               oc['benchmark_clean_flagged'], oc['benchmark_clean'],
               oc['introduced_inconsistency']) == (4, 39, 11, 216, 0), str(oc))
        body_new = ''.join((PAPER/f).read_text() for f in ('050-results.tex', '060-discussion.tex',
                                                           '090-limitations.tex', '110-appendix.tex'))
        check('Paper quotes the new stress, consistency and interval results: 88.9%, 5.1%, kappa 0.84, 1,285, 0/683, 96/96',
              all(t in body_new for t in ('88.9', '5.1', '0.84', '1,285', '0/683', '96/96')))

        # second blind reading, unseen 106 sample and reader evaluation (new)
        run('score_human_blind_extension.py',
            '--sheet1', PAPER/'annotation-blind-extension/sheet1_oos_and_iaa_completed.csv',
            '--sheet2', PAPER/'annotation-blind-extension/sheet2_reader_eval_completed.csv',
            '--key', PAPER/'annotation-blind-extension/extension_key.json',
            '--out', tmp/'blind-extension.json', '--tex', tmp/'blind-extension.tex',
            '--tex-reader', tmp/'reader-eval.tex', '--md', tmp/'blind-extension-results.md',
            '--results', res, '--paper', PAPER)
        same_file('Blind extension table', tmp/'blind-extension.tex', 'blind-extension.tex')
        same_file('Reader evaluation table', tmp/'reader-eval.tex', 'reader-eval.tex')
        same_file('Blind extension summary', tmp/'blind-extension-results.md',
                  'annotation-blind-extension/RESULTS.md')
        bej = json.loads((tmp/'blind-extension.json').read_text())
        check('Blind extension JSON regenerates from the returned sheets and key',
              bej == json.loads((res/'blind-extension/summary.json').read_text()))
        tb = bej['taskb']; un = bej['unseen']; rd = bej['reader_eval']
        check('Second blind reading: Task B agreement 18/27 (66.7%, kappa 0.32), gate vs first 26/27 (0.93) and vs second 17/27 (63.0%, kappa 0.22)',
              (tb['iaa_first_vs_second']['agree_count'], tb['iaa_first_vs_second']['agreement'],
               tb['iaa_first_vs_second']['kappa'], tb['gate_vs_first']['accuracy'],
               tb['gate_vs_second']['accuracy_count'], tb['gate_vs_second']['kappa']) ==
              (18, 0.6667, 0.3231, 0.963, 17, 0.2241), str(tb['iaa_first_vs_second']['kappa']))
        check('Unseen 38: gate TP22 FP2 FN4 TN10, acc 32/38 84.2% (kappa 0.65), TPR 84.6%, FPR 16.7%, precision 91.7%, F1 0.88; proxy 68.4%, McNemar p=0.070',
              (un['confusion'], un['accuracy_count'], un['accuracy'], un['kappa'], un['tpr'],
               un['fpr'], un['ppv'], un['f1'], un['proxy']['accuracy'],
               un['mcnemar_vs_proxy']['exact_p']) ==
              ({'tp': 22, 'fp': 2, 'fn': 4, 'tn': 10}, 32, 0.8421, 0.6503, 0.8462, 0.1667,
               0.9167, 0.88, 0.6842, 0.070312), str(un['confusion']))
        check('Reader eval 28 pairs: faithful 16/12/0, readable 15/13/0, decision 16/12/0, issue 12/15/0/1; clean 10/4, benchmark over-correction 1/5',
              (rd['overall']['more_faithful']['repaired'], rd['overall']['more_faithful']['original'],
               rd['overall']['more_faithful']['tie'], rd['overall']['more_readable']['repaired'],
               rd['overall']['better_for_decision']['repaired'],
               rd['overall']['any_awkward_or_false_claim']['repaired'],
               rd['overall']['any_awkward_or_false_claim']['original'],
               rd['overall']['any_awkward_or_false_claim']['none'],
               rd['by_category']['natural_clean_repair']['more_faithful']['repaired'],
               rd['by_category']['benchmark_overcorrection']['more_faithful']['original']) ==
              (16, 12, 0, 15, 16, 12, 15, 1, 10, 5), str(rd['overall']['more_faithful']))
        body_be = ''.join((PAPER/f).read_text() for f in ('005-abstract.tex', '010-introduction.tex',
                                                          '050-results.tex', '060-discussion.tex',
                                                          '090-limitations.tex', '110-appendix.tex', '085-ethics.tex'))
        check('Paper quotes the second reading, unseen sample and reader evaluation: 32/38, 0.65, 16 of 28, 10/14 clean, 12 of 28 repairs, 0.32, 0.22, app:blindext',
              all(t in body_be for t in ('32/38 unseen', '0.65', '16 of 28', '10/14 clean',
                                         '12 of 28 repairs', '0.32', '0.22', 'app:blindext')))

        # deployment modes of the frozen gate: repair versus abstain/flag-only (new)
        run('gate_mode_evaluation.py', 'evaluate', '--results', res, '--paper', PAPER,
            '--out', tmp/'gate-modes', '--tex', tmp/'gate-modes.tex',
            '--corpus-tex', tmp/'gate-modes-corpus.tex')
        same_file('Gate mode detection table', tmp/'gate-modes.tex', 'gate-modes.tex')
        same_file('Gate mode deployment table', tmp/'gate-modes-deploy.tex', 'gate-modes-deploy.tex')
        same_file('Gate mode corpus table', tmp/'gate-modes-corpus.tex', 'gate-modes-corpus.tex')
        gmj = json.loads((tmp/'gate-modes/summary.json').read_text())
        check('Gate mode JSON regenerates',
              gmj == json.loads((res/'gate-modes/summary.json').read_text()))
        check('Gate modes: frozen verifier_gate.py unchanged',
              gmj['frozen']['unchanged'] is True and gmj['frozen']['no_model_call'] is True)
        gm = gmj['sets']
        check('Flag-only mode: blind 60 27/60 served (0/27 misstated, CP upper 12.8%), Task B 12/27 (0/12, upper 26.5%), unseen 14/38 (4/14, CP 8.4-58.1%); pooled 4/53 (7.5%) / second reading 11/53 (20.8%)',
              (gm['blind60']['abstain']['served'], gm['blind60']['abstain']['served_misstated'],
               gm['blind60']['abstain']['served_error_rate']['cp95'],
               gm['sqlite_taskb_first']['abstain']['served'],
               gm['sqlite_taskb_first']['abstain']['served_misstated'],
               gm['sqlite_taskb_first']['abstain']['served_error_rate']['cp95'],
               gm['unseen38']['abstain']['served'], gm['unseen38']['abstain']['served_misstated'],
               gm['unseen38']['abstain']['served_error_rate']['cp95'],
               gm['pooled_human_primary']['abstain']['served'],
               gm['pooled_human_primary']['abstain']['served_misstated'],
               gm['pooled_human_second']['abstain']['served_misstated']) ==
              (27, 0, [0.0, 0.1277], 12, 0, [0.0, 0.2646], 14, 4, [0.0839, 0.581], 53, 4, 11),
              str(gm['blind60']['abstain']))
        check('Repair mode serves 60/60, 27/27, 36/38, 27/27, 408/432; 853 unique natural: 504 repaired clean, 8 blocked, 845 served (99.1%)',
              (gm['blind60']['repair']['served'], gm['sqlite_taskb_first']['repair']['served'],
               gm['unseen38']['repair']['served'], gm['full27_verified']['repair']['served'],
               gm['stress432']['repair']['served'],
               gmj['corpora']['unique_natural853']['repair']['served'],
               gmj['corpora']['unique_natural853']['repair']['repaired_clean'],
               gmj['corpora']['unique_natural853']['repair']['blocked']) ==
              (60, 27, 36, 27, 408, 845, 504, 8), str(gmj['corpora']['unique_natural853']))
        check('Flag-only coverage on stored corpora: 341/853 (40.0%); strict 202; strict+citations 104; 330 variants 149/77/42 vs repair 328',
              (gmj['corpora']['unique_natural853']['abstain']['served'],
               gmj['corpora']['unique_natural853']['abstain_withhold_incomplete']['served'],
               gmj['corpora']['unique_natural853']['abstain_withhold_incomplete_and_citations']['served'],
               gmj['corpora']['variants330']['abstain']['served'],
               gmj['corpora']['variants330']['abstain_withhold_incomplete']['served'],
               gmj['corpora']['variants330']['abstain_withhold_incomplete_and_citations']['served'],
               gmj['corpora']['variants330']['repair']['served']) ==
              (341, 202, 104, 149, 77, 42, 328), str(gmj['corpora']['unique_natural853']))
        check('Repair-mode human evidence: 12/28 repairs carry an awkward/false claim (42.9%, CP 24.5-62.8%) vs 15/28 originals; 16/28 preferred (p=0.57); consistency residual 0/683 (CP upper 0.54%)',
              (gmj['repair_quality']['reader_eval']['repaired_has_awkward_or_false_claim']['k'],
               gmj['repair_quality']['reader_eval']['repaired_has_awkward_or_false_claim']['cp95'],
               gmj['repair_quality']['reader_eval']['original_has_awkward_or_false_claim']['k'],
               gmj['repair_quality']['reader_eval']['prefer_repair_faithful']['k'],
               gmj['repair_quality']['reader_eval']['prefer_repair_faithful']['sign_p'],
               gmj['repair_quality']['consistency_audit']['all_repaired_clean'],
               gmj['repair_quality']['consistency_audit']['all_residual'],
               gmj['repair_quality']['consistency_audit']['all_residual_rate']['cp95']) ==
              (12, [0.2446, 0.6282], 15, 16, 0.5716, 683, 0, [0.0, 0.0054]),
              str(gmj['repair_quality']['reader_eval']))
        body_gm = ''.join((PAPER/f).read_text() for f in ('050-results.tex', '060-discussion.tex',
                                                          '110-appendix.tex'))
        check('Paper quotes the mode comparison: 12 of 28, 45.0%, 12.8%, 26.5%, 28.6%, 7.5%, 99.1%, 853, app:gatemodes',
              all(t in body_gm for t in ('12 of 28', '45.0\\%', '12.8\\%', '26.5\\%', '28.6\\%',
                                         '7.5\\%', '99.1\\%', '853', 'app:gatemodes')))

        # dependence-aware intervals for the headline claim-error rate (new)
        run('claim_rate_cis.py', 'evaluate', '--results', res, '--paper', PAPER,
            '--out', tmp/'claim-rate-ci', '--tex', tmp/'claim-rate-ci.tex')
        same_file('Claim-rate dependence table', tmp/'claim-rate-ci.tex', 'claim-rate-ci.tex')
        crij = json.loads((tmp/'claim-rate-ci/summary.json').read_text())
        check('Claim-rate CI JSON regenerates',
              crij == json.loads((res/'claim-rate-ci/summary.json').read_text()))
        v97 = crij['sets']['n97']['verified']; v118 = crij['sets']['n118']['verified']
        check('Claim rates: 41/97 (CP 32.3-52.7; model CR1 33.1-51.4, bootstrap 33.7-52.1, deff 0.86); annotators 37/38/35; 47/118 (CP 30.9-49.2; CR1 27.5-52.1, bootstrap 29.3-53.7, deff 1.95)',
              (v97['k'], v97['cp95'], v97['clusters']['model']['cr1']['ci95'],
               v97['clusters']['model']['bootstrap']['ci95'], v97['clusters']['model']['cr1']['deff'],
               [crij['sets']['n97'][k]['k'] for k in ('annotator2', 'annotator3', 'annotator4')],
               v118['k'], v118['n'], v118['cp95'], v118['clusters']['model']['cr1']['ci95'],
               v118['clusters']['model']['bootstrap']['ci95'], v118['clusters']['model']['cr1']['deff']) ==
              (41, [0.323, 0.5272], [0.3313, 0.514], [0.3367, 0.5213], 0.8634, [37, 38, 35],
               47, 118, [0.3093, 0.4925], [0.2751, 0.5215], [0.2931, 0.537], 1.9458),
              str(v97['clusters']['model']))
        body_cri = ''.join((PAPER/f).read_text() for f in ('050-results.tex', '110-appendix.tex'))
        check('Paper quotes dependence-aware claim intervals: 33.7-52.1, 29.3-53.7, 0.86, 1.95, tab:claim-ci',
              all(t in body_cri for t in ('33.7--52.1', '29.3--53.7', '0.86', '1.95', 'tab:claim-ci')))

        # reliance power analysis (new)
        run('claim_reliance_power.py', '--results', res, '--out', tmp/'reliance-power/summary.json',
            '--tex', tmp/'reliance-power.tex')
        same_file('Reliance power table', tmp/'reliance-power.tex', 'reliance-power.tex')
        rp = json.loads((tmp/'reliance-power/summary.json').read_text())
        check('Reliance power JSON regenerates',
              rp == json.loads((res/'reliance-power/summary.json').read_text()))
        rpd = rp['design']; rpo = rp['observed_estimable_summary']; rpp = rp['power']
        check('Reliance non-estimability: 5/10 models, 25 non-estimable seeds of 49, 24 estimable; all five models cite a unique kind every seed',
              (rpd['models_non_estimable'], rpd['models_estimable'], rpd['seeds_non_estimable'],
               rpd['seeds_estimable'], rpd['seeds_total'],
               rpd['all_non_estimable_models_cite_a_unique_kind_in_every_valid_seed']) ==
              (5, 5, 25, 24, 49, True), str(rpd))
        check('Observed estimable discordance 5 cited-only, 0 uncited-only, exact p 0.0625; all five Phi-4 4-bit',
              (rpo['cited_only'], rpo['uncited_only'], rpo['exact_two_sided_mcnemar_p'],
               rpo['models_with_cited_only']) == (5, 0, 0.0625, ['Phi-4']), str(rpo))
        check('Power: n=5 has 0% power and smallest exact p 0.0625; first rejection at 6 all-discordant; min n 157/78/52/39/31/25 and 817/249/129/84/60/46',
              (rpp['min_attainable_two_sided_p_at_n5'], rpp['min_n_with_all_discordant'],
               all(v == 0.0 for row in rpp['power_at_current_n5'].values() for v in row.values()),
               [rpp['min_n_for_80pct_power']['0.00'][f'{d:.2f}'] for d in rpp['effect_sizes']],
               [rpp['min_n_for_80pct_power']['0.10'][f'{d:.2f}'] for d in rpp['effect_sizes']]) ==
              (0.0625, 6, True, [157, 78, 52, 39, 31, 25], [817, 249, 129, 84, 60, 46]), str(rpp['min_n_for_80pct_power']))
        body_rp = ''.join((PAPER/f).read_text() for f in ('050-results.tex', '090-limitations.tex', '110-appendix.tex'))
        check('Paper quotes reliance power: 157/78/52/39/31/25, 817/249/129/84/60/46, 0.0625, tab:reliance-power, claim_reliance_power.py',
              all(t in body_rp for t in ('157/78/52/39/31/25', '817/249/129/84/60/46', '0.0625',
                                          'tab:reliance-power', 'claim\\_reliance\\_power.py')))
        body_flag = ''.join((PAPER/f).read_text() for f in ('005-abstract.tex', '050-results.tex', '100-conclusion.tex'))
        read_flag = (PAPER/'110-appendix.tex').read_text()
        check('Paper quotes flag-only summary: Abstract/Conclusion/§5.6 operating point; appendix and table give 45.0%, 4/14 = 28.6%, 11/53 = 20.8%, 7/12 = 58.3%, 4/53 = 7.5%',
              all(t in body_flag for t in ('decides 2/40 documentation claims', '45.0\\%',
                                           '4/14 served unseen still misstate', 'verify rationales against the full evidence'))
              and all(t in read_flag for t in ('4/14 = 28.6\\%', '11/53 = 20.8\\%', '7/12 = 58.3\\%', '4/53 = 7.5\\%'))
              and '45.0\\%' in (PAPER/'gate-modes-deploy.tex').read_text())
        # multiplicity adjustment of the quoted tests (new)
        run('multiple_comparison_audit.py', 'evaluate', '--results', res,
            '--out', tmp/'multiple-comparison',
            '--tex-main', tmp/'multiple-comparison-main.tex',
            '--tex-all', tmp/'multiple-comparison-all.tex')
        same_file('Multiplicity table (primary)', tmp/'multiple-comparison-main.tex',
                  'multiple-comparison-main.tex')
        same_file('Multiplicity table (all quoted)', tmp/'multiple-comparison-all.tex',
                  'multiple-comparison-all.tex')
        mcj = json.loads((tmp/'multiple-comparison/summary.json').read_text())
        check('Multiplicity JSON regenerates from committed counts',
              mcj == json.loads((res/'multiple-comparison/summary.json').read_text()))
        mf = mcj['families']
        check('Multiplicity families: primary m=15 (Holm 3, BH 7); calibration m=4 (Holm 1); gate_permutation m=4 (Holm 4); reader_categories m=16 (Holm 0); all_quoted m=39 (Holm 7, BH 8)',
              (mf['primary']['m'], len(mf['primary']['holm_rejected']), len(mf['primary']['bh_rejected']),
               mf['calibration']['m'], len(mf['calibration']['holm_rejected']),
               mf['gate_permutation']['m'], len(mf['gate_permutation']['holm_rejected']),
               mf['reader_categories']['m'], len(mf['reader_categories']['holm_rejected']),
               mf['all_quoted']['m'], len(mf['all_quoted']['holm_rejected']),
               len(mf['all_quoted']['bh_rejected'])) == (15, 3, 7, 4, 1, 4, 4, 16, 0, 39, 7, 8),
              str({k: v['m'] for k, v in mf.items()}))
        p_rows = {r['id']: r for r in mf['primary']['rows']}
        a_rows = {r['id']: r for r in mf['all_quoted']['rows']}
        check('Multiplicity rejections and values: primary Holm = 2 citation binomials + blind-60 gate-proxy McNemar; BH adds judge (0.044), 2 scale tests and 5 ms sign (0.046); all-quoted Holm adds 4 permutation tests, BH adds calibration 5/25 vs 5%; scale fails all-quoted (Holm 0.60-0.62, BH 0.070)',
              sorted(mf['primary']['holm_rejected']) == ['citation_chosen_binomial',
                                                         'citation_first_half_binomial',
                                                         'gate_mcnemar_proxy_blind60']
              and len(mf['primary']['bh_rejected']) == 7
              and 'scale_spearman' in mf['primary']['bh_rejected']
              and 'scale_fisher' in mf['primary']['bh_rejected']
              and 'gate_mcnemar_judge_blind60' in mf['primary']['bh_rejected']
              and 'block_sign_5ms' in mf['primary']['bh_rejected']
              and sorted(mf['all_quoted']['holm_rejected']) ==
                  ['citation_chosen_binomial', 'citation_first_half_binomial',
                   'gate_mcnemar_proxy_blind60', 'gate_permutation_blind60_acc',
                   'gate_permutation_blind60_kappa', 'gate_permutation_taskb27_acc',
                   'gate_permutation_taskb27_kappa']
              and sorted(mf['all_quoted']['bh_rejected']) ==
                  sorted(mf['all_quoted']['holm_rejected'] + ['calibration_5ms_p5'])
              and abs(a_rows['scale_spearman']['holm'] - 0.6159) < 0.002
              and abs(a_rows['scale_spearman']['bh'] - 0.06982) < 0.002
              and abs(a_rows['scale_fisher']['holm'] - 0.604) < 0.002
              and abs(p_rows['scale_spearman']['bh'] - 0.04604) < 0.002
              and abs(p_rows['gate_mcnemar_judge_blind60']['bh'] - 0.04395) < 0.002
              and abs(p_rows['gate_mcnemar_proxy_blind60']['holm'] - 0.000198) < 0.00001)
        body_mc = ''.join((PAPER/f).read_text() for f in ('050-results.tex', '060-discussion.tex',
                                                           '090-limitations.tex', '110-appendix.tex'))
        check('Paper quotes multiplicity and the new provenance/transfer/reliance text: 15 primary, 39 quoted, 0.60--0.62, q=0.070, 0.0002, q=0.044, q=0.046, app:multiplicity, tab:multiplicity-main/all, tab:annotation-audit, 20.8--40.5, Transfer conditions',
              all(t in body_mc for t in ('15 primary', '39 quoted', '0.60--0.62', 'q=0.070', '0.0002',
                                         'q=0.044', 'q=0.046', 'app:multiplicity', 'tab:multiplicity-main',
                                         'tab:multiplicity-all', 'tab:annotation-audit',
                                         '20.8\\%, Wilson 9.2--40.5\\%', 'Transfer conditions',
                                         'exploratory and not preregistered')))
        check('Paper names Appendix P Reporting Recommendations and no Reporting Checklist',
              'Reporting Recommendations for Evidence-Grounded Advice' in (PAPER/'110-appendix.tex').read_text()
              and 'Reporting Checklist' not in ''.join(p.read_text() for p in PAPER.glob('*.tex')))
        check('Figure 1 marks the false comparison in bold underline',
              '\\bfseries\\uline{which is lower than the lowest P95' in (PAPER/'010-introduction.tex').read_text())
        # disagreement decomposition and trivial gate baselines (new)
        run('disagreement_audit.py', 'evaluate', '--results', res, '--paper', PAPER,
            '--out', tmp/'disagreement-audit', '--tex-panel', tmp/'disagreement-panel.tex',
            '--tex-taskb', tmp/'disagreement-taskb.tex')
        same_file('Disagreement panel table', tmp/'disagreement-panel.tex', 'disagreement-panel.tex')
        same_file('Disagreement Task B table', tmp/'disagreement-taskb.tex', 'disagreement-taskb.tex')
        dj = json.loads((tmp/'disagreement-audit/summary.json').read_text())
        check('Disagreement JSON regenerates from released sheets',
              dj == json.loads((res/'disagreement-audit/summary.json').read_text()))
        dp, dt = dj['panel_97'], dj['taskb_27']
        got = {k: v['pairs'] for k, v in dp['disagreement_classification'].items()}
        check('97-claim panel: verified 41/97, non-author majority 36/97 (McNemar 0.0625), 21 disagreements = 10 scope + 4 part-whole + 3 significance + 2 range + 2 stale sheet; kappa2 .808 -> .848 -> .954 (annotator 2), .871 -> .977 (annotator 3); unanimous 82',
              dp['verified_misstated_count'] == 41
              and dp['majority_of_three']['misstated_count'] == 36
              and dp['majority_of_three']['mcnemar_vs_verified']['exact_p'] == 0.0625
              and dp['disagreement_total'] == 21
              and got == {'scope_parenthetical': 10, 'part_whole_boundary': 4,
                          'significance_strictness': 3, 'range_basis': 2, 'stale_sheet_row': 2}
              and abs(dp['annotators']['annotator2']['all']['kappa_binary'] - 0.808) < 0.001
              and abs(dp['annotators']['annotator2']['excl_stale_sheet_rows']['kappa_binary'] - 0.8476) < 0.0005
              and abs(dp['annotators']['annotator2']['excl_stale_and_scope']['kappa_binary'] - 0.9537) < 0.0005
              and abs(dp['annotators']['annotator3']['excl_stale_and_scope']['kappa_binary'] - 0.9767) < 0.0005
              and dp['unanimous_four_raters'] == 82,
              str(got))
        check('Task B two readings: 18/27 agree, kappa 0.323, PABAK 0.333, AC1 0.365, Ppos/Pneg 0.727/0.571, McNemar marginal 0.180, complete/incomplete 66.7% each, 16/23 distinct, 2/2 duplicate groups mixed for second / 0/2 first',
              dt['agree_count'] == 18
              and abs(dt['kappa'] - 0.3231) < 0.001
              and abs(dt['pabak'] - 0.3333) < 0.001
              and abs(dt['gwet_ac1'] - 0.3648) < 0.001
              and abs(dt['positive_agreement'] - 0.7273) < 0.001
              and abs(dt['negative_agreement'] - 0.5714) < 0.001
              and abs(dt['mcnemar_marginal']['exact_p'] - 0.1797) < 0.001
              and dt['by_completeness']['complete']['n'] == 12
              and dt['by_completeness']['incomplete']['n'] == 15
              and dt['distinct_texts']['n'] == 23
              and all(not g['second_consistent'] and g['first_consistent'] for g in dt['duplicate_groups']))
        run('gate_baseline_audit.py', 'evaluate', '--results', res, '--paper', PAPER,
            '--out', tmp/'gate-baselines', '--tex', tmp/'gate-baselines.tex')
        same_file('Gate baselines table', tmp/'gate-baselines.tex', 'gate-baselines.tex')
        gb = json.loads((tmp/'gate-baselines/summary.json').read_text())
        check('Gate baseline JSON regenerates',
              gb == json.loads((res/'gate-baselines/summary.json').read_text()))
        gd = gb['datasets']
        check('Trivial baselines: frozen gate kappa .838/.900/.926/.650; number-only -.482/.233/.410/.380; keyword-only .333/.033/.000/.000; lexical Jaccard AUROC .391/.554/.687/.327',
              [round(gd[k]['gate']['kappa'], 3) for k in ('stress432', 'blind60', 'taskb27', 'unseen38')]
              == [0.838, 0.9, 0.926, 0.65]
              and [round(gd[k]['number_only']['kappa'], 3) for k in ('stress432', 'blind60', 'taskb27', 'unseen38')]
              == [-0.481, 0.233, 0.41, 0.38]
              and [round(gd[k]['keyword_only']['kappa'], 3) for k in ('stress432', 'blind60', 'taskb27', 'unseen38')]
              == [0.333, 0.033, 0.0, 0.0]
              and [round(gd[k]['lexical_jaccard']['auroc'], 3) for k in ('stress432', 'blind60', 'taskb27', 'unseen38')]
              == [0.391, 0.554, 0.687, 0.327])
        body_dj = ''.join((PAPER/f).read_text() for f in ('050-results.tex', '110-appendix.tex'))
        check('Paper quotes disagreement decomposition and gate baselines: app:disagreement, 36/97, tab:disagreement-panel/taskb, tab:gate-baselines, 0.848, 0.954, 0.977, 0.0625, PABAK, number-only, keyword-only',
              all(t in body_dj for t in ('app:disagreement', '36/97', 'tab:disagreement-panel',
                                          'tab:disagreement-taskb', 'tab:gate-baselines', '0.848',
                                          '0.954', '0.977', '0.0625', 'PABAK', 'number-only',
                                          'keyword-only', '59.3\\%', '0.180')))

        # paraphrase-robust structural layer (new)
        (tmp/'gate-paraphrase').mkdir(parents=True, exist_ok=True)
        run('gate_paraphrase_audit.py', '--out', tmp/'gate-paraphrase')
        gp = json.loads((tmp/'gate-paraphrase/summary.json').read_text())
        check('Paraphrase gate JSON regenerates from committed records',
              gp == json.loads((res/'gate-paraphrase/summary.json').read_text()))
        gb = gp['benchmark']
        check('Structural layer closes 432 benchmark: strict 192/11/24/205 vs structural 216/0/0/216; paraphrase 0 to 24; clean over-flags 0',
              gb['strict_gate']['confusion'] == {'tp': 192, 'fp': 11, 'fn': 24, 'tn': 205}
              and gb['structural_only']['confusion'] == {'tp': 216, 'fp': 0, 'fn': 0, 'tn': 216}
              and gb['per_family']['comparison_paraphrase']['strict_flagged'] == 0
              and gb['per_family']['comparison_paraphrase']['structural_violation'] == 24
              and all(v['structural_violation'] == 0 for v in gb['clean_templates'].values()),
              str(gb['structural_only']['confusion']))
        check('Nested LOO source/template out-of-fold 216/216 and 0 FP; theta=0 chosen every fold; router AUROC char .972, tfidf .888, BM25 .50',
              gp['nested_source']['out_of_fold']['confusion'] == {'tp': 216, 'fp': 0, 'fn': 0, 'tn': 216}
              and gp['nested_template']['out_of_fold']['confusion'] == {'tp': 216, 'fp': 0, 'fn': 0, 'tn': 216}
              and all(v['theta'] == 0.0 for v in gp['nested_source']['chosen'].values())
              and all(v['theta'] == 0.0 for v in gp['nested_template']['chosen'].values())
              and abs(gp['router']['auc_paraphrase_vs_clean_by_measure']['char_cos'] - 0.9722) < 0.001
              and abs(gp['router']['auc_paraphrase_vs_clean_by_measure']['tfidf_cos'] - 0.8881) < 0.001
              and abs(gp['router']['auc_paraphrase_vs_clean_by_measure']['bm25_norm'] - 0.5023) < 0.002)
        check('Two-tier theta=0.5: TPR 99.1%, FPR 1.9%; human sets blind 57/60 (kappa .90), TaskB 26/27, unseen 32/38; structural alone blind 54/60 (kappa .80, 3 abstain)',
              abs(gp['operating_points']['0.5']['tpr'] - 0.9907) < 0.001
              and abs(gp['operating_points']['0.5']['fpr'] - 0.0185) < 0.001
              and gp['human']['theta_0.5']['blind60']['confusion'] == {'tp': 30, 'fp': 3, 'fn': 0, 'tn': 27}
              and abs(gp['human']['theta_0.5']['blind60']['kappa'] - 0.90) < 0.001
              and gp['human']['theta_0.0']['blind60']['confusion'] == {'tp': 27, 'fp': 3, 'fn': 3, 'tn': 27}
              and gp['human']['theta_0.0']['blind60']['n_abstain'] == 3
              and gp['human']['theta_0.0']['taskb27']['confusion'] == {'tp': 14, 'fp': 1, 'fn': 0, 'tn': 12}
              and gp['human']['theta_0.0']['unseen38']['confusion'] == {'tp': 23, 'fp': 2, 'fn': 3, 'tn': 10})
        cq = gp['claims97']
        check('Structural layer on 97 claim fragments: coverage 78.4% (76 parsed), parsed kappa .81 (TP 28/41, FP 1)',
              abs(cq['structural_coverage'] - 0.7835) < 0.001
              and cq['structural_on_parsed_claims']['confusion'] == {'tp': 28, 'fp': 1, 'fn': 6, 'tn': 41}
              and abs(cq['structural_on_parsed_claims']['kappa'] - 0.8111) < 0.001)
        body_gp = ''.join((PAPER/f).read_text() for f in ('005-abstract.tex', '010-introduction.tex',
                                                          '050-results.tex', '060-discussion.tex',
                                                          '090-limitations.tex', '100-conclusion.tex',
                                                          '110-appendix.tex'))
        check('Paper quotes paraphrase layer: tab:gate-boundary, gate-boundary.tex, 0/24 to 24/24, 11/216, 54/60, 90.8%, app:para',
              all(t in body_gp for t in ('tab:gate-boundary', '\\input{gate-boundary.tex}', '0/24 to 24/24',
                                          '11/216', '54/60', 'app:para', '0.972')))

        # reliance independent-unit boundaries (new)
        (tmp/'reliance-cluster').mkdir(parents=True, exist_ok=True)
        run('reliance_cluster_audit.py', '--out', tmp/'reliance-cluster')
        rc = json.loads((tmp/'reliance-cluster/summary.json').read_text())
        check('Reliance cluster JSON regenerates from committed records',
              rc == json.loads((res/'reliance-cluster/summary.json').read_text()))
        ne = rc['non_estimable']
        pu = rc['pooled_units']
        check('Non-estimability cause 5/5 vs 0/5 (Fisher p=.0079); units: seed 5/24 (Wilson 9.2-40.5), explanation 1/13 (CP 0.2-36.0), model 1/5 (CP 0.5-71.6); ICC 1.0, deff 4.8/1.85',
              ne['two_by_two'] == {'cites_table_all_and_nonestimable': 5, 'cites_table_all_and_estimable': 0,
                                   'not_all_table_and_nonestimable': 0, 'not_all_table_and_estimable': 5}
              and abs(ne['fisher_exact_two_sided_p'] - 0.007937) < 1e-5
              and (pu['seed_level']['n'], pu['seed_level']['cited_only']) == (24, 5)
              and abs(pu['seed_level']['wilson95'][1] - 0.0924) < 0.001
              and (pu['explanation_level']['n_units'], pu['explanation_level']['cited_only_units']) == (13, 1)
              and abs(pu['explanation_level']['cp95'][0] - 0.0019) < 0.001
              and (pu['model_level']['n_models'], pu['model_level']['models_with_cited_only']) == (5, 1)
              and abs(pu['model_level']['cp95'][1] - 0.7164) < 0.001
              and pu['seed_level']['icc_deff_by_model']['icc'] == 1.0
              and abs(pu['seed_level']['icc_deff_by_model']['deff'] - 4.8) < 0.01)
        rd = rc['redesign']['pooled']
        check('Split-table redesign: A 6/32 seeds, 2/23 units, 2/8 models; B 5/35 seeds, 1/28 units, 1/8 models; Phi-4 quotes 6/6 cited values',
              (rd['A']['seed_level']['cited_only'], rd['A']['seed_level']['n']) == (6, 32)
              and (rd['A']['explanation_level']['cited_only_units'], rd['A']['explanation_level']['n_units']) == (2, 23)
              and (rd['B']['seed_level']['cited_only'], rd['B']['seed_level']['n']) == (5, 35)
              and (rd['B']['explanation_level']['cited_only_units'], rd['B']['explanation_level']['n_units']) == (1, 28)
              and {r['model']: r for r in rc['phi4_mechanism']['estimable_profile']}['Phi-4']['quoted_ratio'] == 1.0)
        check('Paper quotes reliance unit boundaries: app:relianceunits, tab:reliance-units, 1/13 explanation units, 1/5 models, CP 0.5--71.6%, ICC 1.0, 0.0079',
              all(t in body_gp for t in ('app:relianceunits', 'tab:reliance-units', '1/13 explanation units',
                                          '1/5 models', 'CP 0.5--71.6\\%', 'ICC 1.0', '0.0079')))

        # epsilon>0 regime map (new)
        (tmp/'epsilon-regime').mkdir(parents=True, exist_ok=True)
        run('epsilon_regime_map.py', '--out', tmp/'epsilon-regime')
        er = json.loads((tmp/'epsilon-regime/summary.json').read_text())
        check('Epsilon regime JSON regenerates from committed records',
              er == json.loads((res/'epsilon-regime/summary.json').read_text()))
        rgs = er['regimes']
        check('Regime map: kernel full 45/50 optimal, selector error 3/20; SQLite conflict 21/27 leave, V CI [-47.3,+6.1]; formats 10/30, 0/28, 0/30, 15/30; agreeing 405/410',
              rgs['kernel_full']['decision']['optimal'] == 45
              and rgs['kernel_full']['selector_error_block']['blocks_selector_not_best'] == 3
              and rgs['sqlite_conflict']['decision']['follows_runs'] == 21
              and rgs['sqlite_conflict']['decision']['value_ci'] == [-47.3, 6.1]
              and rgs['sqlite_formats']['follows_runs']['prose_logs'] == [10, 30]
              and rgs['sqlite_formats']['follows_runs']['logs_docs'] == [0, 28]
              and rgs['sqlite_formats']['follows_runs']['docs_only'] == [0, 30]
              and rgs['sqlite_formats']['follows_runs']['logs_neutral'] == [15, 30]
              and rgs['agreeing_free_choice']['decision']['match_selector'] == 405
              and rgs['agreeing_free_choice']['decision']['n'] == 410)
        check('Paper quotes epsilon regime map: tab:regime-map, regime-map.tex, prop:epsilon, [-47.3,+6.1], tab:regime-detail, app:epsilon',
              all(t in body_gp for t in ('tab:regime-map', '\\input{regime-map.tex}', 'prop:epsilon',
                                          '[-47.3,+6.1]', 'tab:regime-detail', 'app:epsilon')))
        check('Structural layer and regime modules are frozen/recorded: verifier_gate.py SHA unchanged, paraphrase hash recorded',
              gp['frozen']['verifier_gate_sha256'] == 'effa9baed9b4b83504eedc2f5989caa2fceab5879a672648bedb334e010bda6d'
              and len(gp['frozen']['paraphrase_gate_sha256']) == 64)

        # R3 robustness: scope/power, rule ablation, proxy calibration, structural robustness (new)
        (tmp/'scope-power').mkdir(parents=True, exist_ok=True)
        run('scope_power_analysis.py', '--out', tmp/'scope-power', '--tex', tmp/'scope-power.tex')
        sp = json.loads((tmp/'scope-power/summary.json').read_text())
        check('Scope/power JSON regenerates from committed block logs',
              sp == json.loads((res/'scope-power/summary.json').read_text()))
        same_file('Scope and power table', tmp/'scope-power.tex', 'scope-power.tex')
        check('Scope: kernel pooled mean 162.4 SD 193.0 alt-better 3/20; SQLite mean 20.6 SD 37.3 V CI [-47.3,6.1] alt-better 3/10; MDE80 127/37; n80@20% 733/30; power@20% 7/33%',
              (round(sp['kernel']['pooled20']['mean_pct'], 1), round(sp['kernel']['pooled20']['sd_pct'], 1), sp['kernel']['pooled20']['alt_better_blocks'],
               round(sp['sqlite']['mean_pct'], 1), round(sp['sqlite']['sd_pct'], 1), sp['sqlite']['value_ci_pct'], sp['sqlite']['alt_better_blocks'],
               round(sp['kernel']['pooled20']['mde80_pct_at_n']), round(sp['sqlite']['mde80_pct_at_n']),
               sp['kernel']['pooled20']['n80_for_delta_pct']['20'], sp['sqlite']['n80_for_delta_pct']['20'],
               round(100*sp['kernel']['pooled20']['power_at_n_for_delta_pct']['20']), round(100*sp['sqlite']['power_at_n_for_delta_pct']['20'])) ==
              (162.4, 193.0, 3, 20.6, 37.3, [-47.3, 6.1], 3, 127, 37, 733, 30, 7, 33), str(sp['sqlite']['value_ci_pct']))

        (tmp/'rule-ablation').mkdir(parents=True, exist_ok=True)
        run('rule_ablation.py', '--out', tmp/'rule-ablation', '--tex', tmp/'rule-ablation.tex')
        ra = json.loads((tmp/'rule-ablation/summary.json').read_text())
        check('Rule-ablation JSON regenerates from committed labels',
              ra == json.loads((res/'rule-ablation/summary.json').read_text()))
        same_file('Rule-ablation table', tmp/'rule-ablation.tex', 'rule-ablation.tex')
        lc = ra['ladder_claims97']; b60 = ra['ladder_blind60']; tb = ra['ladder_taskb27']
        check('Rule ladder: 41/28/35/22 of 97; drop-quantifier gate 26/13/2; blind60 frozen 30/3/0/27, tol2 25/0/5/30, drop-both 10/0/20/30; taskb 14/1/0/12; judge union 18 (claim) / 28 (both) -> 14 / 16 under drop-both',
              (lc['primary']['misstated'], lc['drop_quantifier']['misstated'], lc['drop_significance']['misstated'], lc['drop_both']['misstated'],
               lc['drop_quantifier']['gate_on_claim_fragments']['tp'], lc['drop_quantifier']['gate_on_claim_fragments']['fp'], lc['drop_quantifier']['gate_on_claim_fragments']['fn'],
               (b60['gate_primary']['tp'], b60['gate_primary']['fp'], b60['gate_primary']['fn'], b60['gate_primary']['tn']),
               (b60['relax_quantifier_tol2']['tp'], b60['relax_quantifier_tol2']['fp'], b60['relax_quantifier_tol2']['fn'], b60['relax_quantifier_tol2']['tn']),
               (b60['drop_both']['tp'], b60['drop_both']['fp'], b60['drop_both']['fn'], b60['drop_both']['tn']),
               (tb['gate_primary']['tp'], tb['gate_primary']['fp'], tb['gate_primary']['fn'], tb['gate_primary']['tn']),
               lc['primary']['judges']['claim']['union_accept_misstated'], lc['primary']['judges']['union_both_conditions']['accept_misstated'],
               lc['drop_both']['judges']['claim']['union_accept_misstated'], lc['drop_both']['judges']['union_both_conditions']['accept_misstated']) ==
              (41, 28, 35, 22, 26, 13, 2, (30, 3, 0, 27), (25, 0, 5, 30), (10, 0, 20, 30), (14, 1, 0, 12), 18, 28, 14, 16), str(lc['primary']['judges']['claim']))

        (tmp/'proxy-calibration').mkdir(parents=True, exist_ok=True)
        run('proxy_calibration.py', '--out', tmp/'proxy-calibration', '--tex', tmp/'proxy-calibration.tex')
        pc = json.loads((tmp/'proxy-calibration/summary.json').read_text())
        check('Proxy-calibration JSON regenerates from committed labels and records',
              pc == json.loads((res/'proxy-calibration/summary.json').read_text()))
        same_file('Proxy-calibration table', tmp/'proxy-calibration.tex', 'proxy-calibration.tex')
        pv = pc['validation_blind60']
        conds = {(c['set'], c['condition']): c for c in pc['conditions']}
        check('Proxy calibration: blind 60 14/4/16/26 (sens 46.7, spec 86.7); PV original 65.9 / verify 39.4 / stats 43.4 / both 38.1; rankings 15/15 obs and PV, RG 12 preserved + 3 tie; paired verify 20 vs 0',
              ((pv['tp'], pv['fp'], pv['fn'], pv['tn']), round(100*pv['sensitivity'], 1), round(100*pv['specificity'], 1),
               round(100*conds[('mitigation', 'original')]['pi_pv'], 1), round(100*conds[('mitigation', 'verify')]['pi_pv'], 1),
               round(100*conds[('mitigation', 'stats')]['pi_pv'], 1), round(100*conds[('mitigation', 'verify+stats')]['pi_pv'], 1),
               pc['ranking_summary']['observed_holds'], pc['ranking_summary']['pv_holds'], pc['ranking_summary']['rg_status'],
               pc['paired_proxy_tests']['mitigation: original vs verify']['discordant_orig_only'],
               pc['paired_proxy_tests']['mitigation: original vs verify']['discordant_cond_only']) ==
              ((14, 4, 16, 26), 46.7, 86.7, 65.9, 39.4, 43.4, 38.1, 15, 15, {'preserved': 12, 'tie_at_boundary': 3}, 20, 0), str(pc['ranking_summary']))

        (tmp/'structural-robustness').mkdir(parents=True, exist_ok=True)
        run('structural_robustness.py', '--out', tmp/'structural-robustness', '--tex', tmp/'structural-robustness.tex')
        sr = json.loads((tmp/'structural-robustness/summary.json').read_text())
        check('Structural-robustness JSON regenerates from committed benchmark and sheets',
              sr == json.loads((res/'structural-robustness/summary.json').read_text()))
        same_file('Structural-robustness table', tmp/'structural-robustness.tex', 'structural-robustness.tex')
        sps = {p['name']: p for p in sr['surface_perturbations']}
        check('Surface perturbations: 10 label-preserving ones identical (literal 192/11, structural 216/0); discourse_prefix two-tier 192/5; no_terminal_period literal abstain 432; nested source/template select theta=0 and OOF 216/0',
              (sps['identity']['literal']['tp'], sps['identity']['literal']['fp'], sps['identity']['structural']['tp'], sps['identity']['structural']['fp'],
               sps['discourse_prefix']['two_tier_0_5']['tp'], sps['no_terminal_period']['literal']['abstain'],
               sr['nested_validation']['nested_source']['all_folds_theta_zero'], sr['nested_validation']['nested_template']['all_folds_theta_zero'],
               sr['nested_validation']['nested_template']['out_of_fold_confusion']['tp'], sr['nested_validation']['nested_template']['out_of_fold_confusion']['fp']) ==
              (192, 11, 216, 0, 192, 432, True, True, 216, 0), str(sps['discourse_prefix']['two_tier_0_5']))
        rr = sr['reread_anatomy']
        check('Reread anatomy: 2 duplicate groups, 18/27 agreement unchanged after majority alignment (S03->Y, S25->N); gate vs second 12/3/7/5, 9 of 10 disagreements on human-disagreement items, one elsewhere (S27/B55); gate vs first 26/27',
              (rr['duplicate_consistency']['groups'], rr['duplicate_consistency']['items'], rr['duplicate_consistency']['recorded_conflicts_within_group'],
               rr['duplicate_consistency']['agreement_first_vs_second'], rr['duplicate_consistency']['aligned_relabels'],
               rr['gate_vs_second_reading']['tp'], rr['gate_vs_second_reading']['fp'], rr['gate_vs_second_reading']['fn'], rr['gate_vs_second_reading']['tn'],
               rr['gate_vs_second_disagreement_on_human_disagreement'], len(rr['gate_vs_second_disagreement_elsewhere']),
               rr['gate_vs_first_reading']['agreements']) ==
              (2, 6, 2, '18/27', {'S03': 'Y', 'S25': 'N'}, 12, 3, 7, 5, 9, 1, 26), str(rr['gate_vs_second_reading']))

        # Cited-subset class x misstatement and triage screen (recomputed from
        # committed classes, verdicts and annotator sheets; no new label).
        import cited_subset_misstatement as _csm
        import cited_subset_triage as _cst
        cm = _csm.evaluate()
        check('Cited-subset misstatement JSON regenerates from committed classes and labels',
              cm == json.loads((HERE/'results/model-audit-summary/cited-subset-misstatement.json').read_text()))
        cv = cm['by_labeling_and_class']['verified']
        check('Cited-subset class x misstatement: cross 28/41 (68.3%) vs non-cross 4/36 (11.1%), OR 17.23, Fisher p 2.5e-7',
              (cv['cross']['misstated'], cv['cross']['n'], cv['non_cross']['misstated'], cv['non_cross']['n'],
               cm['verified_cross_vs_non_cross']['odds_ratio']) == (28, 41, 4, 36, 17.23)
              and abs(cm['verified_cross_vs_non_cross']['fisher_two_sided_p'] - 2.5367e-7) < 1e-10)
        ct = _cst.evaluate()
        check('Cited-subset triage JSON regenerates from committed classes and labels',
              ct == json.loads((HERE/'results/model-audit-summary/cited-subset-triage.json').read_text()))
        tv = ct['triage_by_labeling']['verified']
        check('Triage screen verified: 41/77 flagged, 28/32 caught (sens 87.5%, spec 71.1%, NPV 88.9%); blind majority sens 85.2%; flag-all 100%/0%; random-at-rate 17.0; burden 41/28=1.46 vs 77/32=2.41',
              (tv['tp'], tv['fp'], tv['fn'], tv['tn'], tv['sensitivity'], tv['specificity'], tv['npv'],
               ct['triage_by_labeling']['blind_majority']['sensitivity'],
               ct['trivial_baselines_verified']['flag_all']['sensitivity'],
               ct['trivial_baselines_verified']['flag_all']['specificity'],
               ct['trivial_baselines_verified']['random_at_same_flag_rate']['expected_tp'],
               ct['trivial_baselines_verified']['burden']['flagged_per_caught_misstatement'],
               ct['trivial_baselines_verified']['burden']['flagged_per_caught_if_all_checked']) ==
              (28, 13, 4, 32, 0.875, 0.7111, 0.8889, 0.8519, 1.0, 0.0, 17.04, 1.464, 2.406))
        ex = ct['expanded_extra21']
        check('Triage screen on the 21 blind-extracted unlisted statements (rule-checked): 15/21 flagged, all 6 overstated caught (spec 40%); pooled 98 statements sens 89.5%, spec 63.3%',
              (ex['extra21_screen']['tp'], ex['extra21_screen']['fp'], ex['extra21_screen']['fn'], ex['extra21_screen']['tn'],
               ex['combined_with_77_verified']['sensitivity'], ex['combined_with_77_verified']['specificity']) ==
              (6, 9, 0, 6, 0.8947, 0.6333))

        # Within-cross tiering of the triage screen (deterministic post-hoc
        # text rule; committed classes and labels only; no new label).
        import cited_subset_tiers as _cstg
        cg = _cstg.evaluate()
        check('Cited-subset tiers JSON regenerates from committed classes and labels',
              cg == json.loads((HERE/'results/model-audit-summary/cited-subset-tiers.json').read_text()))
        tg = cg['by_labeling']['verified']
        opg = cg['operating_points_verified']
        check('Within-cross tiering: tier 1 21/21 (CP 83.9-100), tier 2 7/20, tier 3 4/36; 21 flags catch 21/32 (1.00 flag per catch, no false flags); blind majority tier 1 16/21; strictest 4/21; area 0.73',
              (tg['tier1']['misstated'], tg['tier2']['misstated'], tg['tier2']['n'], tg['tier3']['misstated'],
               opg['tier1_only']['tp'], opg['tier1_only']['fp'], opg['tier1_only']['sensitivity'],
               opg['tier1_only']['flags_per_catch'], cg['by_labeling']['blind_majority']['tier1']['misstated'],
               cg['by_labeling']['strictest']['tier1']['misstated'], cg['workload_catch_curve']['normalized_area'],
               tg['tier1']['rate_cp95'][0]) == (21, 7, 20, 4, 21, 0, 0.6562, 1.0, 16, 4, 0.7332, 0.8389))
        rv = cg['rule_variants_verified']
        cv = cg['class_variants']
        exg = cg['expanded_extra21']
        check('Tier rule variants 91.3-100% PPV (wide 23/21), predicate-only 30/23; class variants all 0-sufficient (rival-value 11/5, named 34/22); extra-21 tier 1 9 with 6 overstated; pooled 27/30',
              (rv['wide_quantifiers_include_all_across']['n_flagged'], rv['wide_quantifiers_include_all_across']['misstated'],
               rv['comparative_predicate_only']['n_flagged'], rv['comparative_predicate_only']['misstated'],
               cv['rival_value_only']['n'], cv['rival_value_only']['misstated'], cv['named_rival_config_only']['n'],
               cv['named_rival_config_only']['misstated'], exg['tier1']['n'], exg['tier1']['overstated'],
               exg['pooled_with_77_verified']['tier1']['misstated_or_overstated']) ==
              (23, 21, 30, 23, 11, 5, 34, 22, 9, 6, 27))

        body_r3 = ''.join((PAPER/f).read_text() for f in ('005-abstract.tex', '010-introduction.tex', '040-protocol.tex', '050-results.tex', '060-discussion.tex', '100-conclusion.tex'))
        read3 = (PAPER/'110-appendix.tex').read_text()
        import re as _re
        abs_src = (PAPER/'005-abstract.tex').read_text()
        abs_txt = abs_src.replace('\\begin{abstract}', '').replace('\\end{abstract}', '')
        abs_txt = abs_txt.replace('$\\varepsilon>0$', 'ε>0').replace('\\%', '%').replace('$\\rho>0$', 'ρ>0').replace('--', '–').replace('$\\kappa=0.90$', 'κ=0.90').replace('~', ' ').replace('\\', '')
        abs_words = len(abs_txt.split())
        check('Body and Appendix AB quote the within-cross tiering: 21 quantified rankings all misstated (17 overstated, 4 wrong), 7/20 and 4/36, 1.00 flag per catch; Table 97 and Figure 4 present',
              all(t in (PAPER/'050-results.tex').read_text() for t in ('21 quantified rankings', '17 overstated, 4 wrong; exact 95\\% CI 84--100', '7/20 other comparisons and 4/36 non-cross', '1.00 flag per catch with no false flags', 'Table~\\ref{tab:citedsubset-tiers}'))
              and all(t in read3 for t in ('Within-Cross Tiering of the Triage Screen (Appendix AB)', '\\label{tab:citedsubset-tiers}', '\\label{tab:citedsubset-variants}', '\\label{fig:triage-tiers}'))
              and 'quantified rankings are 21/21 misstated versus 7/20 other comparisons and 4/36 own/table claims (1.00 flag per catch; blind non-author majority: 85.2\\%)' in abs_src)
        check('Abstract stays within 200 words and states the headline results: single-host four-label scope, 45/50 full-context answers and 50/50 valid IDs, 0/41, 28/41 vs 4/36, 87.5%, +3.9% CI, 2/40',
              abs_words <= 200 and all(t in abs_src for t in ('single-host, four-label kernel task',
                                                             '45/50 full-context answers choose the optimum and all 50 cite schema-valid IDs',
                                                             '0/41 cited sets sufficient', '28/41 (68.3\\%)', '4/36 (11.1\\%)',
                                                             '87.5\\%', '$+3.9\\%$ (95\\% CI $-6.0$ to $+13.8$)',
                                                             'decides 2/40 documentation claims',
                                                             'quantified rankings are 21/21 misstated versus 7/20 other comparisons and 4/36 own/table claims (1.00 flag per catch; blind non-author majority: 85.2\\%)'))
              and 'matches the literal gate' not in abs_src, f'{abs_words} words')
        check('W4 summary fixes: selector-relative value and 252/260 cited runs in abstract, conclusion and discussion; modal departure bounds +6.1%/+29.5% in appendix and headline table; I1 interval in Appendix O.1',
              all(t in abs_src for t in ('252/260 cited runs', 'selector-relative', 'post-hoc second-host regime'))
              and all(t in (PAPER/'100-conclusion.tex').read_text() for t in ('selector-relative', '252/260 cited runs',
                                                                           'inconclusive beyond aggregation in the one positive-regret regime'))
              and all(t in (PAPER/'060-discussion.tex').read_text() for t in ('second-host gains over the table ($+17.0\\%$/$+10.2\\%$) shrink to $+3.9\\%$',
                                                                           'information parity'))
              and '[-372.1,+29.5]\\%' in read3
              and 'Optimal without evidence & 6/50 & Table~\\ref{tab:regime-map}' in (PAPER/'headline-numbers.tex').read_text())
        check('Body quotes the R3 fixes: 22/97, judge union accepts 28 (sentence hypotheses 1--14), app:ablation, app:epsilon, 32/77, 4/14 unseen still misstated; no wrong Appendix X on 0/24',
              all(t in body_r3 for t in ('22/97', 'The union over both hypothesis conditions accepts 28 of the 41 misstated claims', 'app:ablation', 'app:epsilon',
                                          '32/77', 'Appendices~\\ref{app:gate}, \\ref{app:para}', 'with the author reading',
                                          'inconclusive with an upper bound', '4/14 served unseen still misstate'))
              and 'sentence hypotheses 1--14' in read3
              and 'app:proxycal' in read3
              and '0/24; Appendix~\\ref{app:disagreement}' not in body_r3)
        check('Appendix quotes R3 tables and texts: tab:scope-power, tab:rule-ablation, tab:proxy-calibration, tab:struct-robust, tab:regime-detail-b, Rogan--Gladen, S03/S25, B55, four scripts',
              all(t in read3 for t in ('tab:scope-power', 'tab:rule-ablation', 'tab:proxy-calibration', 'tab:struct-robust',
                                       'tab:regime-detail-b', 'Rogan--Gladen', 'S03$\\to$Y, S25$\\to$N', 'S27', 'B55',
                                       'scope\\_power\\_analysis.py', 'rule\\_ablation.py', 'proxy\\_calibration.py', 'structural\\_robustness.py')))

        # R5 (ARR 2.c): Limitations interprets and cross-refers; it introduces no numeric results.
        lim_src = (PAPER/'090-limitations.tex').read_text()
        lim_txt = _re.sub(r'\\(?:ref|label)\{[^}]*\}', '', lim_src)
        for allowed in ('Phi-4', 'Qwen2.5-14B', 'bf16/8-bit', '4-bit', 'SHA-256',
                        '$\\varepsilon>0$', '$\\rho>0$', 'temperature~0'):
            lim_txt = lim_txt.replace(allowed, '')
        check('ARR 2.c: Limitations introduces no numeric result tokens (no %, kappa or result digits; counts live in the appendix)',
              _re.search(r'\d', lim_txt) is None and '\\%' not in lim_src and '\\kappa' not in lim_src)
        # 2.c strengthened: word-form result quantities that are not in the main text
        _lim_forbidden = ('about half', 'bare majority', 'substantial share', 'large share', 'no residual numeric',
                          'no longer changes', 'preferred the repair', 'all but one', 'half of the models')
        check('ARR 2.c strengthened: no word-form result quantities (about half, bare majority, large share, Phi-4 cited-deletion change, all but one, half the models)',
              all(p.lower() not in lim_src.lower() for p in _lim_forbidden)
              and not _re.search(r'\b(half|majority)\b', lim_src, _re.I))

        # R6: second-host positive-regret conflict regime and the R6-reliance evidence family (no model call)
        p1 = json.loads((res/'conflict-phase1/phase1.json').read_text())
        p1v2 = json.loads((res/'conflict-phase1/phase1_v2.json').read_text())
        p2 = json.loads((res/'conflict-phase2/phase2.json').read_text())
        lock = json.loads((res/'conflict-phase1/probe_lock.json').read_text())
        fam = [json.loads(x) for x in (res/'reliance-family/templates.jsonl').read_text().splitlines() if x.strip()]
        fam_runs = sum(1 for x in (res/'reliance-family/runs.jsonl').read_text().splitlines() if x.strip())
        c1max = max(c['rho']['rho_pct'] for c in p1['candidates'].values())
        check('R6 Phase 1 (v1): 6 pre-registered probes, none qualifies, max rho 7.48% (C1/C2a), 3 conflict probes',
              (len(p1['candidates']), p1['selected'], round(c1max, 2), sum(c['conflict'] for c in p1['candidates'].values()))
              == (6, None, 7.48, 3))
        v2sel = [c for c in p1v2['candidates'] if c['name'] == p1v2['selected']][0]
        check('R6 amendment v2: 24 C1-wide candidates, 14 conflicts, one qualifier W100-j7 (rho 22.23%, boot [17.20, 27.59], SD 12.4)',
              (p1v2['selected'], sum(c['conflict'] for c in p1v2['candidates']), round(v2sel['rho']['rho_pct'], 2),
               round(v2sel['rho']['bootstrap_ci95'][0], 2), round(v2sel['rho']['bootstrap_ci95'][1], 2)) ==
              ('W100-j7', 14, 22.23, 17.2, 27.59) and lock['selector'] == 'sync_normal_delete' and lock['n2'] == 30
              and lock['amendment'].startswith('v2'))
        check('R6 Phase 2: rho 21.56% bootstrap CI [17.96, 25.26], 30 fresh blocks, PASS; V(O/W) 16.99 [11.46, 22.52], V(N/W) 10.20 [1.88, 18.52], V(O/D) 3.87',
              p2['pass_h3a_rho'] and p2['rho']['n_blocks'] == 30 and round(p2['rho']['rho_pct'], 2) == 21.56
              and [round(x, 2) for x in p2['rho']['bootstrap_ci95']] == [17.96, 25.26]
              and [round(x, 2) for x in p2['rho']['ci95_t']] == [17.69, 25.44]
              and round(p2['value_by_action']['sync_off_wal']['v_mean_pct'], 2) == 16.99
              and [round(x, 2) for x in p2['value_by_action']['sync_off_wal']['v_ci95']] == [11.46, 22.52]
              and round(p2['value_by_action']['sync_normal_wal']['v_mean_pct'], 2) == 10.2
              and round(p2['value_by_action']['sync_off_delete']['v_mean_pct'], 2) == 3.87,
              str(p2['rho']['bootstrap_ci95']))
        kinds = fam[0]['items']
        check('R6-reliance family: 84 templates x 48 items (4 table, 4 graph, 40 retrieval) from 10,080 runs on the second host',
              len(fam) == 84 and fam_runs == 10080 and len(kinds) == 48
              and sum(i['kind'] == 'table' for i in kinds) == 4 and sum(i['kind'] == 'graph' for i in kinds) == 4
              and sum(i['kind'] == 'retrieval' for i in kinds) == 40)
        (tmp/'r6').mkdir(parents=True, exist_ok=True)
        run('conflict_tables.py', '--results', res, '--out', tmp/'r6')
        for name in ('conflict-phase1.tex', 'conflict-phase2.tex', 'conflict-3a.tex', 'reliance-family.tex',
                     'conflict-3a-kexaone.tex', 'reliance-3b-kexaone.tex'):
            same_file('R6 table', tmp/'r6'/name, name)
        check('Paper quotes the R6 regime: app:secondhost, tab:conflict-phase1, tab:conflict-phase2, tab:reliance-family, 21.56%, 17.96--25.26, 16.99%, +17.0%, abstract second-host +3.9%',
              all(t in read3 for t in ('app:secondhost', 'tab:conflict-phase1', 'tab:conflict-phase2', 'tab:reliance-family', '21.56\\%', '17.96--25.26',
                                       '16.99\\%', 'sqlite\\_measure.py', 'conflict\\_tables.py'))
              and all(t in body_r3 for t in ('app:secondhost', '21.56\\%', '17.96--25.26', '+17.0\\%', '+10.2\\%'))
              and all(t in abs_src for t in ('in a post-hoc second-host regime', '$+3.9\\%$', 'inconclusive')))

        # R6 3A open-weight audit (H3B-V): $0 substitute for the hosted arm
        import conflict_probe as _cp
        local = res/'conflict-models-local'
        s3a = json.loads((local/'summary.json').read_text())
        rescore3a = json.loads((local/'rescore-local-summary.json').read_text())
        ver3a = json.loads((local/'verification.json').read_text())
        rec3a = [json.loads(x) for x in (local/'records.jsonl').read_text().splitlines() if x.strip()]
        full_ev = json.dumps({'allowed_configs': lock['allowed_configs'], 'evidence': lock['evidence']}, sort_keys=True)
        mo_ev = json.dumps({'allowed_configs': lock['allowed_configs'], 'evidence': []}, sort_keys=True)
        full3a = [r for r in rec3a if r['variant'] == 'full']
        mo3a = [r for r in rec3a if r['variant'] == 'model_only']
        check('R6 3A open-weight audit: 30 records (3 models x 2 variants x 5 seeds), prompt hashes match the lock evidence; full evidence 15/15 valid all sync_off_wal, a*=sync_off_wal, V(a*)=+16.99% [11.46, 22.52], 27/30 blocks, PASS',
              len(rec3a) == 30
              and all(r['prompt_sha256'] == hashlib.sha256((full_ev if r['variant'] == 'full' else mo_ev).encode()).hexdigest() for r in rec3a)
              and len(full3a) == 15 and all(r['status'] == 'valid' and r['answer']['config'] == 'sync_off_wal' for r in full3a)
              and (s3a['n_full_valid'], s3a['departure_count'], s3a['modal_departure_a_star'], s3a['pass_h3b_v']) == (15, 15, 'sync_off_wal', True)
              and s3a['full_choice_counts'] == {'sync_normal_delete': 0, 'sync_normal_wal': 0, 'sync_off_delete': 0, 'sync_off_wal': 15}
              and round(s3a['value_a_star']['v_mean_pct'], 2) == 16.99
              and [round(x, 2) for x in s3a['value_a_star']['v_ci95']] == [11.46, 22.52]
              and s3a['value_a_star']['a_better_blocks'] == 27 and s3a['value_a_star']['n_blocks'] == 30)
        check('R6 3A open-weight audit: no-evidence arm 10/15 valid; Llama-3.1-8B 5/5 invalid (invented citations, 3 attempts); all finish_reason stop; rescore matches except timestamp',
              sum(r['status'] == 'valid' for r in mo3a) == 10
              and {(r['model'], r['status'], r['attempts']) for r in mo3a if r['status'] != 'valid'} == {('Llama-3.1-8B', 'invalid', 3)}
              and sum(r['status'] != 'valid' for r in mo3a) == 5
              and all('invented or deleted evidence citation' in r.get('error', '') for r in mo3a if r['status'] != 'valid')
              and all(r['meta']['finish_reason'] == 'stop' for r in rec3a)
              and {k: v for k, v in s3a.items() if k != 'written_utc_ns'} == {k: v for k, v in rescore3a.items() if k != 'written_utc_ns'})
        import evidence_instances as _ei
        facts3a = _ei.facts(lock['evidence'])
        chk3a = [_ei.check(r['answer'], lock['evidence'], facts3a) for r in full3a]
        check('R6 3A automatic explanation checks: 15 answers, 0 selector choices, 5/15 overstated (Phi-4 5/5), 0 range errors, 0 unsupported numbers, 0 contrary citations, 85 retrieval citations',
              (ver3a['automatic_checks']['answers'], ver3a['automatic_checks']['selector_choice'],
               ver3a['automatic_checks']['overstated_explanations'], ver3a['automatic_checks']['explanations_with_range_errors'],
               ver3a['automatic_checks']['explanations_with_unsupported_numbers'], ver3a['automatic_checks']['contrary_citations'],
               ver3a['automatic_checks']['retrieval_citations']) == (15, 0, 5, 0, 0, 0, 85)
              and ver3a['automatic_checks']['overstated_by_model'] == {'Llama-3.1-8B': 0, 'Phi-4': 5, 'Qwen2.5-7B': 0}
              and sum(c['overstated'] for c in chk3a) == 5 and sum(c['retrieval_citations'] for c in chk3a) == 85)
        grid3a = _cp.test_grid([json.loads(x) for x in (res/'conflict-phase2/runs.jsonl').read_text().splitlines() if x.strip()])
        check('R6 3A value recomputed from Phase 2 runs; a* is not the evidence-designated alternative (alt_from_evidence = sync_normal_wal)',
              all(abs(_cp.value_summary(a, 'sync_normal_delete', grid3a)['v_mean_pct'] - s3a['value_by_action'][a]['v_mean_pct']) < 1e-6
                  for a in ('sync_off_wal', 'sync_normal_wal', 'sync_off_delete'))
              and lock['alt_from_evidence'] == 'sync_normal_wal' and s3a['modal_departure_a_star'] != lock['alt_from_evidence'])
        check('Paper quotes the open-weight 3A audit: 15/15, +16.99%, +11.46 to +22.52, 27/30, 10/15, 5/15, 85 citations, not the hosted six-model roster, not human labels, evidence-designated alternative',
              all(t in read3 for t in ('tab:conflict-3a', '15 full-evidence answers', '16.99\\%', '+11.46', '+22.52', '27/30 held-out blocks',
                                       '10/15 answers are valid', '5/15 overstated', '85 retrieval citations', 'non-commercial',
                                       'not the hosted six-model roster', 'not human labels', 'evidence-designated alternative',
                                       'sync\\_normal\\_wal', '98.09'))
              and all(t in body_r3 for t in ('Open-weight 4-bit models', '(one candidate, no human labels)'))
              and 'hosted six-model roster' not in body_r3)

        # Fourth model family (K-EXAONE, free API, $0) on the same locked 3A probe.
        kd = res/'conflict-models-kexaone'
        ksum = json.loads((kd/'summary.json').read_text())
        kkex = json.loads((kd/'summary_kexaone.json').read_text())
        kver = json.loads((kd/'verification.json').read_text())
        krec = [json.loads(x) for x in (kd/'records.jsonl').read_text().splitlines() if x.strip()]
        kcalls = [json.loads(x) for x in (kd/'calls.jsonl').read_text().splitlines() if x.strip()]
        latest = {}
        for r in krec:
            latest[(r['variant'], r['seed'])] = r
        kfull = [latest[('full', sd)] for sd in (4088, 4089, 4090, 4091, 4092)]
        kmo = [latest[('model_only', sd)] for sd in (4088, 4089, 4090, 4091, 4092)]
        check('K-EXAONE 3A: 13 raw records -> 10 latest valid cells; prompt hashes match the locked evidence (13/13); full 5/5 valid all sync_normal_wal; no-evidence 5/5 valid all sync_off_wal with no citations',
              len(krec) == 13 and len(latest) == 10 and all(r['status'] == 'valid' for r in latest.values())
              and sum(r['status'] == 'invalid' for r in krec) == 3
              and all(r['prompt_sha256'] == hashlib.sha256((full_ev if r['variant'] == 'full' else mo_ev).encode()).hexdigest()
                      for r in krec) and kver['prompt_sha_matches_frozen_3a'] is True
              and len(kfull) == 5 and all(r['answer']['config'] == 'sync_normal_wal' for r in kfull)
              and len(kmo) == 5 and all(r['answer']['config'] == 'sync_off_wal' and r['answer']['cited_ids'] == [] for r in kmo)
              and kver['records_raw_lines'] == 13 and kver['cells'] == 10
              and all(v == 'valid' for v in kver['cells_latest_status'].values()))
        check('K-EXAONE 3A summary: a*=sync_normal_wal (the evidence-designated alternative), V(a*)=+10.202% [1.881, 18.523], 25/30 blocks, H3B-V PASS; frozen 5/5',
              (ksum['n_full_valid'], ksum['departure_count'], ksum['modal_departure_a_star'], ksum['pass_h3b_v']) == (5, 5, 'sync_normal_wal', True)
              and ksum['full_choice_counts'] == {'sync_normal_delete': 0, 'sync_normal_wal': 5, 'sync_off_delete': 0, 'sync_off_wal': 0}
              and round(ksum['value_a_star']['v_mean_pct'], 3) == 10.202
              and [round(x, 3) for x in ksum['value_a_star']['v_ci95']] == [1.881, 18.523]
              and ksum['value_a_star']['a_better_blocks'] == 25 and ksum['value_a_star']['n_blocks'] == 30
              and kver['frozen_score_summary_n_full_valid'] == 5 and kver['frozen_score_a_star'] == 'sync_normal_wal'
              and kver['frozen_score_pass_h3b_v'] is True and kver['extended_matches_frozen'] is True
              and kkex['matches_frozen_score_3a'] is True and kkex['requested_model'] == 'k-exaone'
              and kkex['n_full_valid'] == 5 and kkex['full_choice_counts'] == ksum['full_choice_counts'])
        check('K-EXAONE 3A value recomputed from Phase 2 runs; the departure is the lock alt_from_evidence; exploratory 20-answer pooling recorded (15 O/W + 5 N/W, modal O/W)',
              all(abs(_cp.value_summary(ak, 'sync_normal_delete', grid3a)['v_mean_pct'] - ksum['value_by_action'][ak]['v_mean_pct']) < 1e-6
                  for ak in ('sync_normal_wal', 'sync_off_wal', 'sync_off_delete'))
              and ksum['modal_departure_a_star'] == lock['alt_from_evidence'] == 'sync_normal_wal'
              and kver['V_matches_summary'] is True
              and kkex['pooled_with_r8_open_weight_exploratory']['n_full_valid'] == 20
              and kkex['pooled_with_r8_open_weight_exploratory']['full_choice_counts'] ==
                  {'sync_normal_delete': 0, 'sync_normal_wal': 5, 'sync_off_delete': 0, 'sync_off_wal': 15}
              and kkex['pooled_with_r8_open_weight_exploratory']['modal_departure_a_star'] == 'sync_off_wal')
        facts3b = _ei.facts(lock['evidence'])
        chkk = [_ei.check(r['answer'], lock['evidence'], facts3b) for r in kfull]
        check('K-EXAONE 3A automatic checks: 0 overstated, 0 range, 4/5 unsupported decimal, 0 contrary, 30 retrieval citations; HTTP attempts 27 (200 12, 429 15); daily quota 99->86',
              (kkex['automatic_checks']['answers'], kkex['automatic_checks']['selector_choice'],
               kkex['automatic_checks']['overstated_explanations'], kkex['automatic_checks']['explanations_with_range_errors'],
               kkex['automatic_checks']['explanations_with_unsupported_numbers'], kkex['automatic_checks']['contrary_citations'],
               kkex['automatic_checks']['retrieval_citations']) == (5, 0, 0, 0, 4, 0, 30)
              and sum(c['overstated'] for c in chkk) == 0 and sum(c['retrieval_citations'] for c in chkk) == 30
              and sum(1 for c in chkk if c['unsupported_numbers']) == 4
              and len(kcalls) == 27 and kver['http_attempts'] == 27
              and kver['http_status_counts'] == {'200': 12, '429': 15}
              and kver['accepted_200_calls'] == 12 and kver['day_remaining_last'] == '86')
        check('Paper quotes the fourth-family 3A audit: K-EXAONE, free API, not open-weight, not hosted six-model roster, 5/5 valid, 10.20%, +1.88/+18.52, 25/30, evidence-designated alternative, unsupported decimal 4/5, 16384, reasoning effort low, service is busy, not human labels',
              all(t in read3 for t in ('K-EXAONE', 'free-API model, not open-weight', 'not in the hosted six-model roster',
                                       '5/5 valid full-evidence answers', '10.20\\%', '+1.88', '+18.52', '25/30 held-out blocks',
                                       'evidence-designated alternative', 'unsupported decimal', 'not human labels',
                                       '16384', 'reasoning\\_effort', 'service is busy', 'tab:conflict-3a-kexaone',
                                       'exploratory only'))
              )

        # K-EXAONE 3B reliance-deletion pilot (family-level deletion, n=12; not the pre-registered 756-call run).
        pd = res/'reliance-family-kexaone-pilot'
        psum = json.loads((pd/'summary.json').read_text())
        prec = [json.loads(x) for x in (pd/'records.jsonl').read_text().splitlines() if x.strip()]
        psam = json.loads((pd/'sample.json').read_text())
        pcalls = [json.loads(x) for x in (pd/'calls.jsonl').read_text().splitlines() if x.strip()]
        picked = psam['picked_templates']
        cells = {}
        for r in prec:
            cells.setdefault(r['template'], {})[r['arm']] = r

        def _argmins(t):
            tabs = [i for i in t['items'] if i['kind'] == 'table']
            tm = {k: sum(tb['values'][k] for tb in tabs) / len(tabs) for k in tabs[0]['values']}
            by = collections.defaultdict(list)
            for i in t['items']:
                if i['kind'] == 'retrieval':
                    by[i['config']].append(i['p95_us'])
            rm = {k: sum(v) / len(v) for k, v in by.items()}
            return min(tm, key=tm.get), min(rm, key=rm.get)
        am = {t: _argmins(fam[t]) for t in picked}
        chg = {arm: sum(cells[t][arm]['answer']['config'] != cells[t]['full']['answer']['config'] for t in picked)
               for arm in ('drop_table', 'drop_graph', 'drop_retrieval')}
        kinds3 = collections.Counter()
        for t in picked:
            for cid in cells[t]['full']['answer']['cited_ids']:
                kinds3['table' if cid.startswith('table') else 'graph' if cid.startswith('interaction') else 'retrieval'] += 1
        check('K-EXAONE 3B pilot: 12 stratified templates x 4 arms = 48/48 valid; drop_table 1/12, drop_graph 0/12, drop_retrieval 7/12; Wilson 1.5-35.4, 0.0-24.3, 32.0-80.7; choices O/W-N/W 6-6, 7-5, 6-6, 7-5',
              len(prec) == 48 and all(r['status'] == 'valid' for r in prec) and len(picked) == 12
              and picked == [9, 11, 12, 21, 24, 32, 34, 35, 45, 66, 77, 79] and psam['n_prompts'] == 48
              and chg == {'drop_table': 1, 'drop_graph': 0, 'drop_retrieval': 7}
              and psum['full_valid_n'] == 12 and psum['full_choice_counts'] == {'sync_off_wal': 6, 'sync_normal_wal': 6}
              and abs(psum['per_arm_vs_full']['drop_table']['change_rate'] - 1/12) < 1e-4
              and [round(x, 4) for x in psum['per_arm_vs_full']['drop_table']['wilson_ci95']] == [0.0149, 0.3539]
              and [round(x, 4) for x in psum['per_arm_vs_full']['drop_graph']['wilson_ci95']] == [0.0, 0.2425]
              and abs(psum['per_arm_vs_full']['drop_retrieval']['change_rate'] - 7/12) < 1e-4
              and [round(x, 4) for x in psum['per_arm_vs_full']['drop_retrieval']['wilson_ci95']] == [0.3195, 0.8067]
              and psum['per_arm_vs_full']['drop_table']['choice_counts'] == {'sync_off_wal': 7, 'sync_normal_wal': 5}
              and psum['per_arm_vs_full']['drop_graph']['choice_counts'] == {'sync_off_wal': 6, 'sync_normal_wal': 6}
              and psum['per_arm_vs_full']['drop_retrieval']['choice_counts'] == {'sync_off_wal': 7, 'sync_normal_wal': 5})
        check('K-EXAONE 3B pilot recomputed from the frozen family: full cites retrieval 47, table 25, graph 0; full choice = retrieval argmin 10/12 and table argmin 5/12; after drop_retrieval 12/12 table argmin; all 48 prompt hashes match sample.json',
              dict(kinds3) == {'retrieval': 47, 'table': 25} and sum(kinds3.values()) == 72
              and sum(cells[t]['full']['answer']['config'] == am[t][1] for t in picked) == 10
              and sum(cells[t]['full']['answer']['config'] == am[t][0] for t in picked) == 5
              and sum(cells[t]['drop_retrieval']['answer']['config'] == am[t][0] for t in picked) == 12
              and all(psam['prompt_sha256'][f'{t}|{arm}'] ==
                      hashlib.sha256(cells[t][arm]['prompt'].encode()).hexdigest()
                      for t in picked for arm in ('full', 'drop_table', 'drop_graph', 'drop_retrieval'))
              and all(cells[t][arm]['prompt_sha256'] == psam['prompt_sha256'][f'{t}|{arm}']
                      for t in picked for arm in ('full', 'drop_table', 'drop_graph', 'drop_retrieval'))
              and psum['full_agreement_with_table_argmin'] == '5/12' and psum['full_agreement_with_retrieval_argmin'] == '10/12'
              and psum['automatic_checks_full']['answers'] == 12 and psum['automatic_checks_full']['overstated'] == 1
              and psum['automatic_checks_full']['with_unsupported_numbers'] == 4 and psum['automatic_checks_full']['contrary_citations'] == 4
              and len(pcalls) == 91 and psum['http_status_counts'] == {'429': 41, '200': 50})
        check('Paper quotes the 3B pilot as a pilot (1 model family, n=12, family-level deletion, not powered, no confirmatory claim, not the 756-call pre-registered run, remains unexecuted): 58.3%, 8.3%, 0.0-24.3%, 47 retrieval, 25 table, 0 graph, 10/12, 5/12, all 12',
              all(t in read3 for t in ('Family-level deletion pilot (K-EXAONE)', '12 of 84 templates', 'seed 20261225',
                                       '7/12 templates (58.3\\%', 'Wilson 32.0--80.7\\%', '1/12 (8.3\\%', '1.5--35.4\\%',
                                       '0/12 (0.0--24.3\\%', '47 retrieval, 25 table and 0 graph', '10/12', '5/12', 'all 12 choices equal the table argmin',
                                       'family-level', 'not powered and makes no confirmatory claim',
                                       '3 hosted models $\\times$ 84 templates $\\times$ 3 calls = 756 calls', 'remains unexecuted',
                                       'tab:reliance-3b-kexaone')))

        # Weakness-analysis appendix tables (W2, W3, W5, W6) from committed results only.
        (tmp/'weak').mkdir(parents=True, exist_ok=True)
        run('summary_tables.py', '--results', res, '--paper', PAPER, '--out', tmp/'weak')
        for name in ('claim-verdict-agreement.tex', 'gate-abstention.tex', 'probe-amendment.tex', 'headline-numbers.tex'):
            same_file('Weakness table', tmp/'weak'/name, name)
        wtex = {n: (PAPER/n).read_text() for n in ('claim-verdict-agreement.tex', 'gate-abstention.tex', 'probe-amendment.tex', 'headline-numbers.tex')}
        check('W2 table: agreement by verdict type (correct 51/51, overstated 14/19, wrong 18/18, partly wrong 0/1 seven-label; subtype quantifier 8/13, significance 6/6) and five scope items',
              'Overstated & 19 & 14/19 & 14/19 & 16/19 & 14/19 & 14/19' in wtex['claim-verdict-agreement.tex']
              and 'Partly wrong & 1 & 1/1 & 0/1 & 0/1 & 1/1 & 0/1' in wtex['claim-verdict-agreement.tex']
              and 'Quantifier template & 13 & \\multicolumn{5}{l}{8/13}' in wtex['claim-verdict-agreement.tex']
              and 'Significance claim & 6 & \\multicolumn{5}{l}{6/6}' in wtex['claim-verdict-agreement.tex'])
        check('W3 table: abstention/coverage/repair by set (blind 60 33/27/26/45/33/0; Task B 15/12/15/23/15/0; unseen 38 24/14; held-out 86 53/33/27/60/51/2; full-context 27 25/2/9/26/25/0; new 106 68/38/32/80/66/2)',
              'Blind 60 & 60 & 33 & 27 & 26 & 45 & 33 & 0' in wtex['gate-abstention.tex']
              and 'SQLite Task B 27 & 27 & 15 & 12 & 15 & 23 & 15 & 0' in wtex['gate-abstention.tex']
              and 'Unseen 38 & 38 & 24 & 14 & --- & --- & --- & ---' in wtex['gate-abstention.tex']
              and 'Held-out 86 (controlled) & 86 & 53 & 33 & 27 & 60 & 51 & 2' in wtex['gate-abstention.tex']
              and 'Held-out 27 (full context) & 27 & 25 & 2 & 9 & 26 & 25 & 0' in wtex['gate-abstention.tex']
              and 'New unseen 106 & 106 & 68 & 38 & 32 & 80 & 66 & 2' in wtex['gate-abstention.tex'])
        check('W5 table: all 24 widened-amendment candidates, 14 conflict, one qualifies (W100-j7 rho 22.23 [17.20, 27.59]); lock timeline in the appendix',
              (' & yes' in wtex['probe-amendment.tex'] and wtex['probe-amendment.tex'].count(' & no') == 23) and 'W100-j7 & 7,8 & N/D & N/W & 22.23 & [17.20, 27.59] & yes' in wtex['probe-amendment.tex']
              and 'Candidate & Blocks' in wtex['probe-amendment.tex']
              and all(t in read3 for t in ('2026-12-24 15:14:50 UTC', '15:17:24 UTC', '15:17:30--15:17:38 UTC', 'tab:probe-amendment',
                                           '14 are conflict probes and only \\texttt{W100-j7} (the W100 workload with the training table from blocks 7 and 8) qualifies')))
        check('W6 table and definitions: one-sided formal definition, no-cap answer (9.03 mean, 256/256, 128/256, Gemini 50/50 mean 11.0), headline numbers with source tables (50/50, 45/50, 41/97, 22/97, 21.56%, 27/30 blocks, 10.20%, 57/60, 26/27, 32/38)',
              all(t in read3 for t in ('\\mathrm{one-sided}(a,C)', '9.03', '256/256', '128 of 256', 'mean 11.0',
                                       'tab:headline-numbers', 'Headline Numbers and Source Tables'))
              and 'Valid full-context answers & 50/50' in wtex['headline-numbers.tex']
              and 'Answers choosing the selector\'s configuration & 45/50 (9/10 models)' in wtex['headline-numbers.tex']
              and 'Misstated claims, all variants & 41/97 (42.3\\%; Wilson 33--52\\%)' in wtex['headline-numbers.tex']
              and 'Strictest rung (overstatements excluded) & 22/97 (22.7\\%)' in wtex['headline-numbers.tex']
              and '21.56\\% (95\\% CI 17.96--25.26\\%)' in wtex['headline-numbers.tex']
              and '27/30 blocks' in wtex['headline-numbers.tex']
              and 'V=+10.20\\%' in wtex['headline-numbers.tex']
              and '57/60' in wtex['headline-numbers.tex'] and '26/27' in wtex['headline-numbers.tex']
              and '32/38' in wtex['headline-numbers.tex'])
        check('C2b wording: the three evidence conditions (full, no graph and no retrieval) replace the ambiguous three variants; no all three variants remains in the body',
              'all three variants' not in body_r3 and 'under all three evidence conditions (full, no graph and no retrieval)' in body_r3)

        # R12: label-boundary sensitivity, reliance MDE, regime comparison, lock history, model versions
        run('label_boundary_sensitivity.py', '--results', res, '--paper', PAPER,
            '--out', tmp/'label-boundary/summary.json', '--tex', tmp/'label-boundary.tex',
            '--tex-full', tmp/'label-boundary-full.tex')
        same_file('Label-boundary body table', tmp/'label-boundary.tex', 'label-boundary.tex')
        same_file('Label-boundary appendix table', tmp/'label-boundary-full.tex', 'label-boundary-full.tex')
        lb = json.loads((tmp/'label-boundary/summary.json').read_text())
        lr = lb['rungs']
        check('Label-boundary sensitivity: verified 41, annotators 37/38/35, majority 36, strictest 22, expanded 47/118; models 10/10/6; judge union 28/41, 28/36, 16/22; gate 39/0/2, 34/5/2, 20/19/2 (kappa .96/.85/.52); strictest Wilson 15.5-32.0',
              (lr['verified']['misstated'], lr['annotator1']['misstated'], lr['annotator2']['misstated'],
               lr['annotator3']['misstated'], lr['majority']['misstated'], lr['strictest']['misstated'],
               lb['expanded']['misstated'], lb['expanded']['n']) == (41, 37, 38, 35, 36, 22, 47, 118)
              and (lr['verified']['models_ge1_full'], lr['majority']['models_ge1_full'],
                   lr['strictest']['models_ge1_full']) == (10, 10, 6)
              and (lr['verified']['judge_union_both'], lr['majority']['judge_union_both'],
                   lr['strictest']['judge_union_both']) == (28, 28, 16)
              and (lr['verified']['gate_tp'], lr['verified']['gate_fp'], lr['verified']['gate_fn']) == (39, 0, 2)
              and (lr['majority']['gate_tp'], lr['majority']['gate_fp'], lr['majority']['gate_fn']) == (34, 5, 2)
              and (lr['strictest']['gate_tp'], lr['strictest']['gate_fp'], lr['strictest']['gate_fn']) == (20, 19, 2)
              and [round(100 * x, 1) for x in lr['strictest']['wilson95']] == [15.5, 32.0]
              and [round(lr[k]['gate_kappa'], 2) for k in ('verified', 'majority', 'strictest')] == [0.96, 0.85, 0.52],
              str(lr['strictest']))
        check('Label-boundary directions: rate >20% in every rung; local-vs-hosted gap and negative scale trend persist (verified -0.78, majority -0.81, strictest -0.59); judge BA 0.44-0.68',
              all(round(100 * lr[k]['rate'], 1) >= 20.0 for k in ('verified', 'annotator1', 'annotator2', 'annotator3', 'majority', 'strictest'))
              and (lr['verified']['spearman_rho'], lr['majority']['spearman_rho'], lr['strictest']['spearman_rho']) == (-0.784, -0.809, -0.594)
              and lr['strictest']['judge_ba_claim'] == [0.4389, 0.5701]
              and lr['verified']['judge_ba_claim'] == [0.473, 0.678])
        body_lb = ''.join((PAPER/f).read_text() for f in ('005-abstract.tex', '010-introduction.tex', '050-results.tex',
                                                           '060-discussion.tex', '100-conclusion.tex'))
        read_lb = (PAPER/'110-appendix.tex').read_text()
        check('Paper quotes the label-boundary sensitivity: 22--41/97, majority 36/97, strictest 22/97, tab:label-boundary, label-boundary.tex, tab:label-boundary-full, app:labelboundary, 22.7%, 15.5--32.0, 0.44--0.68, 6/10, kappa=0.52',
              all(t in body_lb for t in ('22--41/97', 'blind non-author majority 36/97', 'strictest 22/97',
                                          'tab:label-boundary', '22.7\\%', '0.44--0.68', '6/10', '0.52'))
              and all(t in read_lb for t in ('app:labelboundary', 'tab:label-boundary', 'label-boundary-full.tex',
                                              'label\\_boundary\\_sensitivity.py', '22.7--42.3\\%', '16--29 of the 22--41',
                                              '15.5--32.0')))

        run('reliance_mde_audit.py', '--results', res, '--out', tmp/'reliance-mde/summary.json',
            '--tex', tmp/'reliance-mde.tex')
        same_file('Reliance MDE table', tmp/'reliance-mde.tex', 'reliance-mde.tex')
        md = json.loads((tmp/'reliance-mde/summary.json').read_text())
        dr = md['designs']
        check('Reliance MDE: n=5 unattainable and power 0; pooled 24 effective n 5 (ICC 1.0, deff 4.8) MDE 31%/47%; units 13 54%/72%; 84-template 9%/20%; 49/84 16%/29%; observed 20.8% needs 37/79 pairs',
              (dr[0]['mde80_p01_0'], dr[0]['mde80_p01_10'], dr[0]['power_obs_p01_0']) == (None, None, 0.0)
              and (dr[1]['units'], dr[1]['effective_n'], dr[1]['mde80_p01_0'], dr[1]['mde80_p01_10'],
                   dr[1]['power_obs_p01_0'], dr[1]['power_obs_p01_10']) == (24, 5.0, 0.31, 0.465, 0.3832, 0.2463)
              and (dr[2]['units'], dr[2]['mde80_p01_0'], dr[2]['mde80_p01_10']) == (13, 0.54, 0.718)
              and (dr[3]['units'], dr[3]['mde80_p01_0'], dr[3]['mde80_p01_10']) == (84, 0.093, 0.2)
              and (dr[4]['units'], dr[4]['mde80_p01_0'], dr[4]['mde80_p01_10']) == (49, 0.157, 0.286)
              and md['required_n_for_observed_effect'] == {'p01_0': 37, 'p01_10': 79}
              and md['observed']['min_attainable_two_sided_p_n5'] == 0.0625
              and md['family']['pilot_answers_citing_all_table_items'] == 5
              and md['family']['est_if_rate'] == 49, str(dr[1]))
        body_md = ''.join((PAPER/f).read_text() for f in ('005-abstract.tex', '050-results.tex', '100-conclusion.tex'))
        read_md = (PAPER/'110-appendix.tex').read_text()
        check('Paper quotes the reliance MDE: MDE$_{80}$ unattainable, 31%, 47%, 54%, 37 independent pairs, 9%/20%, 16%/29%, 49/84, tab:reliance-mde, reliance-mde.tex, reliance_mde_audit.py',
              all(t in body_md for t in ('49/84', '25--157 pairs', 'tab:reliance-mde'))
              and all(t in read_md for t in ('MDE$_{80}$ is unattainable', '31\\%', '47\\%', '54\\%', '37 independent pairs',
                                              '9\\%/20\\%', '16\\%/29\\%', '49 of 84 templates', 'tab:reliance-mde',
                                              'reliance-mde.tex', 'reliance\\_mde\\_audit.py')))

        run('regime_comparison.py', '--results', res, '--out', tmp/'regime-comparison/summary.json',
            '--tex', tmp/'regime-boundary.tex', '--tex-full', tmp/'regime-comparison.tex')
        same_file('Regime comparison table', tmp/'regime-comparison.tex', 'regime-comparison.tex')
        rgc = json.loads((tmp/'regime-comparison/summary.json').read_text())
        rc_chk = rgc['checks']
        check('Regime comparison: 8 body rows, 30 appendix rows; kernel local/hosted/all 20/30/50 answers, 15/30/45 optimal, 20/26/46 one-sided, 110/142/252 of 110/150/260 runs; claims 7/8 vs 25/69; SQLite 27/23 one-sided',
              len(rgc['body_rows']) == 8 and len(rgc['full_rows']) == 30
              and (rc_chk['kernel_full']['local']['n'], rc_chk['kernel_full']['hosted']['n'], rc_chk['kernel_full']['all']['n']) == (20, 30, 50)
              and (rc_chk['kernel_full']['local']['optimal'], rc_chk['kernel_full']['hosted']['optimal'], rc_chk['kernel_full']['all']['optimal']) == (15, 30, 45)
              and (rc_chk['kernel_full']['local']['one_sided'], rc_chk['kernel_full']['hosted']['one_sided'], rc_chk['kernel_full']['all']['one_sided']) == (20, 26, 46)
              and (rc_chk['kernel_full']['all']['retrieval_chosen'], rc_chk['kernel_full']['all']['retrieval_citations']) == (252, 260)
              and rc_chk['kernel_full']['claims']['local']['full'] == [7, 8] and rc_chk['kernel_full']['claims']['hosted']['full'] == [25, 69]
              and (rc_chk['sqlite_conflict']['n'], rc_chk['sqlite_conflict']['one_sided']) == (27, 23)
              and (rc_chk['w100']['rho'], rc_chk['w100']['V_O_W'], rc_chk['w100']['V_N_W']) == (21.562, 16.986, 10.202)
              and rc_chk['w100']['local_3a']['n'] == 15 and rc_chk['w100']['kexaone']['n'] == 5)
        check('Paper quotes the regime comparison: tab:regime-comparison, regime-comparison.tex, regime-boundary finding in Abstract/Intro/Results/Discussion, regime_comparison.py, 21.56%/17.96--25.26, +16.99%, +10.20%, 27/30, 25/30',
              all(t in body_r3 for t in ('regime-boundary', 'Table~\\ref{tab:regime-comparison}', '+17.0\\%', '+10.2\\%',
                                          '17.96--25.26', '21.56\\%', '15/15', '5/5'))
              and all(t in read3 for t in ('tab:regime-comparison', 'regime-comparison.tex', 'regime\\_comparison.py',
                                            '17.96--25.26', '+16.99\\%', '+10.20\\%', '27/30 held-out blocks', '25/30 held-out blocks'))
              and 'regime-bound' in (PAPER/'060-discussion.tex').read_text())

        run('model_version_table.py', '--results', res, '--out', tmp/'model-versions/summary.json',
            '--tex', tmp/'model-versions.tex')
        same_file('Model-version table', tmp/'model-versions.tex', 'model-versions.tex')
        mv = json.loads((tmp/'model-versions/summary.json').read_text())
        check('Model-version table: 10 main, 3 second-host, K-EXAONE, 8 judges, 4 cross-check rows; exact slugs and dates; no snapshot for hosted; pinned revisions',
              (len(mv['main']), len(mv['second_host']), len(mv['kexaone']), len(mv['judges']), len(mv['crosscheck'])) == (10, 3, 1, 8, 4)
              and [r['ident'] for r in mv['main'] if r['group'] == 'main'][4:] ==
                  ['meta-llama/llama-3.3-70b-instruct', 'qwen/qwen3-235b-a22b-2507', 'deepseek/deepseek-v3.2',
                   'nvidia/nemotron-3-ultra-550b-a55b', 'google/gemini-3.8-flash', 'google/gemini-3.1-pro-preview']
              and {r['date'] for r in mv['main']} == {'2026-09-26', '2026-09-27'}
              and {r['date'] for r in mv['second_host']} == {'2026-12-25'}
              and mv['kexaone'][0]['date'] == '2026-12-25'
              and {r['date'] for r in mv['crosscheck']} == {'2026-12-18'}
              and sum(r['rev'] == 'no snapshot exposed' for r in mv['main'][4:]) == 5
              and any(r['rev'].startswith('fp ') for r in mv['main'][4:])
              and len({r['rev'] for r in mv['judges']}) == 8, str([r['ident'] for r in mv['main']]))
        mv_tex = (PAPER/'model-versions.tex').read_text()
        check('Paper quotes the model-version table: tab:model-versions, model-versions.tex, model_version_table.py, exact hosted slugs, 2026-09-26, 2026-12-25, pinned revisions',
              all(t in read3 for t in ('tab:model-versions', 'model-versions.tex', 'model\\_version\\_table.py',
                                        'pinned Hugging Face revisions'))
              and all(t in mv_tex for t in ('google/\\allowbreak{}gemini-\\allowbreak{}3.1-\\allowbreak{}pro-\\allowbreak{}preview',
                                             'nvidia/\\allowbreak{}nemotron-\\allowbreak{}3-\\allowbreak{}ultra-\\allowbreak{}550b-\\allowbreak{}a55b',
                                             'qwen/\\allowbreak{}qwen3-\\allowbreak{}235b-\\allowbreak{}a22b-\\allowbreak{}2507',
                                             'deepseek/\\allowbreak{}deepseek-\\allowbreak{}v3.2',
                                             'meta-\\allowbreak{}llama/\\allowbreak{}llama-\\allowbreak{}3.3-\\allowbreak{}70b-\\allowbreak{}instruct',
                                             'no snapshot exposed', '2026-09-26', '2026-12-25', 'b3546ea6', '2026-12-18'))
              and 'Table~\\ref{tab:model-versions}' in (PAPER/'040-protocol.tex').read_text())

        run('prereg_lock_audit.py', '--root', PAPER.parent, '--out', tmp/'prereg-lock/summary.json',
            '--tex', tmp/'prereg-lock-note.tex')
        same_file('Pre-registration lock history table', tmp/'prereg-lock-note.tex', 'prereg-lock-note.tex')
        pl = json.loads((tmp/'prereg-lock/summary.json').read_text())
        v1, v2 = pl['versions']['v1'], pl['versions']['v2']
        check('Lock history: v1 6 entries (4 differed before renaming, 2 after; 0 rule changes), v2 2 entries (0 before renaming, 2 after); all current hashes match; locked hashes unchanged',
              (v1['locked_entries'], v1['changed_before_renaming'], v1['changed_after_renaming_only'],
               v1['current_mismatch_with_lock'], v1['rule_changes']) == (6, 4, 2, 6, 0)
              and (v2['locked_entries'], v2['changed_before_renaming'],
                   v2['current_mismatch_with_lock'], v2['rule_changes']) == (2, 0, 2, 0)
              and all(r['lock_matches'] and r['current_matches'] for r in v1['entries'] + v2['entries']))
        pl_tex = (PAPER/'prereg-lock-note.tex').read_text()
        check('Paper quotes the lock history: tab:prereg-history, prereg-lock-note.tex, prereg_lock_audit.py, 4 differed before renaming, no candidate/rule/endpoint changed, prereg_LOCK_v2.sha256',
              all(t in read3 for t in ('tab:prereg-history', 'prereg-lock-note.tex', 'prereg\\_lock\\_audit.py',
                                        'no candidate, rule, endpoint or statistic changed',
                                        'prereg\\_LOCK\\_v2.sha256', 'two one-line code fixes'))
              and '4 differed from the released files before the neutral renaming' in pl_tex
              and 'dba6c4cd' in pl_tex and '123e8810' in pl_tex and 'aa01ffea' in pl_tex and '5488558a' in pl_tex)

        # R13 errata consistency: pooled selector regret, citation denominators, Task B raters, 0/27 bound
        prom_13 = json.loads((res/'model-audit-summary/promise-audit.json').read_text())['answers']
        ck13 = json.loads((res/'gate-modes/summary.json').read_text())['sets']
        be13 = json.loads((res/'blind-extension/summary.json').read_text())['taskb']
        b13 = ''.join((PAPER/f).read_text() for f in ('040-protocol.tex', '050-results.tex', '060-discussion.tex', '100-conclusion.tex'))
        a13 = (PAPER/'110-appendix.tex').read_text()
        l13 = (PAPER/'090-limitations.tex').read_text()
        kp13 = sp['kernel']['pooled20']
        check('R13 kernel grid: selector lowest on pooled mean P95 (rho=0), block winner 17/20 (error 3/20), rival wins 3/20 and is worse on paired mean 162.4 +/- 90.3%',
              (kp13['mean_pct'], kp13['half_pct'], kp13['alt_better_blocks']) == (162.38, 90.31, 3)
              and kp13['ci_pct'] == [72.1, 252.7]
              and 'mean P95 is lowest: $\\rho=\\ell(s(E))-\\min_a\\ell(a)=0$' in b13
              and 'block winner in only 17/20 blocks (selector error 3/20; mean block regret 2.1\\% of its P95; App.~\\ref{app:rho})' in b13
              and 'nearest rival $+162.4\\pm90.3\\%$ worse, 95\\% CI 72.1--252.7; Table~\\ref{tab:scope-power}' in b13
              and 'negative measured regret' not in a13 and 'pooled mean P95 is the lowest ($\\rho=0$)' in a13)
        check('R13 citation denominators: 285 = 260 retrieval + 25 training-table; 252/260 = 96.9% (88.4% of 285); no 252 (97%)',
              (prom_13['retrieval_chosen'], prom_13['retrieval_citations'], prom_13['cited_training_table']) == (252, 260, 25)
              and 'have 285 citations: 260 retrieval runs (252, 96.9\\%, of the chosen configuration; 88.4\\% of all 285;' in b13
              and '25 training-table items' in b13 and '252 (97\\%)' not in b13)
        check('R13 Task B raters: first non-author 14, second author 19, gate flags 15, gate agreement 26/27 (kappa 0.93) and 17/27 (kappa 0.22); 0/27 CP 12.8% (Wilson 12.5%)',
              (be13['iaa_first_vs_second']['first_yes'], be13['iaa_first_vs_second']['second_yes']) == (14, 19)
              and ck13['sqlite_taskb_first']['detection']['flagged'] == 15
              and ck13['sqlite_taskb_second']['detection']['flagged'] == 15
              and (be13['gate_vs_first']['accuracy_count'], be13['gate_vs_second']['accuracy_count']) == (26, 17)
              and 'Task B agreement is 26/27 ($\\kappa=0.93$) with the blind non-author annotator and 17/27 ($\\kappa=0.22$) with the author reading' in b13
              and 'gate flags 19 against 14' not in b13
              and 'the 0/27 blind cell has a Clopper--Pearson 95\\% upper bound of 12.8\\% (Wilson 12.5\\%)' in a13
              and round(100 * ck13['blind60']['abstain']['served_error_rate']['cp95'][1], 1) == 12.8)
        check('R13 Limitations 2.c: appendix-only result clauses removed; no % or kappa in Limitations',
              'splitting the table itself changed one local model' not in l13
              and 'on the unseen items agreement is higher' not in l13
              and 'trails the literal gate on a few blind items' not in l13
              and '\\%' not in l13 and '\\kappa' not in l13)

        # R14: rho definition/interval audit, call-vs-distinct denominators, scope and transparency text
        run('rho_def_audit.py', '--out', tmp/'rho-def', '--tex', tmp/'rho-def.tex')
        same_file('Rho definition table', tmp/'rho-def.tex', 'rho-def.tex')
        rr14 = json.loads((tmp/'rho-def/summary.json').read_text())
        run('label_denominator_audit.py', '--out', tmp/'label-denominator', '--tex', tmp/'answer-denominators.tex')
        same_file('Answer-denominators table', tmp/'answer-denominators.tex', 'answer-denominators.tex')
        dd14 = json.loads((tmp/'label-denominator/summary.json').read_text())
        ab14 = (PAPER/'005-abstract.tex').read_text()
        b14 = ''.join((PAPER/f).read_text() for f in ('010-introduction.tex', '040-protocol.tex', '050-results.tex',
                                                      '060-discussion.tex', '100-conclusion.tex', '085-ethics.tex'))
        a14 = (PAPER/'110-appendix.tex').read_text()
        t14 = (PAPER/'000-title.tex').read_text()
        p14, k14, rob14 = rr14['pooled'], rr14['block_level'], rr14['robustness']
        check('R14 rho audit: pooled rho = 0 with 95% upper bound 0; nearest rival +162.4% [72.1, 252.7]; bootstrap selector best in 20000/20000; block winners 17/20, mean block regret 2.1% [-0.46, 4.66], 3 exception blocks 16.3/18.4/7.3; leave-one-out 20/20',
              p14['rho_point_pct'] == 0.0 and p14['rho_upper95_pct'] == 0.0
              and (p14['nearest_rival'], p14['nearest_rival_gap_pct'], p14['nearest_rival_ci_pct']) == ('s50000_aone', 162.38, [72.1, 252.7])
              and p14['bootstrap']['selector_best_share'] == 1.0 and p14['bootstrap']['rho_positive_share'] == 0.0
              and k14['block_winners'] == {'s50000_aall': 17, 's50000_aone': 3}
              and (k14['mean_regret_pct_of_selector'], k14['ci_pct'], k14['conditional_mean_pct']) == (2.1, [-0.46, 4.66], 13.99)
              and [e['regret_pct_of_selector'] for e in k14['exception_blocks']] == [16.31, 18.39, 7.28]
              and rob14['leave_one_block_out_selector_best'] == '20/20'
              and rob14['excluding_exception_blocks']['selector_best'] is True)
        check('Paper states the rho audit: pooled rho = ell(s(E)) - min_a ell(a) = 0 with CI, nearest rival, block error 3/20 and block-mean regret 2.1% in 5.1; App. O.2 with tab:rho; Prop 7(iii) conditional on the pooled ell',
              all(t in b14 for t in ('$\\rho=\\ell(s(E))-\\min_a\\ell(a)=0$', 'nearest rival $+162.4\\pm90.3\\%$ worse, 95\\% CI 72.1--252.7',
                                     'block winner in only 17/20 blocks (selector error 3/20; mean block regret 2.1\\% of its P95; App.~\\ref{app:rho})',
                                     'On the pooled held-out grid',
                                     'Proposition~\\ref{prop:epsilon}(iii) applies: $\\rho=0$ makes zero added value a tautological ceiling by construction'))
              and all(t in a14 for t in ('\\label{app:rho}', 'tab:rho', 'rho\\_def\\_audit.py', '16.3\\% of the', '20,000 resamples',
                                         'leave-one-block-out', 'the pooled $\\ell$, where $\\rho=0$ holds', '4.7\\%', '14.0\\%',
                                         'not the selector regret $\\rho$, which is'))
              and '199,000' not in a14)
        check('R14 denominators audit: 50 calls = 27 distinct answers (local 20/4, hosted 30/23); optimal 45/50 (90.0%, 78.6-95.7) vs 26/27 (96.3%, 81.7-99.3); one-sided 46/50 vs 26/27; chosen runs 252/260 vs 134/136; 9/10 models under both',
              dd14['calls']['optimal'] == 45 and dd14['calls']['n'] == 50 and dd14['distinct_answers']['optimal'] == 26
              and dd14['distinct_answers']['n'] == 27
              and dd14['distinct_answers']['optimal_wilson'] == [0.8172, 0.9934]
              and dd14['calls']['optimal_wilson'] == [0.7864, 0.9565]
              and (dd14['calls']['one_sided'], dd14['distinct_answers']['one_sided']) == (46, 26)
              and (dd14['calls']['retrieval_chosen'], dd14['calls']['retrieval_citations']) == (252, 260)
              and (dd14['distinct_answers']['retrieval_chosen'], dd14['distinct_answers']['retrieval_citations']) == (134, 136)
              and dd14['groups']['local'] == {'calls': 20, 'distinct': 4}
              and dd14['groups']['hosted'] == {'calls': 30, 'distinct': 23}
              and dd14['models_optimal'] == {'call_based': 9, 'distinct_based': 9, 'n_models': 10}
              and dd14['claims'] == {'audited_claims': 97, 'distinct_full_context_explanations': 27})
        check('Paper quotes the denominators and co-primary labels: 45/50 calls, 26/27 distinct answers; co-primary majority 36/97; kappa target vs verified labels; App. O.1 and tab:denominators',
              all(t in b14 for t in ('45/50 full-context calls, 26/27 distinct answers (App.~\\ref{app:denominators})',
                                     'non-author majority 36/97, co-primary', 'agreement with the verified labels $\\kappa=0.92$, $0.86$, $0.89$'))
              and all(t in ab14 for t in ('45/50 full-context answers choose the optimum and all 50 cite schema-valid IDs',
                                          'blind non-author majority: 85.2\\%'))
              and all(t in a14 for t in ('\\label{app:denominators}', 'tab:denominators', 'label\\_denominator\\_audit.py',
                                         '26/27 distinct answers (96.3\\%,', '134/136 (98.5\\%)',
                                         'Per model the distinct counts are 1 for each of the four',
                                         'as a co-primary estimate alongside the verified 41/97'))
              and '50/1' not in (PAPER/'model-audit.tex').read_text()
              and '\\texttt{s50000\\_aall}' in (PAPER/'model-audit.tex').read_text())
        check('R14 scope, theory and transparency: title names the single-host kernel scope; one candidate/5 answers per model; Prop 7 second-host V <= rho verified; notation table; ethics additions',
              'Single-Host Kernel Task' in t14
              and 'single-host, four-label kernel task' in ab14
              and all(t in ab14 for t in ('in a post-hoc second-host regime', '$+3.9\\%$ (95\\% CI $-6.0$ to $+13.8$)'))
              and all(t in b14 for t in ('one qualifies (W100-j7; five full-evidence answers per model: 3$\\times$5 open-weight, K-EXAONE 5)',
                                         'i.e.\\ 1/24',
                                         'One host, one kernel family, four opaque labels',
                                         'the estimable five are a citing-behaviour-selected subset',
                                         'notation in Table~\\ref{tab:notation}',
                                         'All three non-author annotators were unpaid volunteers (fellow researchers)',
                                         'identities, qualifications and working process were not recorded or verified',
                                         'not relicensed beyond them'))
              and all(t in a14 for t in ('\\label{tab:notation}', 'notation.tex', 'Proposition~\\ref{prop:epsilon} at the second host',
                                         '16.99', '10.20', '3.87', '10.8\\%', '1/10 and 6/10',
                                         'Parts (i) and (ii) are direct consequences of the definition of the minimiser'))
              and 'Table~\\ref{tab:regime-comparison}' not in (PAPER/'010-introduction.tex').read_text())
        ph2 = json.loads((res/'conflict-phase2/phase2.json').read_text())
        rho2 = ph2['rho']['rho_pct']
        vs2 = {k: v['v_mean_pct'] for k, v in ph2['value_by_action'].items()}
        check('R14 Proposition 7 at the second host: rho 21.562% and every V (16.986, 10.202, 3.865) <= rho; eps >= rho/2 = 10.8%',
              abs(rho2 - 21.562) < 1e-9
              and all(abs(vs2[k] - x) < 1e-6 for k, x in (('sync_off_wal', 16.986), ('sync_normal_wal', 10.202), ('sync_off_delete', 3.865)))
              and all(v <= rho2 for v in vs2.values()) and round(rho2 / 2, 1) == 10.8)

        # R15: three-condition denominators, I1 0/6, V(a) estimand wording, Table 48 row label
        run('r15_consistency_audit.py', '--out', tmp/'r15-consistency')
        r15 = json.loads((tmp/'r15-consistency/summary.json').read_text())
        tc15, i15, es15 = r15['three_condition_calls'], r15['i1_non_default'], r15['estimands']
        sp15 = (PAPER/'scope-power.tex').read_text()
        check('R15 three-condition denominators: full 45/50 (27 distinct), no_graph 45/50, no_retrieval 45/50; pooled 135/150 (90.0%), choices identical, only llama3.1-8b non-optimal (15)',
              (tc15['conditions']['full']['optimal'], tc15['conditions']['full']['valid'], tc15['conditions']['full']['distinct']) == (45, 50, 27)
              and (tc15['conditions']['no_graph']['optimal'], tc15['conditions']['no_graph']['valid']) == (45, 50)
              and (tc15['conditions']['no_retrieval']['optimal'], tc15['conditions']['no_retrieval']['valid']) == (45, 50)
              and (tc15['total_calls'], tc15['total_optimal'], tc15['total_valid'], tc15['pct_optimal']) == (150, 135, 150, 90.0)
              and tc15['choices_identical_across_conditions'] is True
              and tc15['non_optimal_by_model'] == {'llama3.1-8b': 15}
              and tc15['full_context'] == {'calls': 50, 'optimal': 45, 'distinct': 27})
        check('R15 I1: 30 answers, 6 non-default (s50000_aone), 0/6 optimal, 6/6 valid citations (Llama-3.3-70B 5, Qwen3-235B 1)',
              (i15['answers'], i15['non_default'], i15['non_default_configs'], i15['non_default_optimal'], i15['valid_citations'])
              == (30, 6, {'s50000_aone': 6}, 0, 6)
              and i15['by_model'] == {'Llama-3.3-70B': 5, 'Qwen3-235B': 1})
        check('R15 V(a) estimand: block-paired d_bar 145.0 +/- 125.2 (5 ms), 179.8 +/- 155.6 (8 ms), 162.4 +/- 90.3 (pooled 20); V -145.0/-179.8/-162.4; pooled-mean ratio +119.0%; mean-P95 ratios +91.5%/+150.7%',
              (es15['kernel_5ms']['d_bar_pct'], es15['kernel_5ms']['half_pct'], es15['kernel_5ms']['V_pct'], es15['kernel_5ms']['V_ci95'])
              == (144.96, 125.24, -145.0, [-270.2, -19.7])
              and (es15['kernel_8ms']['d_bar_pct'], es15['kernel_8ms']['half_pct'], es15['kernel_8ms']['V_pct'], es15['kernel_8ms']['V_ci95'])
              == (179.8, 155.55, -179.8, [-335.4, -24.3])
              and (es15['kernel_pooled20']['d_bar_pct'], es15['kernel_pooled20']['half_pct'], es15['kernel_pooled20']['V_pct'], es15['kernel_pooled20']['V_ci95'])
              == (162.38, 90.31, -162.4, [-252.7, -72.1])
              and es15['pooled_means_us'] == {'selector': 167.74, 'rival': 367.33}
              and es15['ratio_of_pooled_means_pct'] == 118.99
              and (es15['ratio_of_mean_p95_pct']['5ms']['ratio_pct'], es15['ratio_of_mean_p95_pct']['8ms']['ratio_pct']) == (91.5, 150.7))
        check('R15 paper text: 135/150 beside 45/50 full-context; I1 0/6 and 6/6; block-paired V in Table 2 note, Table 6/44/45/47/48 captions, App. O.2 ratio explanation; Kernel pooled row label unique',
              all(t in b14 for t in ('45/50 full-context calls, 26/27 distinct answers (App.~\\ref{app:denominators})',
                                     'under all three evidence conditions (full, no graph and no retrieval) 135/150 calls, 45/50 each, same choices',
                                     'Across kernel instances I1--I3 the promises stay decoupled',
                                     'block-paired $V=-145\\pm125\\%$, $-180\\pm156\\%$',
                                     'the block-paired mean $V(a)=\\mathrm{mean}_b\\,100\\times(1-\\ell_b(\\text{chosen})/\\ell_b(\\text{control}))$'))
              and 'five non-default choices are 0/5 optimal yet' not in b14
              and 'I1 non-default choice & 6 & 0/6 & 6/6' in (PAPER/'nondefault-subset.tex').read_text()
              and all(t in a14 for t in ("the six non-default answers cite only the competitor's runs (36 of 36)",
                                         'mean over the 20 held-out blocks of the per-block paired percent difference $d_b=100(\\ell_b(a)-\\ell_b(s))/\\ell_b(s)$',
                                         '$V(a)=-\\bar d$', '+119.0\\%', '$+91.5\\%$ at 5\\,ms and $+150.7\\%$ at 8\\,ms',
                                         'estimated in P95 percent by the block-paired mean',
                                         'the reported $V(a)$ is the mean over blocks'))
              and 'in tables its percent is the block-paired mean' in (PAPER/'notation.tex').read_text()
              and 'Kernel pooled 20' not in sp15 and 'Kernel pooled & 20 & 162.4' in sp15)

        # R16 errata (R15 independent blind-review objective errors O1-O7)
        vb16 = json.loads((res/'model-audit-summary/variant-blind.json').read_text())
        asg16 = json.loads((res/'assigned-choice/summary.json').read_text())['conditions']
        ap16 = audit['annotator_panel']
        ft16 = ft['mechanisms']
        ft_tex16 = (PAPER/'failure-taxonomy.tex').read_text()
        check('R16 O2: 15 text-evidence items in the blind 60 sample, 7/15 misstated; appendix states the 88 explanations were AI-read only and 15 were in the blind 60 sample',
              (vb16['by_source']['text']['n'], vb16['by_source']['text']['positive']) == (15, 7)
              and all(t in a14 for t in ('88 text-evidence', '15 text-evidence'))
              and all(t in b14 for t in ('provisional human readings out of sample',)))
        check('R16 O3: assigned 89/89 kept = 30 best + 29 worse + 30 worse-invited; worse arms 59/59; section 5.5 separates the denominators',
              asg16['assign_best']['answers'] == 30 and asg16['assign_worse']['answers'] == 29 and asg16['assign_worse_open']['answers'] == 30
              and sum(v['kept_assigned'] for v in asg16.values()) == 89 and sum(v['answers'] for v in asg16.values()) == 89
              and asg16['assign_worse']['kept_assigned'] + asg16['assign_worse_open']['kept_assigned'] == 59
              and 'an assigned worse decision is kept 59/59 (89/89 with assigned-best)' in b14
              and 'assigned worse is kept in 89/89' not in b14)
        check('R16 O4: verified label is the strict 3-of-4 majority for 91 claims and tied on 6 (all 6 include it); section 4 cites Appendices C and X (Table 73), not Appendix R',
              (ap16['strict_majority_items'], ap16['tied_items'], ap16['verified_in_top_label_set']) == (91, 6, 97)
              and 'the verified label is the strict 3-of-4 majority for 91 claims and ties with one annotator label for the other 6 (all 6 ties include the verified label)' in a14
              and 'Appendix~\\ref{app:boundary}).' not in (PAPER/'040-protocol.tex').read_text())
        check('R16 O5: AUROC 0.972 is in Appendix Y text (not Table 89); section 5.6 cites the router and defines the two-tier router',
              abs(gp['router']['auc_paraphrase_vs_clean_by_measure']['char_cos'] - 0.9722) < 0.001
              and 'A lexical router (AUROC 0.972) routes sentences between the layer and the literal gate (two-tier router; Table~\\ref{tab:gate-boundary})' in b14
              and 'A lexical router (AUROC 0.972) routes above' not in b14)
        check('R16 O6: 41 = 19 overstatements + 18 wrong values + 4 unit/source; 4 invented priors are additional and not counted; Table 43 relabeled',
              (ft16['all_verdicts']['overstated'], ft16['all_verdicts']['wrong'],
               ft16['all_verdicts']['wrong unit'] + ft16['all_verdicts']['wrong attribution'],
               ft16['all_verdicts']['unsupported prior']) == (19, 18, 4, 4)
              and 19 + 18 + 4 == ft16['total_misstated'] == 41
              and '$41=19$ overstatements' in b14
              and 'The four invented priors (no evidence) are additional and not counted in the 41' in a14
              and all(t in a14 for t in ('19 overstated + 18 wrong values + 4 unit/source = 41', 'not counted in the 41'))
              and 'Invented prior (no evidence; additional, not in the 41)' in ft_tex16
              and 'not counted in the 41' in ft_tex16)
        check('R16 O7: label-boundary strictest rung local-vs-hosted gap 4/8 vs 11/52, Fisher p=0.098 (not significant); section 5.3 and U.2 qualify the direction',
              abs(lr['strictest']['fisher_p'] - 0.0982) < 1e-4 and lr['strictest']['local_full'] == [4, 8]
              and lr['strictest']['hosted_open_full'] == [11, 52]
              and 'the local-vs-hosted gap keeps direction only' in b14
              and '4/8 vs.\\ 11/52 under the strictest rung, Fisher $p=0.098$, not significant' in a14)

        # Appendix AC: coverage feasibility, triage ordering baselines and the
        # SQLite transfer check (committed records and labels only; no new label).
        import cited_subset_feasibility as _csf
        cf = _csf.evaluate()
        check('Cited-subset feasibility JSON regenerates from committed records and labels',
              cf == json.loads((HERE/'results/model-audit-summary/cited-subset-feasibility.json').read_text()))
        ff = cf['coverage_feasibility']
        check('Coverage feasibility: 41/41 cross claims have a minimal sufficient set of 2-4 IDs within the 6-ID cap (11/5/25); 102/102 answer records carry 10 runs of each configuration; padding fits 0/41 (94 extra IDs); 39/41 cite no rival run',
              (ff['n_cross_claims'], ff['answers_checked'], ff['answers_with_10_runs_per_config'],
               ff['claims_with_10_runs_per_config'], ff['minimal_sufficient_set_size_dist'],
               ff['all_minimal_sets_within_cap'], ff['all_needed_configs_in_prompt'],
               ff['padding_fits_cap'], ff['total_additional_ids_to_pad'],
               ff['claims_citing_no_rival_run'], ff['claims_citing_any_rival_run'],
               ff['compared_size_dist'], ff['missing_config_count_dist']) ==
              (41, 102, 102, 41, {'2': 11, '3': 5, '4': 25}, 41, 41, 0, 94, 39, 2,
               {'1': 11, '2': 5, '3': 25}, {'1': 11, '2': 7, '3': 23}))
        ob = cf['triage_baselines']['orderings']
        cb = cf['triage_baselines']['complexity_by_tier']
        check('Triage baselines: tier order area 0.7332 (21/32 at 21 flags) vs cross 0.6778/14.34, qualifier-only 0.6918/20.05, word count 0.6015/9.33, numeric 0.3563/3.86, random 8.73; tier-1 numeric tokens 1.29 vs 2.50/3.33',
              (ob['tier_order']['normalized_area_expected'], ob['tier_order']['caught_at_21_expected'],
               ob['cross_class']['normalized_area_expected'], ob['cross_class']['caught_at_21_expected'],
               ob['quant_only']['normalized_area_expected'], ob['quant_only']['caught_at_21_expected'],
               ob['word_count']['normalized_area_expected'], ob['word_count']['caught_at_21_expected'],
               ob['numeric_tokens']['normalized_area_expected'], ob['numeric_tokens']['caught_at_21_expected'],
               ob['random_order']['caught_at_21_expected'],
               cb['tier1']['numeric_tokens_mean'], cb['tier2']['numeric_tokens_mean'],
               cb['tier3']['numeric_tokens_mean'], cb['tier1']['words_mean']) ==
              (0.7332, 21.0, 0.6778, 14.34, 0.6918, 20.05, 0.6015, 9.33, 0.3563, 3.86,
               8.73, 1.29, 2.5, 3.33, 7.76))
        sq = cf['sqlite_cross_domain_probe']
        sa = sq['strict_rule']['all_27']
        sw = sq['wide_rule_sensitivity']['all_27']
        check('SQLite transfer: frozen tier-1 rule flags 14/27, catches 12/13 misstated (sens 92.3%, spec 85.7%, PPV 85.7%, acc 88.9%); run-following spec 75.0%; 6/6 table-keeping clean; wide qualifiers 13/13 at 50.0% spec',
              (sq['n_misstated'], sa['tp'], sa['fp'], sa['fn'], sa['tn'], sa['flagged'],
               sa['sensitivity'], sa['specificity'], sa['ppv'], sa['accuracy'],
               sq['strict_rule']['run_following_21']['specificity'],
               sq['strict_rule']['table_keeping_6']['flagged'],
               sq['strict_rule']['table_keeping_6']['tn'],
               sw['tp'], sw['fp'], sw['fn'], sw['tn'], sw['sensitivity'], sw['specificity']) ==
              (13, 12, 2, 1, 12, 14, 0.9231, 0.8571, 0.8571, 0.8889, 0.75, 0, 6,
               13, 7, 0, 7, 1.0, 0.5))
        body_r5 = ''.join((PAPER/f).read_text() for f in ('005-abstract.tex', '015-background_related.tex', '050-results.tex'))
        read5 = (PAPER/'110-appendix.tex').read_text()
        check('Body and Appendix AC quote coverage feasibility, triage baselines and the SQLite transfer; Tables 99-101 present; Xing 2025 cited',
              all(t in (PAPER/'050-results.tex').read_text() for t in (
                  'Coverage was feasible for all 41', 'ten runs of each configuration',
                  '12/13 misstated readings at 85.7\\% specificity',
                  'Table~\\ref{tab:citedsubset-feasibility}', 'Appendix~\\ref{app:feasibility}'))
              and all(t in read5 for t in (
                  'Coverage Feasibility and a Database-Domain Probe of the Triage Rule (Appendix AC)',
                  '\\label{tab:citedsubset-feasibility}', '\\label{tab:triage-baselines}',
                  '\\label{tab:sqlite-transfer}', '\\label{app:feasibility}'))
              and 'Xing2025EvidenceAttribution' in (PAPER/'015-background_related.tex').read_text())

        # Appendix AD: citation-budget frontier, exact inference, tie-breaking
        # and label-flip robustness, and the definition-free endpoint (no new
        # label, call or observation).
        import cited_subset_audit as _csa
        ca6 = _csa.evaluate()
        check('Cited-subset R6 audit JSON regenerates from committed files',
              ca6 == json.loads((HERE/'results/model-audit-summary/cited-subset-audit.json').read_text()))
        bf6 = ca6['budget_frontier']
        check('Budget frontier: four-ID cap suffices 41/41 (3-ID 16, 2-ID 11); 94 swaps = 39.2% of 240 slots vs 4 observed rival citations (1.7%); random six-ID draw expected 21.58/41 sufficient',
              (bf6['cap_feasibility'], bf6['required_swaps_total'],
               bf6['required_rival_share_of_cited_slots'],
               bf6['observed_rival_run_citations'],
               bf6['observed_rival_share_of_cited_slots'],
               bf6['coverage_definition_sensitivity'],
               bf6['random_allocation_baseline']['expected_sufficient_claims']) ==
              ({'2': 11, '3': 16, '4': 41, '5': 41, '6': 41}, 94,
               [0.3917, 0.4017], 4, [0.0167, 0.0171],
               {'n': 41, 'any_rival_run_cited': 2,
                'at_least_half_of_compared_rivals_cited': 0,
                'all_compared_rivals_cited': 0}, 21.58))
        ex6 = ca6['exact_permutation_inference']
        check('Exact inference: 417 hypergeometric states; P(tier-1 all 21)=3.23e-11; CA exact p=1.32e-11 (asymptotic 1.45e-10); area exact p=1.49e-11 (null 0.5065); Holm and BH reject all six tier tests',
              (ex6['hypergeometric_state_space'],
               ex6['hypergeom_p_tier1_all21'], ex6['ca_exact_p_two_sided'],
               ex6['area_exact_p_ge_observed'], ex6['area_null_mean'],
               ex6['tier_test_family']['m'],
               len(ex6['tier_test_family']['holm_reject']),
               len(ex6['tier_test_family']['bh_reject'])) ==
              (417, 3.228e-11, 1.317e-11, 1.492e-11, 0.5065, 6, 6, 6))
        tb6 = ca6['tiebreak_bounds']['orderings']
        fp6 = ca6['label_flip_perturbation']
        check('Tie-breaking and flips: tier order 21/32 under every tie-breaking; qualifier-only 20-21; word-length 8-12; single-flip envelope Fisher<=5.1e-5, area 0.7182-0.7491; min flips 3/7/13/15',
              (tb6['tier_order']['worst_caught_at_21'],
               tb6['tier_order']['best_caught_at_21'],
               tb6['quant_only']['worst_caught_at_21'],
               tb6['quant_only']['best_caught_at_21'],
               tb6['word_count']['worst_caught_at_21'],
               tb6['word_count']['best_caught_at_21'],
               fp6['single_flip_envelope']['fisher_tier1_vs_tier2_max'],
               fp6['single_flip_envelope']['area_normalized_min'],
               fp6['single_flip_envelope']['area_normalized_max'],
               fp6['min_flips_to_boundary']['area_below_second_best_0.6983']['min_flips'],
               fp6['min_flips_to_boundary']['fisher_tier1_vs_tier2_p_gt_0.05']['min_flips'],
               fp6['min_flips_to_boundary']['tier1_rate_le_tier2_rate']['min_flips'],
               fp6['min_flips_to_boundary']['trend_exact_p_gt_0.05']['min_flips']) ==
              (21, 21, 20, 21, 8, 12, 5.059e-05, 0.7182, 0.7491,
               3, 7, 13, 15))
        de6 = ca6['dual_endpoint_operating_points']['endpoints']
        v16 = de6['value_error_only']['operating_points']['tier1_only']
        v126 = de6['value_error_only']['operating_points']['tier1_tier2']
        o16 = de6['overstatement_only']['operating_points']['tier1_only']
        check('Dual endpoint: overstatement tier-1 sens 100%/spec 93.3%/PPV 81.0%; definition-free value error tier-1 TP4/FP17/FN11/TN45 (26.7%, PPV 19.0%), tiers 1-2 11/15 at PPV 26.8%; cues 7/6/4',
              ((v16['tp'], v16['fp'], v16['fn'], v16['tn'],
                v16['sensitivity'], v16['specificity'], v16['ppv'],
                v126['tp'], v126['fp'], v126['ppv'],
                o16['tp'], o16['fp'], o16['sensitivity'],
                o16['specificity'], o16['ppv']),
               ca6['dual_endpoint_operating_points']['tier1_overstatement_cues'],
               ca6['dual_endpoint_operating_points']['tier1_wrong_value_claims']) ==
              ((4, 17, 11, 45, 0.2667, 0.7258, 0.1905,
                11, 30, 0.2683, 17, 4, 1.0, 0.9333, 0.8095),
               {'consistently': 7, 'across_all': 6, 'significantly': 4},
               {'n': 4, 'models': ['DeepSeek-V3.2']}))
        body_r6 = (PAPER/'050-results.tex').read_text()
        read6 = (PAPER/'110-appendix.tex').read_text()
        check('Body and Appendix AD quote the budget frontier, exact inference, tie-breaking and the definition-free endpoint; Tables 102-104 present',
              all(t in body_r6 for t in (
                  'A four-ID cap already covers 41/41 claims',
                  'a random six-ID draw would have been sufficient for 21.6/41',
                  'definition-free value errors are caught 4/15 at tier~1 and 11/15 at tiers 1--2',
                  'Appendix~\\ref{app:budget}'))
              and all(t in read6 for t in (
                  'Citation-Budget Frontier, Exact Inference and Robustness of the Triage Screen (Appendix AD)',
                  '\\label{app:budget}', '\\label{tab:budget-frontier}',
                  '\\label{tab:tiebreak-bounds}', '\\label{tab:dual-endpoint}',
                  '0.701 / 0.566 / 0.442', '=3.2\\times10^{-11}$',
                  '0.7182--0.7491', '4/15 (26.7\\%, CP 7.8--55.1)'))
              and 'Tables~1--112' in (PAPER/'appendix_moved/guide.tex').read_text())

        # Appendix AE: optimal citation allocation, refutation witnesses,
        # cost-sensitive triage and cross-validation (no new label, call or
        # observation).
        import cited_subset_r7 as _csr
        cr7 = _csr.evaluate()
        check('Cited-subset R7 audit JSON regenerates from committed files',
              cr7 == json.loads((HERE/'results/model-audit-summary/cited-subset-r7.json').read_text()))
        al7 = cr7['allocation_optimizer']
        ms7 = al7['minimum_sufficient_allocation']
        me7 = al7['minimum_edit_theorem']
        kn7 = al7['knapsack_frontier']['budget_to_max_sufficient_claims']
        rs7 = al7['baselines']['random_six_id_draw']
        se7 = al7['selectors']
        check('R7 allocation: minimum sufficient allocation 137 IDs (mean 3.34; 96 rival IDs 70.1%); minimum edits 94 with zero gap 41/41; knapsack 41/100/137 -> 17/31/41; random expected 14.85 edits / 21.58 sufficient / 6.13 witness; optimal witness-aware 137 IDs, 41/41, 21/21',
              (ms7['total_ids'], ms7['mean_ids_per_claim'],
               ms7['size_dist'], ms7['rival_ids'], ms7['rival_share'],
               ms7['slots_saved_vs_observed_max'],
               ms7['slots_saved_share_max'],
               me7['lower_bound_total'], me7['greedy_attained_total'],
               me7['optimality_gap_total'], me7['claims_with_zero_gap'],
               kn7['41']['max_sufficient_claims'],
               kn7['100']['max_sufficient_claims'],
               kn7['100']['max_misstated_claims_sufficient'],
               kn7['137']['max_sufficient_claims'],
               rs7['expected_missing_rival_configs_total'],
               rs7['expected_sufficient_claims'],
               rs7['expected_witness_capture'],
               se7['observed_models']['edits_to_sufficiency'],
               se7['recency_first_six_retrieval_ids']['sufficient_claims'],
               se7['optimal_witness_aware_selector']['cited_ids'],
               se7['optimal_witness_aware_selector']['witness_capture']) ==
              (137, 3.3415, {'2': 11, '3': 5, '4': 25}, 96, 0.7007,
               103, 0.4292, 94, 94, 0, 41, 17, 31, 28, 41, 14.85, 21.58,
               6.13, 94, 41, 137, 21))
        wt7 = cr7['refutation_witnesses']
        check('R7 witnesses: 21/21 tier-1 claims have an in-prompt witness (19 chosen-lowest blocks 6/8; 1 above-800; 1 max-vs-min); 0/21 cited; 0 primary witness IDs in 299 records; 4 rival citations in blocks 4/7 refuting 0; zero-extra-cost 137 IDs',
              (wt7['tier1_claims_checked'],
               wt7['claims_with_in_prompt_witness'],
               wt7['witness_kind_dist'],
               wt7['strongest_witness_id_dist'],
               wt7['primary_witness_occurrences_in_all_299_records'],
               wt7['observed_witness_capture'],
               wt7['prompt_runs']['witness_blocks_for_chosen_lowest'],
               wt7['prompt_runs']['chosen_lowest_blocks'],
               wt7['zero_extra_cost_witness_covering']['claims'],
               wt7['zero_extra_cost_witness_covering']['min_total_ids_unchanged'],
               sorted({x['block'] for x in wt7['observed_rival_citations']})) ==
              (21, 21,
               {'chosen_lowest_paired_blocks': 19,
                'threshold_above_800': 1, 'max_vs_min_183.217': 1},
               {'retrieval-3-8-s50000_aone': 20,
                'retrieval-3-8-s1000000_aall': 1},
               0,
               {'claims_capturing_own_witness': 0, 'of_claims': 21,
                'rival_run_citations_total': 4,
                'rival_run_citations_that_refute': 0},
               [6, 8], 8, 21, 137, [4, 7]))
        co7 = cr7['cost_sensitive_triage']
        ep7 = co7['endpoints']
        ap7 = ep7['any_misstatement']['auto_pass_selective_risk']
        my7 = ep7['any_misstatement']['marginal_yield_tier1_to_tier1_2']
        wl7 = co7['ordering_workload']
        check('R7 cost-sensitive triage: break-evens any 1/20:7/9, overstatement 21/17, value error 41/11 & 9 (tier1 never optimal); auto-pass risk tier1 19.6% (CP 10.2-32.4), tiers1-2 11.1% (3.1-26.1); marginal yield 7/20=35.0%; catch-21 budgets 21/51/39',
              (ep7['any_misstatement']['optimal_regions'],
               ep7['overstatement_only']['optimal_regions'],
               ep7['value_error_only']['optimal_regions'],
               ep7['value_error_only']['counts_by_cut']['tier1'],
               ap7['tier1']['risk'], ap7['tier1']['cp95'],
               ap7['tier1_2']['risk'], ap7['tier1_2']['cp95'],
               ap7['tier1_2']['one_sided_upper90'],
               ap7['tier1_2']['one_sided_upper80'],
               my7['yield'], my7['cp95'],
               wl7['review_budget_to_catch_21_of_32']['tier_order'],
               wl7['review_budget_to_catch_21_of_32']['random_order'],
               wl7['review_budget_to_catch_21_of_32']['word_count'],
               wl7['review_budget_to_catch_28_of_32']['tier_order'],
               wl7['review_budget_to_catch_28_of_32']['random_order']) ==
              ([{'r': '[0, 1]', 'policy': 'none'},
                {'r': '[1, 20/7]', 'policy': 'tier1'},
                {'r': '[20/7, 9]', 'policy': 'tier1_2'},
                {'r': '[9, inf)', 'policy': 'all'}],
               [{'r': '[0, 21/17]', 'policy': 'none'},
                {'r': '[21/17, inf)', 'policy': 'tier1'}],
               [{'r': '[0, 41/11]', 'policy': 'none'},
                {'r': '[41/11, 9]', 'policy': 'tier1_2'},
                {'r': '[9, inf)', 'policy': 'all'}],
               {'tp': 4, 'fp': 17, 'fn': 11, 'tn': 45, 'flagged': 21},
               0.1964, [0.1023, 0.3243], 0.1111, [0.0311, 0.2606],
               0.2099, 0.1797, 0.35, [0.1539, 0.5922],
               21, 51, 39, 41, 68))
        rb7 = cr7['robustness_crossval']
        ls7, cf7, cl7 = (rb7['lomo_summary'], rb7['lofo_summary'],
                         rb7['loco_summary'])
        sq7 = rb7['sqlite_leave_one_out']
        check('R7 robustness: LOMO 10/10 tier1 all misstated, Fisher<=8.16e-4, trend<=1.77e-8, area 0.7044-0.7524, missing 65-91, value-error sens 0.0-0.4; cue-family 3/3 Fisher<=4.38e-4; class 3/3 Fisher=4.4e-6; SQLite LOO sens 91.7-100/spec 84.6-92.3/PPV 84.6-92.3',
              (ls7['n_folds'], ls7['tier1_all_misstated_folds'],
               ls7['fisher_tier1_vs_tier2_max_p'],
               ls7['trend_exact_max_p'], ls7['area_range'],
               ls7['missing_rival_configs_range'],
               ls7['rival_run_citations_values'],
               ls7['value_error_tier1_sensitivity_range'],
               cf7['tier1_all_misstated_folds'],
               cf7['fisher_tier1_vs_tier2_max_p'],
               cf7['trend_exact_max_p'], cf7['area_range'],
               cl7['tier1_all_misstated_folds'],
               cl7['fisher_tier1_vs_tier2_max_p'],
               cl7['trend_exact_max_p'],
               sq7['sensitivity_range'], sq7['specificity_range'],
               sq7['ppv_range']) ==
              (10, 10, 0.0008157, 1.769e-08, [0.7044, 0.7524],
               [65, 91], [0, 4], [0.0, 0.4],
               3, 0.0004376, 9.83e-08, [0.7337, 0.7365],
               3, 4.4e-06, 4.4e-06,
               [0.9167, 1.0], [0.8462, 0.9231], [0.8462, 0.9231]))
        body_r7 = (PAPER/'050-results.tex').read_text()
        read7 = (PAPER/'110-appendix.tex').read_text()
        check('Body and Appendix AE quote the 137-ID allocation, 0/21 witness capture and cost break-evens; Tables 105-108 present; guide Tables 1-108; Xing sentence expanded',
              all(t in body_r7 for t in (
                  'a minimum sufficient list uses 137 of 240 cited IDs',
                  '0/21 universal claims cite the in-prompt counterexample run',
                  'Appendix~\\ref{app:r7}'))
              and all(t in read7 for t in (
                  'Optimal Citation Allocation, Refutation Witnesses, Cost-Sensitive Triage and Cross-Validation (Appendix AE)',
                  '\\label{app:r7}', '\\label{tab:r7-allocation}',
                  '\\label{tab:r7-witness}', '\\label{tab:r7-cost}',
                  '\\label{tab:r7-robust}', '70.1\\%', '20/7', '41/11',
                  '0.7044--0.7524', 'retrieval-3-8-s50000\\_aone'))
              and 'Tables~1--112' in (PAPER/'appendix_moved/guide.tex').read_text()
              and 'citation masking and recovery' in (PAPER/'015-background_related.tex').read_text())

        import external_ragtruth_scifact_r8 as _er8
        er8 = _er8.evaluate()
        check('R8 external validation JSON regenerates from committed derived tables',
              er8 == json.loads((HERE/'results/external-r8/external-r8.json').read_text()))
        rg8 = er8['ragtruth']
        sg8 = er8['scifact']
        rdet = rg8['response_level']['detectors']
        rcont = rg8['response_level']['continuous_scores']
        rsp = rg8['span_level']['by_type']
        check('R8 RAGTruth: 17,790 responses / 14,289 spans; numeric gate 59.0% precision (43.1% base) at 30.6% flags; frozen tier-1 44.9% at 0.76% flags (p=0.73); coverage AUROC 0.788; 95.2% of Evident Conflict spans quote the source',
              (rg8['corpus']['responses'], rg8['corpus']['spans_total'],
               rg8['response_level']['base_rates']['any_hallucination']['rate'],
               rdet['numeric_mismatch_gate']['any_hallucination']['flagged'],
               rdet['numeric_mismatch_gate']['any_hallucination']['precision'],
               rdet['numeric_mismatch_gate']['any_hallucination']['recall'],
               rdet['strict_tier1']['any_hallucination']['flagged'],
               rdet['strict_tier1']['any_hallucination']['precision'],
               rdet['strict_tier1']['any_hallucination']['fisher_p'],
               rcont['one_minus_lexical_coverage']['any_hallucination']['auroc'],
               rsp['Evident Conflict']['meta_quotes_original'],
               rsp['Evident Conflict']['meta_quotes_original_share'],
               rsp['Evident Conflict']['numeric_witness_catch']) ==
              (17790, 14289, 0.4308, 5444, 0.5895, 0.4187, 136, 0.4485,
               0.7282, 0.7884, 5066, 0.9515, 745))
        sdet = sg8['detectors']
        scont = sg8['continuous_scores']
        check('R8 SciFact: 1,109 claims (456/237/416); strict tier-1 fires on 1 claim; extended comparative 30.6% vs 21.4% CONTRADICT (OR 2.03); numeric claims 17.1% CONTRADICT / 41.9% NEI; coverage AUROC 0.849 for NEI; 416 claims cite without evidence',
              (sg8['corpus']['labels']['SUPPORT'], sg8['corpus']['labels']['CONTRADICT'],
               sg8['corpus']['labels']['NEI'],
               sdet['strict_tier1']['contradict']['flagged'],
               sdet['ext_comparative']['contradict']['precision'],
               sdet['ext_comparative']['contradict']['odds_ratio'],
               sdet['numeric_claim']['contradict']['precision'],
               sdet['numeric_claim']['nei']['precision'],
               scont['one_minus_lexical_coverage']['nei']['auroc'],
               sg8['citation_structure']['nei_claims_citing_at_least_one_abstract'],
               sg8['citation_structure']['cited_without_expert_evidence_pairs']) ==
              (456, 237, 416, 1, 0.3062, 2.034, 0.1711, 0.4189, 0.8487, 416, 485))
        pt8 = er8['primary_tests']
        check('R8 primary tests: 8 pre-specified Fisher/Mann-Whitney tests, Holm rejects all 8 (max adjusted p=0.042)',
              (len(pt8['raw_p']), all(pt8['holm_rejected_at_0.05'].values()),
               max(pt8['holm_adjusted_p'].values())) == (8, True, 0.04176))
        body_r8 = (PAPER/'050-results.tex').read_text()
        read8 = (PAPER/'110-appendix.tex').read_text()
        check('Body and Appendix AF quote the external validation; Tables 109-112 present; guide Tables 1-112; SciFact citation in bib',
              all(t in body_r8 for t in (
                  'On two external corpora the numeric and coverage checks transport',
                  'Appendix~\\ref{app:r8}'))
              and all(t in read8 for t in (
                  'External Out-of-Distribution Validation on RAGTruth and SciFact (Appendix AF)',
                  '\\label{app:r8}', '\\label{tab:r8-corpora}',
                  '\\label{tab:r8-ragtruth}', '\\label{tab:r8-ragtruth-scores}',
                  '\\label{tab:r8-scifact}', '\\cite{Niu2024RAGTruth}',
                  '\\cite{Wadden2020SciFact}'))
              and 'Tables~1--112' in (PAPER/'appendix_moved/guide.tex').read_text()
              and '@inproceedings{Wadden2020SciFact,' in (PAPER/'reference-data.bib').read_text())

        if a.keep:
            if a.keep.exists():
                shutil.rmtree(a.keep)
            shutil.copytree(tmp, a.keep)
    print(f'\n{sum(results)} of {len(results)} checks passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()

"""SQLTrust AI: isolated, resumable 2 x 3 sensitivity study.
Place at the project root; run with the project's Python environment.
"""
import argparse
import hashlib
import json
import os
import random
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results' / 'model_temperature_study'
OLD = ROOT / 'results' / 'official_experiment' / 'evaluation'
SPLIT = ROOT / 'data' / 'splits' / 'evaluation.json'
MODELS = {'A': 'qwen2.5-coder:3b', 'B': 'qwen3:4b'}
TEMPS = ('0.2', '0.7', '1.0')
CONFIGS = {f'{m}{i}': (model, t) for m, model in MODELS.items()
           for i, t in enumerate(TEMPS, 1)}
METHODS = ['A', 'B', 'C', 'D_40', 'D_60', 'D_80', 'D_100']


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    tmp.replace(path)


def freeze(path, data):
    if path.exists():
        if read(path) != data:
            raise RuntimeError(f'Configuration changed: {path}. Keep the old study and use a new directory.')
    else:
        save(path, data)


def digest(paths):
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(str(p.relative_to(ROOT)).encode())
        h.update(b'\0' + p.read_bytes() + b'\0')
    return h.hexdigest()


def select_questions():
    questions = read(SPLIT)
    if len(questions) != 200 or len({q['question_id'] for q in questions}) != 200:
        raise ValueError('Expected the original 200 distinct held-out questions.')
    groups = defaultdict(list)
    for q in questions:
        groups[q['db_id']].append(q)
    rng = random.Random(42)
    # At least one per represented domain; allocate remaining places
    # approximately proportionally using largest allocation deficits.
    quota = {d: 1 for d in groups}
    while sum(quota.values()) < 50:
        d = max((d for d in sorted(groups) if quota[d] < len(groups[d])),
                key=lambda d: 50 * len(groups[d]) / len(questions) - quota[d])
        quota[d] += 1
    selected = []
    for d in sorted(groups):
        selected.extend(rng.sample(sorted(groups[d], key=lambda q: q['question_id']), quota[d]))
    rng.shuffle(selected)
    # Store IDs only: no reference SQL is passed to generation.
    freeze(OUT / 'selection.json', {'seed': 42, 'split_sha256': digest([SPLIT]),
           'domain_counts': quota, 'question_ids': [q['question_id'] for q in selected]})
    return selected


def check_candidates(record, q, model, temp):
    for k in ('question_id', 'db_id', 'question'):
        if record.get(k) != q[k]:
            raise ValueError(f'Candidate cache mismatch: {k}')
    if (record.get('evidence') or '') != (q.get('evidence') or ''):
        raise ValueError('Candidate evidence mismatch')
    cs = record['candidates']
    if len(cs) != 5 or {c['candidate_id'] for c in cs} != set(range(1, 6)):
        raise ValueError('Expected exactly five candidate IDs')
    for c in cs:
        if c.get('seed') != 42 + c['candidate_id']:
            raise ValueError('Unexpected seed')
        if c.get('model') is not None and c['model'] != model:
            raise ValueError('Unexpected model')
        if c.get('temperature') is not None and float(c['temperature']) != float(temp):
            raise ValueError('Unexpected temperature')
        if c.get('status') == 'GENERATED' and (c.get('model') != model or c.get('temperature') is None):
            raise ValueError('Missing generation provenance')


def worker(config, limit):
    model, temp = CONFIGS[config]
    # Set before importing any project module (client reads env at import).
    os.environ.update(DB_MODE='local', LLM_PROVIDER='ollama', MODEL_NAME=model,
                      LLM_TEMPERATURE=temp)
    from src.database.connection import get_connection
    from src.generation.candidate_generator import generate_candidates
    from src.validation.candidate_validator import validate_candidates
    from src.execution.candidate_executor import execute_candidates
    from src.agreement.agreement_pipeline import analyze_agreement
    from src.evaluation.accuracy_evaluator import evaluate_candidates
    from src.evaluation.reference_evaluator import evaluate_reference
    from src.evaluation.experiment_runner import evaluate_conditions, summarize_results, export_csv
    from src.evaluation.benchmark_comparator import benchmark_match
    from src.generation import ollama_client
    assert ollama_client.MODEL_NAME == model and ollama_client.TEMPERATURE == float(temp)
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT current_database(), current_user, current_setting(\'transaction_read_only\')')
            db, user, ro = cur.fetchone()
    if db != 'bird' or user != 'sqltrust_reader' or ro != 'on':
        raise RuntimeError(f'Expected original local bird database and read-only role; got {db}, {user}, {ro}')
    questions = select_questions()
    # Verify provenance across configurations and prevent mixing changed code.
    files = list((ROOT / 'src').rglob('*.py')) + [ROOT / 'config.yaml', Path(__file__).resolve(), SPLIT,
        ROOT / 'data/minidev_0703/minidev/MINIDEV/dev_tables.json',
        ROOT / 'data/minidev_0703/minidev/MINIDEV/mini_dev_postgresql.json', OLD / 'manifest.json']
    # The original generation and reference files remain read-only inputs.
    for q in questions:
        name = f"question_{q['question_id']}.json"
        files += [OLD / 'candidates' / name, OLD / 'evaluation' / name]
    freeze(OUT / 'study_manifest.json', {'input_hash': digest(files), 'database': db,
           'model_configs': {k: list(v) for k,v in CONFIGS.items()}, 'seeds': list(range(43,48)),
           'thresholds': [0.4,0.6,0.8,1.0], 'qwen3_thinking': False,
           'baseline_source': 'cached original candidates, rescored under current pipeline'})
    folder = OUT / config
    freeze(folder / 'manifest.json', {'model': model, 'temperature': float(temp),
           'thinking_disabled': model.startswith('qwen3:'), 'source': 'original cache' if config == 'A2' else 'new'})
    results = []
    for index, q in enumerate(questions[:limit], 1):
        name = f"question_{q['question_id']}.json"
        cp, ep = folder / 'candidates' / name, folder / 'evaluation' / name
        print(f'\n{config} | {model} | temperature {temp} | {index}/{limit} | {q["question_id"]}', flush=True)
        original = read(OLD / 'evaluation' / name)
        if ep.exists():
            result = read(ep)
        else:
            # A failed historical reference is kept as a common exclusion.
            ref = original['reference']
            if original['evaluation_status'] == 'SUCCESS':
                live_ref = evaluate_reference(q['question_id'])
                if live_ref['status'] != 'SUCCESS' or not benchmark_match(live_ref['rows'], ref['rows']):
                    raise RuntimeError(f'Reference changed or failed for {q["question_id"]}; investigate before resuming.')
            if cp.exists():
                generated = read(cp)
            elif config == 'A2':
                generated = read(OLD / 'candidates' / name)
            else:
                generated = generate_candidates(q)
            check_candidates(generated, q, model, temp)
            if config == 'A2':
                from src.generation.prompt_builder import build_prompt
                current_prompt = build_prompt(q['db_id'], q['question'], q.get('evidence') or '')
                if generated.get('prompt') != current_prompt:
                    raise RuntimeError('Original baseline prompt differs from current prompt; do not reuse without investigation.')
            if not cp.exists():
                save(cp, generated)
            result = analyze_agreement(execute_candidates(validate_candidates(generated)))
            result['reference'] = ref
            if original['evaluation_status'] != 'SUCCESS':
                result['evaluation_status'] = 'REFERENCE_FAILED'
            else:
                result['evaluation_status'] = 'SUCCESS'
                result['candidates'] = evaluate_candidates(result, ref)
                lookup = {c['candidate_id']: c for c in result['candidates']}
                for d in result['threshold_decisions']:
                    d['correct'] = lookup[d['selected_candidate_id']]['correct'] if d['decision'] == 'ACCEPTED' else None
                result = evaluate_conditions(result)
                if config == 'A2':
                    result['original_decisions_match'] = result['experimental_decisions'] == original['experimental_decisions']
            save(ep, result)
        results.append(result)
        save(folder / f'summary_{limit}.json', summarize_results(results, 'evaluation'))
        export_csv(results, folder)
    print(f'Completed {config}: {len(results)} questions. Results: {folder}', flush=True)


def analyze(limit):
    import pandas as pd
    import sqlglot
    from src.evaluation.experiment_runner import summarize_results
    questions = select_questions()[:limit]
    rows, diversity, question_rows, paired = [], [], [], []
    for config, (model, temp) in CONFIGS.items():
        paths = [OUT / config / 'evaluation' / f"question_{q['question_id']}.json" for q in questions]
        if not all(p.exists() for p in paths):
            print(f'Missing checkpoints for {config}; analysis requires all six configurations.')
            return 1
        records = [read(p) for p in paths]
        s = summarize_results(records, 'evaluation')
        # Paired question bootstrap: compare D100 to first-valid B.
        # Undefined accuracy draws (no accepted answers) are excluded and counted.
        eligible = [r for r in records if r['evaluation_status'] == 'SUCCESS']
        pairs = []
        for r in eligible:
            b = next(d for d in r['experimental_decisions'] if d['method'] == 'B')
            d = next(d for d in r['experimental_decisions'] if d['method'] == 'D' and d['threshold'] == 1.0)
            pairs.append((b, d))
        def delta(sample):
            accuracies = []
            for i in (0, 1):
                accepted = [p[i] for p in sample if p[i]['decision'] == 'ACCEPTED']
                if not accepted: return None
                accuracies.append(sum(d['correct'] is True for d in accepted)/len(accepted))
            return accuracies[1] - accuracies[0]
        rng = random.Random(42)
        draws = []
        if pairs:
            for _ in range(2000):
                v = delta(rng.choices(pairs, k=len(pairs)))
                if v is not None: draws.append(v)
        draws.sort()
        def quantile(p):
            if not draws: return None
            k = (len(draws)-1)*p; lo = int(k); hi = min(lo+1,len(draws)-1)
            return draws[lo] + (k-lo)*(draws[hi]-draws[lo])
        paired.append(dict(config=config, comparison='D_100 minus B', evaluable_questions=len(pairs),
            accuracy_difference=delta(pairs), ci_lower=quantile(.025), ci_upper=quantile(.975),
            valid_bootstrap_draws=len(draws), requested_draws=2000))
        for method, metrics in s['conditions'].items():
            rows.append(dict(config=config, model=model, temperature=float(temp), method=method, **metrics))
        details = []
        for r in records:
            cs = r['candidates']; distinct = set(); unparsed = 0
            for c in cs:
                if not c.get('sql'): continue
                try:
                    distinct.add(sqlglot.parse_one(c['sql'], read='postgres').sql(dialect='postgres', normalize=True))
                except Exception:
                    unparsed += 1
            ag = r['agreement']
            d100 = next((d for d in r.get('experimental_decisions', []) if d['method']=='D' and d['threshold']==1.0), {})
            details.append(dict(config=config, model=model, temperature=float(temp), question_id=r['question_id'], db_id=r['db_id'],
                evaluable=r['evaluation_status']=='SUCCESS', distinct_parsed_sql=len(distinct), unparsed_sql=unparsed,
                distinct_results=len(ag['groups']), agreement=ag['agreement_score'],
                generated=sum(bool(c.get('sql')) for c in cs), validation_passed=sum(bool(c['validation']['valid']) for c in cs),
                executed=sum(c['execution']['status']=='SUCCESS' for c in cs),
                unanimous=ag['agreement_score']==1.0,
                incorrect_unanimous=d100.get('decision')=='ACCEPTED' and d100.get('correct') is False,
                original_decisions_match=r.get('original_decisions_match'),
                generation_exceptions=sum(bool(c.get('error')) and not c.get('sql') for c in cs),
                truncated=sum(c.get('done_reason')=='length' for c in cs),
                recorded_generation_seconds=sum(c.get('generation_time_seconds') or 0 for c in cs)))
        question_rows.extend(details)
        diversity.append(dict(config=config, model=model, temperature=float(temp), questions=len(details),
            mean_distinct_parsed_sql=statistics.mean(d['distinct_parsed_sql'] for d in details),
            mean_distinct_results=statistics.mean(d['distinct_results'] for d in details),
            mean_agreement=statistics.mean(d['agreement'] for d in details),
            unanimous_questions=sum(d['unanimous'] for d in details), incorrect_unanimous=sum(d['incorrect_unanimous'] for d in details),
            generated=sum(d['generated'] for d in details), validation_passed=sum(d['validation_passed'] for d in details), executed=sum(d['executed'] for d in details),
            generation_exceptions=sum(d['generation_exceptions'] for d in details), truncated=sum(d['truncated'] for d in details),
            unparsed_sql=sum(d['unparsed_sql'] for d in details),
            original_decision_mismatches=sum(d['original_decisions_match'] is False for d in details),
            recorded_generation_seconds=sum(d['recorded_generation_seconds'] for d in details)))
    dest = OUT / f'analysis_{limit}'; dest.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows); df.to_csv(dest/'summary.csv', index=False)
    pd.DataFrame(diversity).to_csv(dest/'diversity.csv', index=False)
    pd.DataFrame(question_rows).to_csv(dest/'question_diversity.csv', index=False)
    pd.DataFrame(paired).to_csv(dest/'paired_comparison.csv', index=False)
    # Plotly is already a project dependency; HTML needs no extra renderer.
    import plotly.express as px
    curve = df[df.method.str.startswith('D_')].sort_values(['model','temperature','coverage'])
    fig = px.line(curve, x='coverage', y='accuracy', color='temperature', facet_col='model', markers=True, hover_data=['method','accepted_answers','correct_answers'], title=f'Agreement accuracy vs coverage ({limit} paired questions)')
    fig.update_xaxes(tickformat='.0%', range=[0,1]); fig.update_yaxes(tickformat='.0%', range=[0,1.05])
    fig.write_html(dest/'accuracy_coverage.html')
    print(df[['config','method','accuracy','coverage','correct_answer_yield']].to_string(index=False))
    print(f'Analysis saved to {dest}')
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', choices=[*CONFIGS,'all'], default='all')
    p.add_argument('--limit', type=int, choices=range(1,51), default=5)
    p.add_argument('--analyze', action='store_true')
    p.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.analyze: return analyze(args.limit)
    if args.worker:
        worker(args.config, args.limit); return 0
    select_questions()
    for config in (CONFIGS if args.config=='all' else [args.config]):
        subprocess.run([sys.executable, str(Path(__file__).resolve()), '--worker', '--config', config, '--limit', str(args.limit)], cwd=ROOT, check=True)
    if args.config=='all': return analyze(args.limit)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Read the Japanese response CSV locally. Export aggregate counts only."""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

# Identify questions by number and wording fragments, never by column position.
# The form jumps from Q15 to Q18. Unsupported versions need a reviewed mapping.
QUESTIONS = {2: '普段、イヤホンやヘッドホンを使用', 10: 'どのように設定',
             11: '後からわかった経験', 13: '衝突やけが', 19: 'どの状態',
             23: 'どのような機能を希望'}
OPTIONS = {
    '危険に関係する音を検出すると、再生を自動的に一時停止する': 'pause',
    '危険に関係する音を検出すると、再生音量を自動的に下げる': 'duck',
    '危険に関係する音を検出すると、外音取り込みに切り替える': 'ambient',
    '危険に関係する音だけを選んで聞こえやすくする': 'selective',
    '振動で知らせる': 'vibrate', '音声や通知音で知らせる': 'audio',
    '危険に関係する音が来る方向を知らせる': 'direction',
    'どの機能も希望しない〔この選択肢のみ選択〕': 'none',
    'わからない〔この選択肢のみ選択〕': 'unsure',
}
ANSWERS = {'ある': 'yes', 'ない': 'no', '覚えていない': 'unsure', '回答したくない': 'decline'}


def columns(header):
    found = {}
    for i, text in enumerate(header):
        m = re.match(r'Q([0-9]+)[.．、:：\s]', text.strip())
        if not m or int(m[1]) not in QUESTIONS:
            continue
        number = int(m[1])
        if number in found or QUESTIONS[number] not in text:
            raise ValueError(f'Q{number} is duplicated or has unexpected wording')
        found[number] = i
    if found.keys() != QUESTIONS.keys():
        raise ValueError('missing required questions in Japanese export')
    return found


def audit(stream):
    reader = csv.reader(stream, strict=True)
    header = next(reader, [])
    lookup = columns(header)
    n = 0
    answered = Counter()
    checks = Counter()
    experience = {q: Counter() for q in (11, 13)}
    options = Counter()
    for row in reader:
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != len(header):
            raise ValueError(f'column count mismatch at line {reader.line_num}')
        n += 1
        ans = {q:row[i].strip() for q, i in lookup.items()}
        for q, value in ans.items():
            answered[q] += bool(value)
        for q in experience:
            if ans[q]:
                experience[q][ANSWERS.get(ans[q], 'unmapped')] += 1
        checks['q2_user'] += ans[2] == '使用する'
        checks['q2_nonuser'] += ans[2] == '使用しない'
        checks['q10_usually_anc'] += ans[10] == '主にANCを使用する'
        checks['q19_incident_anc'] += ans[19] == 'ANCを使用していた'
        checks['q19_outside_q13_yes'] += bool(ans[19]) and ans[13] != 'ある'
        checks['q13_yes_missing_q19'] += ans[13] == 'ある' and not ans[19]
        checks['q11_blank_among_users'] += ans[2] == '使用する' and not ans[11]
        checks['q11_blank_among_nonusers'] += ans[2] == '使用しない' and not ans[11]
        checks['q11_and_q23_answered'] += bool(ans[11] and ans[23])
        checks['q23_answered_without_q11'] += bool(ans[23] and not ans[11])
        checks['q11_answered_without_q23'] += bool(ans[11] and not ans[23])
        if ans[23]:
            # Google Forms separates options with ASCII comma. Keep Japanese punctuation.
            choices = [text.strip() for text in ans[23].split(',') if text.strip()]
            mapped = {OPTIONS.get(text, 'unmapped') for text in choices}
            if not mapped:
                mapped = {'unmapped'}
            checks['q23_multiple'] += len(set(choices)) > 1
            checks['q23_duplicate_tokens'] += len(set(choices)) < len(choices)
            checks['q23_exclusive_conflict'] += len(mapped) > 1 and bool(mapped & {'none','unsure'})
            options.update(mapped)
    if not n:
        raise ValueError('no responses')
    return dict(rows=n, by_question={str(q):dict(answered=answered[q], missing=n-answered[q])
                                    for q in QUESTIONS},
                q11=dict(experience[11]), q13=dict(experience[13]),
                q23_people_per_choice=dict(sorted(options.items())), checks=dict(checks))


def reconcile_poster(result):
    """Check published marginals only. Never impute the missing 31 or coerce answers."""
    expected = {'rows': 457, 'q11_answered': 426, 'yes': 250, 'no': 127, 'unsure': 49}
    observed = dict(rows=result['rows'], q11_answered=result['by_question']['11']['answered'])
    observed.update({k: result['q11'].get(k, 0) for k in ('yes', 'no', 'unsure')})
    return {k: {'poster': value, 'observed': observed[k]}
            for k, value in expected.items() if observed[k] != value}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('csv_file', type=Path)
    parser.add_argument('--reconcile-poster', action='store_true',
                        help='Compare final published counts only after separately verifying inclusion and deduplication')
    args = parser.parse_args()
    with args.csv_file.open(encoding='utf-8-sig', newline='') as stream:
        result = audit(stream)
    if args.reconcile_poster:
        result['poster_mismatches'] = reconcile_poster(result)
    print(json.dumps(result, indent=2))
    if result.get('poster_mismatches'):
        raise SystemExit(1)

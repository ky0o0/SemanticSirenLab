"""Score one condition and observation stage at a time. No hardware assumptions."""
import argparse
import json
import math
from collections import Counter
from pathlib import Path
from evidence_audit import TARGETS, require, read, digest


def ms(value):
    require(type(value) in (int, float) and math.isfinite(value) and value >= 0, 'invalid timestamp')
    return value


def evaluate(doc):
    stage = doc['stage']
    require(stage in ('request', 'scheduled', 'acoustic', 'button'), 'unknown observation stage')
    require(isinstance(doc['condition'], str) and doc['condition'].strip(), 'missing condition')
    counts = Counter()
    times, sources, hashes = [], set(), set()
    seconds = 0.
    require(doc['sessions'], 'no sessions')
    for session in doc['sessions']:
        key = digest(session['sha256'])
        require(key not in hashes, 'duplicate recording within condition')
        hashes.add(key)
        require(session['source_group'].strip(), 'missing source group')
        if session['review'] in ('incomplete', 'uncertain'):
            counts['excluded'] += 1
            continue
        require(session['review'] == 'complete', 'unknown review status')
        sources.add(session['source_group'])
        duration = ms(session['duration_ms'])
        require(duration > 0, 'no exposure')
        intervals = []
        for e in sorted(session['events'], key=lambda e: ms(e['start_ms'])):
            require(e['target'] in TARGETS, 'unknown target')
            a, b = ms(e['start_ms']), ms(e['end_ms'])
            require(a < b <= duration, 'invalid interval')
            # Generic cue/button has no class label. Merge concurrent targets.
            if intervals and a <= intervals[-1][1]:
                intervals[-1][1] = max(intervals[-1][1], b)
            else:
                intervals.append([a,b])
        counts['reviewed'] += 1
        counts['events'] += len(intervals)
        used = set()
        previous = -1
        for mark in session['marks']:
            at = ms(mark['at_ms'])
            require(previous <= at <= duration, 'out-of-order or out-of-bounds mark')
            previous = at
            evidence = at if stage == 'button' else ms(mark['input_end_ms'])
            require(evidence <= at, 'future evidence')
            match = next((i for i, (a,b) in enumerate(intervals)
                          if i not in used and a < evidence and a <= at <= b), None)
            if match is None:
                counts['unmatched'] += 1
            else:
                used.add(match)
                times.append(at - intervals[match][0])
        if not intervals:
            seconds += duration / 1000
            counts['negative_marks'] += len(session['marks'])
    return dict(stage=stage, condition=doc['condition'], recordings=counts['reviewed'],
                excluded=counts['excluded'], source_groups=len(sources), events=counts['events'],
                timely=len(times), missed=counts['events']-len(times),
                timely_recall=len(times)/counts['events'] if counts['events'] else None,
                matched_delays_ms=times, unmatched_marks=counts['unmatched'],
                negative_seconds=seconds, negative_marks=counts['negative_marks'],
                negative_marks_per_hour=3600*counts['negative_marks']/seconds if seconds else None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    print(json.dumps(evaluate(read(parser.parse_args().input)), indent=2, allow_nan=False))

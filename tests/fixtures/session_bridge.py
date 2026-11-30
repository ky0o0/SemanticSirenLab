"""Virtual AS01 pipe only. No sound, COM, microphone, session or device APIs."""
import json
import sys
import time

mode = sys.argv[1]
if mode == 'no-hello':
    time.sleep(60)
print(json.dumps({'ready': True, 'protocol': 'AS01', 'virtual_test_only': True}), flush=True)
if mode == 'die':
    sys.exit(0)
for line in sys.stdin:
    message = json.loads(line)
    if message['cmd'] == 'shutdown':
        break
    if mode == 'stall':
        time.sleep(60)
    if mode == 'large':
        print('x' * 66000, flush=True)
        continue
    print(json.dumps({'seq': message['seq'] + (1 if mode == 'wrong-seq' else 0),
                      'ok': message['cmd'] != 'reject',
                      'result': {'virtual': True, 'command': message['cmd']}}), flush=True)

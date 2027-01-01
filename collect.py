"""Puts the records of the machines together and judges them with the scripts of the laptop run (t13_checks.py, t18_checks.py ... of the source).

    CI_REPO=src python collect.py <folder with one sub-folder of records per machine> <details.md>

Prints numbers and names of checks with PASS or FAIL; what was measured goes into the details file, which stays in the encrypted records.
A part without records of its own is left out, so a run may hold a few rows only. Exit 1 when a check fails that is neither accepted
(tools/accepted.json of the source) nor named in LAPTOP below.
"""
from __future__ import annotations

import filecmp
import glob
import json
import os
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.environ['CI_REPO'])
PARTS = {'T13': 'CD', 'T14': 'ABCDE', 'T18': 'BCDEFG', 'T19': 'ABCDEF', 'T20': 'ABCDEFGHI', 'T21': 'ABCDEFGHI', 'T22': 'ABCDEF'}
SHARED = ('vitest.json', 'pytest_*.xml', 'e2e.json')                  # these runs are the same for every task: one machine runs them, every task reads them
LAPTOP = {'13D-B6': 'reads part C of Task 10 (sharp text and pictures on a real screen), which does not run on these machines',
          '20I-3': 'times of single pictures, which need a graphics card', '21I-7': 'times of single pictures, which need a graphics card',
          '22A-3': 'times of single pictures, which need a graphics card'}


def folder(task):
    return os.path.join(REPO, 'results', task)


def gather(src):
    """Copies what a machine wrote; a file that came unchanged with the checkout is left alone."""
    names = []
    for m in sorted(os.listdir(src)):
        found = [d for t in PARTS for d in glob.glob(os.path.join(src, m, '**', t), recursive=True) if os.path.isdir(d)]
        names.append((m, len(found)))
        for d in found:
            for root, _dirs, files in os.walk(d):
                for f in files:
                    a = os.path.join(root, f); b = os.path.join(folder(os.path.basename(d)), os.path.relpath(a, d))
                    if not (os.path.exists(b) and filecmp.cmp(a, b, shallow=False)):
                        os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copyfile(a, b)
    return names


def share(tasks):
    for pat in SHARED:
        have = {t: sorted(glob.glob(os.path.join(folder(t), pat))) for t in tasks}; best = max(tasks, key=lambda t: (len(have[t]), t))
        for t in tasks:
            if not have[t]:
                os.makedirs(folder(t), exist_ok=True)
                for f in have[best]:
                    shutil.copyfile(f, os.path.join(folder(t), os.path.basename(f)))


def run(task, *args):
    p = subprocess.run([sys.executable, os.path.join(REPO, 'tools', f'{task.lower()}_checks.py'), *args], cwd=REPO, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return p.returncode, (p.stdout + p.stderr).strip()


def judge(task, part):
    path = os.path.join(folder(task), f'checks_{part}.json')
    if os.path.exists(path):
        os.remove(path)
    code, text = run(task, 'evaluate', '--part', part)
    if not os.path.exists(path):
        return None, [('script', text.splitlines()[-1] if text else f'exit {code}')], []
    with open(path, encoding='utf-8') as f:
        checks = json.load(f)
    bad = [k for k, v in checks.items() if not v['pass']]
    accepted = {ln.split()[2] for ln in text.splitlines() if ln.startswith('ACCEPTED ')}
    later = [k for k in bad if k.split()[0] in LAPTOP]
    return len(checks), [(k, f"{checks[k]['title']}: {json.dumps(checks[k]['value'], default=str, ensure_ascii=False)[:700]}") for k in bad if k not in accepted and k not in later], later


def measured(task, part):
    """Did a machine of this run write app records of this part? Parts without an app run need the unit tests only."""
    apps = [os.path.basename(f) for f in glob.glob(os.path.join(folder(task), 'app_*.json'))]
    if any(a.split('_')[2].removesuffix('.json') == part for a in apps):
        return True
    with open(os.path.join(REPO, 'tools', f'{task.lower()}_app.ps1'), encoding='utf-8-sig') as f:
        has_app = f"'{part}'" in f.read().split('[string]$Part')[0].split('ValidateSet')[-1]
    return not has_app and os.path.exists(os.path.join(folder(task), 'vitest.json'))


def main(argv):
    src, details = argv[0], [] ; tasks = [t for t in PARTS if os.path.exists(os.path.join(REPO, 'tools', f'{t.lower()}_checks.py'))]
    got = gather(src); share(tasks); print('## Windows checks\n'); print('Records: ' + ', '.join(f"{m.removeprefix('records-')}{'' if n or m == 'records-build' else ' (empty)'}" for m, n in got) + '\n')
    counts = {}
    for t in tasks:
        for cmd in ('vitest', 'pytest', 'e2e'):
            _code, text = run(t, cmd); counts[cmd] = text.splitlines()[-1] if text else cmd
        if t not in ('T13', 'T14'):
            xml = sorted(glob.glob(os.path.join(folder(t), 'pytest_*.xml')))
            if os.path.exists(os.path.join(folder(t), 'vitest.json')):
                run(t, 'names', os.path.join(folder(t), 'vitest.json'))
            for f in ([xml] if t == 'T19' else [[x] for x in xml if x.endswith('pytest_sci.xml')]):
                if f:
                    run(t, 'pynames', *f)
    print('\n'.join(f'- {c}' for c in counts.values()) + '\n'); print('| Part | Checks | Verdict |\n|---|---|---|')
    failures, open_ = [], []
    for t in tasks:
        for p in PARTS[t]:
            if not measured(t, p):
                print(f'| {t}-{p} | | not in this run |'); continue
            n, bad, later = judge(t, p); failures += [(t, p, *b) for b in bad]; open_ += later
            print(f"| {t}-{p} | {'none' if n is None else n} | {'PASS' if not bad else 'FAIL: ' + ', '.join(b[0] for b in bad)}{' (laptop: ' + ', '.join(later) + ')' if later else ''} |")
    details += [f'- **{t}-{p} {k}** {v}' for t, p, k, v in failures]; names = []
    for kind in ('vitest', 'pytest', 'e2e'):
        path = os.path.join(folder(tasks[-1]), f'{kind}_summary.json')
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                d = json.load(f)
            for r in d.get('failures') or []:
                names.append(f"{kind}: {r if isinstance(r, str) else r['title']}"); details.append(f'- {kind} {json.dumps(r, ensure_ascii=False)}')
            names += [f'{kind}: {k}' for k, v in (d.get('t13_files') or {}).items() if v['failed']]
    if names:
        print('\n### Tests that failed\n'); print('\n'.join(f'- {n}' for n in names[:40]))
    if open_:
        print('\n### Only the laptop can judge\n'); print('\n'.join(f'- {k}: {LAPTOP[k.split()[0]]}' for k in open_))
    with open(argv[1], 'w', encoding='utf-8') as f:
        f.write('\n'.join(details) + '\n')
    return 1 if failures or names else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

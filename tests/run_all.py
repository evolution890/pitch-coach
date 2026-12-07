"""Run every test suite (or the ones named) and give one pass/fail answer.

  python3 tests/run_all.py              # all suites, 4 at a time (about 4 minutes)
  python3 tests/run_all.py songs take   # only songs_test.py and take_test.py
  python3 tests/run_all.py -j 1         # one at a time

A suite fails if it exits non-zero or prints a line starting with FAIL.
Exits 1 if any suite failed. Full output of a failing suite is shown.
"""
import sys, subprocess, pathlib, time
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
args = sys.argv[1:]
jobs = 4
if '-j' in args:
    i = args.index('-j'); jobs = int(args[i + 1]); del args[i:i + 2]
suites = sorted(p for p in HERE.glob('*_test.py'))
if args:
    want = {a.removesuffix('.py').removesuffix('_test') for a in args}
    suites = [p for p in suites if p.stem.removesuffix('_test') in want]
    missing = want - {p.stem.removesuffix('_test') for p in suites}
    if missing: sys.exit(f'No such suite: {", ".join(sorted(missing))}')

def run(p):
    t = time.time()
    r = subprocess.run([sys.executable, str(p)], capture_output=True, text=True, cwd=HERE.parent, timeout=900)
    out = r.stdout + r.stderr
    failed = r.returncode != 0 or any(l.lstrip().startswith(('FAIL', 'Traceback')) for l in out.splitlines())
    return p.name, failed, time.time() - t, out

start = time.time()
with ThreadPoolExecutor(jobs) as ex:
    results = list(ex.map(run, suites))
bad = [r for r in results if r[1]]
for name, failed, secs, out in results:
    print(f"{'FAIL' if failed else 'ok  '}  {name:28s} {secs:5.0f}s")
for name, _, _, out in bad:
    print(f'\n===== {name} =====\n{out.strip()[-4000:]}')
print(f"\n{len(results) - len(bad)}/{len(results)} suites passed in {time.time() - start:.0f}s")
sys.exit(1 if bad else 0)

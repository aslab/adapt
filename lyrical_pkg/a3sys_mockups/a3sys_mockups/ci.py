# ===========================================================================================
# ASLab-UPM - A3Sys v3 - generic headless scenario regression (BSD-3-Clause)
# Baseline: A3Sys OpsCon v3.0 (S14 step 5; DP-04; VV-01) / SysML MockupScenarioRegression
# ===========================================================================================
"""Run every scenario of an application's suite at every applicable level headless, check the
outcome and write a report. Generic: the suite (scenarios, matrix, run, load) comes from the
application's mockup package, e.g. a3sys_airship_mockups (executable a3sys_airship_ci)."""
import argparse
import json
import time


def run_suite(suite, argv=None, default_config: str = '') -> int:
    """suite: a module or object with SCENARIOS, matrix(), load(name, reasoner=...) and
    run(scenario, level, seed=..., config=...)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--reasoner', default='python', help='python | pellet | hermit')
    parser.add_argument('--report', default='', help='JSON report path')
    parser.add_argument('--only', default='', help='comma-separated scenario ids')
    parser.add_argument('--config', default=default_config, help='deployment configuration name')
    args = parser.parse_args(argv)
    only = set(filter(None, args.only.split(',')))
    results = []
    start = time.time()
    configs = {}

    def config_of(scenario):
        # A scenario that names its own deployment configuration or overrides (v3: S17h with a
        # mock generator, S17hil on DEPLOY_HIL) runs with it; the others with --config.
        name = getattr(scenario, 'config', '') or args.config
        overrides = dict(getattr(scenario, 'overrides', {}) or {})
        key = (name, repr(sorted(overrides.items())))
        if key not in configs:
            configs[key] = suite.load(name, reasoner=args.reasoner, **overrides)
        return configs[key]

    for sid, level in suite.matrix():
        if only and sid not in only:
            continue
        scenario = suite.SCENARIOS[sid]
        run = suite.run(scenario, level, seed=args.seed, config=config_of(scenario))
        failures = scenario.check(run)
        results.append({'scenario': sid, 'title': scenario.title, 'level': level,
                        'passed': not failures, 'failures': failures,
                        'decisions': [(d.adaptation_id or d.trigger, d.state) for d in run.core.history]})
        print(f'{sid:6} L{level}  {"PASS" if not failures else "FAIL: " + "; ".join(failures)}')
    passed = sum(r['passed'] for r in results)
    print(f'{passed}/{len(results)} scenario runs passed in {time.time() - start:.1f} s (seed {args.seed})')
    if args.report:
        with open(args.report, 'w', encoding='utf-8') as handle:
            json.dump({'seed': args.seed, 'config': args.config, 'results': results}, handle, indent=2)
    return 0 if passed == len(results) else 1

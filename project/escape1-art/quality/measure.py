"""Compare two ioRTCW SP logs with imagelist and qa_views.py --motion.

Run from RTCW with Python 3.11. Profiles are disposable and deliberately
excluded from archives. Output is portable metadata, without texture data.
"""
import argparse
import json
import math
from pathlib import Path
import re
from statistics import median

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
DEFAULT = PROJECT / 'test-profile/escape-quality'
GROUPS = ('models/', 'textures/', 'art/escape1/', 'gfx/hud/sigil/w_')


def read_profile(profile):
    data = (profile / 'main/rtcwconsole.log').read_text(encoding='latin1')
    if 'ERROR:' in data or '64 layered materials, 42 lightmaps' not in data:
        raise ValueError(f'Unexpected map load in {profile}')
    pattern = r'^ *\d+: +(\d+)x *(\d+) .+? +(\S+)\s*$'
    images = {}
    for w, h, filename in re.findall(pattern, data, re.MULTILINE):
        name = re.sub(r'\.(tga|jpg|jpeg|png)$', '', filename.lower().replace('\\', '/'))
        if name.startswith(GROUPS) and not re.fullmatch(r'art/escape1/surface_\d+_[ns]', name):
            images[name] = [int(w), int(h)]
    sample = data.split('QA_TIMING_BEGIN\n')[1].split('QA_TIMING_END')[0]
    work = [int(n) for n in re.findall(r'frame:\s*\d+ all:\s*(\d+)', sample)][1:]
    assert len(work) >= 60 and len(images) >= 300
    metrics = {
        'estimateMiB': round(int(re.search(r'approx (\d+) bytes', data)[1]) / 1048576, 2),
        'initSeconds': float(re.search(r'CL_InitCGame:\s+([\d.]+) seconds', data)[1]),
        'frameCount': len(work),
        'medianMs': median(work),
        'p95Ms': sorted(work)[math.ceil(.95 * len(work)) - 1],
        'maxMs': max(work),
        'fixedViews': len(re.findall(r'Wrote screenshots/\d+_(?!motion_)', data)),
    }
    return images, metrics, data


def compare(before, after, candidates):
    old, base, old_log = read_profile(before)
    new, current, log = read_profile(after)
    assert 'Detail skin models/weapons2/mp40/gun11 (1024 x 1024)' in log
    assert 'Material detail enabled for maps/escape1.materials' in log
    warnings = lambda text: {s for s in text.splitlines() if 'WARNING:' in s}
    assert not warnings(log) - warnings(old_log), warnings(log) - warnings(old_log)
    assert old.keys() == new.keys(), old.keys() ^ new.keys()
    assert all(min(new[k][j]-old[k][j] for j in (0, 1)) >= 0 for k in old)
    assert new['textures/xlab_props/xpanel_switch'] == [256, 512]
    assert new['models/weapons2/mp40/hand16'] == [512, 512]
    assert new['models/players/infantryss/i_body1'] == [1024, 1024]
    hud = [k for k in old if k.startswith('gfx/hud/sigil/w_')]
    assert len(hud) == 16 and all(new[k] == [x*4 for x in old[k]] for k in hud)
    groups = {}
    for prefix in GROUPS:
        found = [k for k in old if k.startswith(prefix)]
        groups[prefix] = dict(names=len(found), larger=sum(old[k] != new[k] for k in found))
    matched = {k: size for k, size in candidates.items() if k in new}
    native = sorted(k for k, size in matched.items() if size == new[k])
    assert all(new[k][j] >= size[j] for k, size in matched.items() for j in (0, 1))
    return dict(before=base, after=current, groups=groups, matchedModelImages=sum(k.startswith('models/') for k in matched),
                matchedStageImages=len(matched), aboveNative=len(matched)-len(native),
                atNative=native, absentFromLog=sorted(candidates.keys() - matched.keys()),
                uploads={k: [old[k], new[k]] for k in sorted(new)})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--profiles', type=Path, default=DEFAULT)
    cli.add_argument('--before', default='prior')
    cli.add_argument('--after', default='final')
    args = cli.parse_args()
    model_audit = json.loads((PROJECT / 'model-review/escape_audit.json').read_text(encoding='utf8'))
    candidates = {k.rsplit('.', 1)[0]: item['size'] for k, item in model_audit['images'].items()
                  if k.startswith(('models/', 'textures/'))}
    report = {'basis': 'Normalized GPU image names, [previous, current] upload dimensions. '
              'Names can have multiple consumers. Excludes derived normal/specular maps from counts. '
              'Memory estimates include all image allocations listed by the renderer. '
              'Frame work excludes the limiter and first timing sample.'}
    for renderer in ('opengl1', 'rend2'):
        record = compare(args.profiles / (args.before + renderer),
                         args.profiles / (args.after + renderer), candidates)
        report[renderer] = record
        print(renderer, {k: v for k, v in record.items() if k != 'uploads'})
    (HERE / 'measurements.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()

"""Download a chosen subset of Microsoft Rocketbox (MIT, https://github.com/microsoft/Microsoft-Rocketbox) into the
git-ignored data/raw/rocketbox, for the NPC people (docs/NPC.md).

    python scripts/fetch_rocketbox.py            the trial set: 40 clips, 3 characters with colour textures (about 260 MB)

Checks every file against the git blob hash of the repository's index; files already there and intact are skipped.
Keep LICENSE.md with anything built from these files.
"""
import concurrent.futures as cf, hashlib, json, os, pathlib, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent / 'data' / 'raw' / 'rocketbox'
API = 'https://api.github.com/repos/microsoft/Microsoft-Rocketbox/git/trees/master?recursive=1'
RAW = 'https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/'
CLIPS = [g + c for g in ('f_', 'm_') for c in (
    'walk_neutral_01', 'walk_neutral_02', 'walk_stroll_01', 'walk_fast_01', 'walk_cool_01', 'walk_slow_01', 'run_slow_01', 'run_neutral_01',
    'idle_breathe_02', 'idle_look_around_01', 'gestic_talk_neutral_01', 'gestic_listen_neutral_02', 'cell_phone_textmessage',
    'drink_drinking', 'umbrella_idle_01', 'wave_01', 'sit_down_chair_01', 'sit_chair_breathe_01', 'sit_stand_up_chair_01')
] + ['f_gestic_laugh_low', 'm_cell_phone_talk_02']
PEOPLE = ['Female_Adult_01', 'Male_Adult_01', 'Male_Adult_08']


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return r.read()
        except OSError:
            if i == 3: raise
            time.sleep(2 * (i + 1))


def intact(p, x):
    return p.exists() and p.stat().st_size == x['size'] and hashlib.sha1(b'blob %d\0' % x['size'] + p.read_bytes()).hexdigest() == x['sha']


def fetch(job):
    x, p = job
    if not intact(p, x):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(get(RAW + urllib.parse.quote(x['path'])))
        if not intact(p, x): p.unlink(); raise RuntimeError('bad hash: ' + x['path'])
    return x['size']


def main():
    tree = [x for x in json.loads(get(API))['tree'] if x['type'] == 'blob']
    jobs = [(x, ROOT / 'LICENSE.md') for x in tree if x['path'] == 'LICENSE.md']
    clips = {os.path.basename(x['path'])[:-len('.max.fbx')]: x for x in tree if x['path'].startswith('Assets/Animations/') and x['path'].endswith('.max.fbx')}
    jobs += [(clips[c], ROOT / 'animations' / (c + '.fbx')) for c in CLIPS]
    for x in tree:
        parts, n = x['path'].split('/'), os.path.basename(x['path'])
        if len(parts) > 3 and parts[:2] == ['Assets', 'Avatars'] and parts[3] in PEOPLE and (n == parts[3] + '.fbx' or n.endswith('_color.tga')):
            jobs.append((x, ROOT / 'avatars' / parts[3] / n))
    print(len(jobs), 'files,', round(sum(x['size'] for x, _ in jobs) / 1e6), 'MB', flush=True)
    with cf.ThreadPoolExecutor(6) as ex:
        done = sum(ex.map(fetch, jobs))
    print('ok', round(done / 1e6), 'MB in', ROOT)


if __name__ == '__main__':
    main()

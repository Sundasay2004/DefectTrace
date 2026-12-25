"""Paired evaluation. No chart pixels enter the evaluation scenes."""
import csv
import subprocess
from pathlib import Path

import numpy as np
from defecttrace import FILTERS, chart, plan, resize, response, audit, adaptive, preserve_peaks, guarded

METHODS = FILTERS + ('TWO_TAP', 'IM_TRIANGLE', 'IM_LANCZOS')
THRESHOLDS = (.15, .22, .30)


def process(a, f):
    if f == 'TWO_TAP':
        # Stress case with non-contiguous sampling support
        return ((a[1::4, 1::4].astype(int)+a[3::4, 3::4]+1)//2).astype('uint8')
    if f.startswith('IM_'):
        cmd = ['magick', '-size', '256x256', '-depth', '8', 'gray:-',
               '-filter', f[3:].title(), '-resize', '64x64!', 'gray:-']
        data = subprocess.run(cmd, input=a.tobytes(), check=True, capture_output=True).stdout
        return np.frombuffer(data, np.uint8).reshape(64, 64)
    return resize(a, f)


def scene(seed):
    # One randomly textured sheet with twelve isolated finite scratches.
    rng = np.random.default_rng(seed)
    y, x = np.indices((256, 256))
    a = np.rint(179 + 14*np.sin(x*.91+y*.08+seed) + 11*np.cos(y*.7)
                + rng.normal(0, 7, x.shape)).clip(128, 230).astype('uint8')
    b = a.copy()
    meta = []
    for i in range(3):
        for j in range(4):
            w = i+1
            u = 32+64*j+4*int(rng.integers(-2, 3))+j
            v = 44+80*i
            c = int(rng.choice([64, 96, 120]))
            b[v-24:v+24, u:u+w] -= c
            meta.append((w, j, u, v, c))
    return a, b, meta


def measure(seed, f, axis):
    a, b, meta = scene(seed)
    values = []
    for d in range(4):
        def render(z):
            shifted = np.roll(z, (d, d), axis=(0, 1))
            return process(shifted.T, f).T if axis else process(shifted, f)
        diff = render(a).astype(float)-render(b)
        values.append([diff[v//4-3:v//4+3, u//4-2:u//4+4].mean(0).max()/c
                       for w, p, u, v, c in meta])
    return np.array(values).T.reshape(3, 4, 4)


def run():
    root = Path('results')
    root.mkdir(exist_ok=True)
    with (root/'summary.csv').open('w', newline='') as s, (root/'measurements.csv').open('w', newline='') as raw:
        writer, log = csv.writer(s), csv.writer(raw)
        writer.writerow(['method','exact_match','threshold','schedule','n','single','fixed01','fixed02','planned2','adaptive','sweep','peak_views','peak_count','guard','guard_count','mae'])
        log.writerow(['method','seed','axis','width','phase','d0','d1','d2','d3'])
        for f in METHODS:
            pair = [process(a, f) for a in (chart(), np.full((256,256),192,np.uint8))]
            r = response(*pair)
            matches = '+'.join(audit(*pair)['exact_chart_matches']) or 'none'
            runs = np.array([[measure(seed, f, axis) for axis in range(2)] for seed in range(20)])
            for seed, axis, i, p in np.ndindex(runs.shape[:-1]):
                log.writerow([f,seed,'HV'[1-axis],i+1,p,*runs[seed,axis,i,p].round(6)])
            mae = abs(runs[...,0]-r).mean()
            for t in THRESHOLDS:
                schedule = adaptive(r, t)
                policies = [(0,), (0,1), (0,2), plan(r,2,t), schedule, (0,1,2,3)]
                counts = [int((runs[...,list(ds)].max(-1) >= t).sum()) for ds in policies]
                writer.writerow([f,matches,t,'+'.join(map(str,schedule)),runs[...,0].size,*counts,len(preserve_peaks(r)),int((runs[...,list(preserve_peaks(r))].max(-1)>=t).sum()),"+".join(map(str,guarded(r,t))),int((runs[...,list(guarded(r,t))].max(-1)>=t).sum()),round(mae,5)])


if __name__ == '__main__':
    run()

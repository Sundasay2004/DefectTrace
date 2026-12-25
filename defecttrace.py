"""Black-box scratch response audit for 4x grayscale downsampling."""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np
from PIL import Image

N, S = 256, 4
WIDTHS = (1, 2, 3)
FILTERS = ('NEAREST', 'BOX', 'BILINEAR', 'HAMMING', 'BICUBIC', 'LANCZOS')


def resize(a, method):
    return np.asarray(Image.fromarray(a).resize((64, 64), Image.Resampling[method]))


def chart():
    """Rows of vertical bars above columns of horizontal bars."""
    a = np.full((N, N), 192, dtype=np.uint8)
    for i, w in enumerate(WIDTHS):
        for p in range(S):
            x = 32 + 48*p + p
            y = 8 + 40*i
            a[y:y+32, x:x+w] = 64
            a[144+24*p+p:144+24*p+p+w, y:y+32] = 64
    return a


def response(out, flat):
    """Return peak darkening fractions indexed by orientation, width, phase."""
    if out.shape != (64, 64) or flat.shape != out.shape:
        raise ValueError('Expected two 64 x 64 grayscale outputs')
    delta = flat.astype(float) - out
    r = np.empty((2, 3, 4))
    for i, p in itertools.product(range(3), range(4)):
        j, k, m = 4+10*i, 8+12*p, 36+6*p
        r[0, i, p] = delta[j:j+4, k-2:k+3].mean(axis=0).max()
        r[1, i, p] = delta[m-2:m+3, j:j+4].mean(axis=1).max()
    return r / 128


def plan(r, budget=2, threshold=.22):
    """Exact search over subsets containing the original view."""
    if not 1 <= budget <= 4:
        raise ValueError('Budget must be 1 to 4')
    choices = [(0,)+c for c in itertools.combinations(range(S), budget-1)]

    def score(offsets):
        best = np.maximum.reduce([np.roll(r, -d, axis=-1) for d in offsets])
        return int((best >= threshold).sum()), float(best.min()), float(best.mean())
    return max(choices, key=score)


def adaptive(r, t):
    # Smallest budget attaining all empirically reachable cells
    ceiling = int((r.max(-1) >= t).sum())*4
    for k in range(1, 5):
        offsets = plan(r, k, t)
        best = np.maximum.reduce([np.roll(r, -d, -1) for d in offsets])
        if (best >= t).sum() == ceiling:
            return offsets
    raise AssertionError('full phase sweep must attain ceiling')


def guarded(r, t, margin=1/128):
    """Cover reachable cells at both the nominal and relaxed threshold."""
    for k in range(1, 5):
        for c in itertools.combinations(range(1, 4), k-1):
            ds = (0,)+c
            best = np.maximum.reduce([np.roll(r, -d, -1) for d in ds])
            if all(((best >= u) == (r.max(-1, keepdims=True) >= u)).all()
                   for u in (t, t-margin)):
                return ds


def preserve_peaks(r):
    """Minimum views attaining every orientation and width maximum at all phases."""
    for k in range(1, 5):
        for c in itertools.combinations(range(1, 4), k-1):
            ds = (0,)+c
            best = np.maximum.reduce([np.roll(r, -d, -1) for d in ds])
            if (best == r.max(-1, keepdims=True)).all():
                return ds


def audit(out, flat, threshold=.22, budget=2):
    r = response(out, flat)
    probes = [chart(), np.full((N, N), 192, np.uint8)]
    errors = {f: max(float(np.abs(resize(a, f).astype(float)-b).max())
                     for a, b in zip(probes, (out, flat))) for f in FILTERS}
    return dict(exact_chart_matches=[f for f in errors if errors[f] == 0],
                max_pixel_errors=errors, response=r.tolist(),
                guarded_schedule=guarded(r, threshold), peak_schedule=preserve_peaks(r), minimum_schedule=adaptive(r, threshold),
                diagonal_shifts=plan(r, budget, threshold), threshold=threshold,
                warning='Chart agreement alone cannot identify source code or certify detection.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['generate', 'audit', 'demo'])
    parser.add_argument('--folder', type=Path, default=Path('probes'))
    parser.add_argument('--method', choices=FILTERS, default='BOX')
    parser.add_argument('--budget', type=int, choices=range(1, 5), default=2)
    parser.add_argument('--threshold', type=float, default=.22)
    args = parser.parse_args()
    paths = [args.folder / name for name in ('bars.png', 'flat.png')]
    if args.command == 'generate':
        args.folder.mkdir(parents=True, exist_ok=True)
        for path, a in zip(paths, [chart(), np.full((N, N), 192, np.uint8)]):
            Image.fromarray(a).save(path)
        return
    if args.command == 'demo':
        images = [resize(a, args.method) for a in (chart(), np.full((N, N), 192, np.uint8))]
    else:
        images = [np.asarray(Image.open(p).convert('L')) for p in paths]
    print(json.dumps(audit(*images, args.threshold, args.budget), indent=2))


if __name__ == '__main__':
    main()

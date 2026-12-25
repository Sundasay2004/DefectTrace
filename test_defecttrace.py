import unittest
from itertools import combinations

import numpy as np
from defecttrace import adaptive, audit, chart, FILTERS, guarded, plan, resize, response
from benchmark import process


class Tests(unittest.TestCase):
    def pair(self, f):
        return [process(a, f) for a in (chart(), np.full((256, 256),192,np.uint8))]

    def test_identity(self):
        for f in FILTERS:
            self.assertEqual(audit(*self.pair(f))['exact_chart_matches'], [f])

    def test_unknown(self):
        pair = self.pair('TWO_TAP')
        self.assertFalse(audit(*pair)['exact_chart_matches'])
        self.assertEqual(plan(response(*pair)), (0, 1))

    def test_shape(self):
        with self.assertRaises(ValueError):
            response(np.zeros((65,64)), np.zeros((64,64)))

    def test_nearest(self):
        r = response(*self.pair('NEAREST'))
        self.assertEqual(r[0,0].tolist(), [0,0,1,0])
        self.assertEqual(len(adaptive(r,.22)), 4)

    def test_guard(self):
        r = response(*self.pair('BILINEAR'))
        self.assertEqual(adaptive(r,.22), (0,))
        self.assertEqual(guarded(r,.22), (0,2))

    def test_minimum(self):
        rng = np.random.default_rng(506)
        for _ in range(100):
            r = rng.random((2,3,4))
            def count(ds):
                return sum(any(row[(p+d)%4] >= .45 for d in ds)
                           for row in r.reshape(-1,4) for p in range(4))
            ds = adaptive(r,.45)
            self.assertEqual(count(ds),count(range(4)))
            for k in range(1,len(ds)):
                self.assertTrue(all(count(c)<count(ds) for c in combinations(range(4), k)))


if __name__ == '__main__':
    unittest.main()

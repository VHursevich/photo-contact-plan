from sheets import plan
import unittest


class Sheets(unittest.TestCase):
    def test_rotation(self):
        self.assertEqual(list(plan(2, 277, 190, 0))[-1], (2, 2, 297, 210, 10, 10))

    def test_bounds(self):
        coords = set()
        for i, page, w, h, x, y in plan(1000, 42, 32, 4):
            self.assertTrue(x + 42 <= w - 10 and y + 32 <= h - 10)
            self.assertNotIn((page, x, y), coords)
            coords.add((page, x, y))

    def test_too_large(self):
        with self.assertRaises(ValueError):
            list(plan(1, 300, 300, 2))

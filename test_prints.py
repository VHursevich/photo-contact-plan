import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from layout import PAPER, arrange, mm
from proof import preview, write_pdf

try:
    from PIL import Image
except ImportError:
    Image = None


class Grid(unittest.TestCase):
    def test_capacity_and_bounds(self):
        for paper in PAPER:
            for w, h in [(42, 32), (50, 70), (180, 70), (90, 13)]:
                layouts = []
                for orientation in ("portrait", "landscape"):
                    try:
                        choice = arrange(
                            mm(w), mm(h), mm(3.2), paper=paper, orientation=orientation
                        )
                    except ValueError:
                        continue
                    layouts.append(choice.capacity)
                grid = arrange(mm(w), mm(h), mm(3.2), paper=paper, center=True)
                self.assertEqual(grid.capacity, max(layouts))
                for slot in grid.slots(2 * grid.capacity + 1):
                    self.assertLessEqual(slot.x + grid.width, grid.paper[0] - 100)
                    self.assertLessEqual(slot.y + grid.height, grid.paper[1] - 100)
                    self.assertGreaterEqual(min(slot.x, slot.y), 100)
                self.assertEqual(slot.page, 3)

    def test_exact_decimal_fit(self):
        # Four frames with three gaps exactly fill the 190 mm across A4.
        grid = arrange(mm("46.9"), mm("32"), mm("0.8"), orientation="portrait")
        self.assertEqual(grid.columns, 4)
        with self.assertRaises(ValueError):
            mm("0.02")
        with self.assertRaises(ValueError):
            arrange(10, 10, 20, margin=3000)

    def test_csv_cli(self):
        data = subprocess.check_output(
            [
                sys.executable,
                "sheets.py",
                "33",
                "--paper",
                "letter",
                "--orientation",
                "portrait",
            ]
        )
        self.assertIn(b"1,1,215.9,279.4,10,10", data)
        self.assertEqual(len(data.splitlines()), 34)


class Prints(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "output.pdf"
        self.grid = arrange(420, 320, 40)

    def check_references(self, data):
        offset = int(data.split(b"startxref\n")[-1].splitlines()[0])
        table = data[offset:].splitlines()
        self.assertEqual(table[0], b"xref")
        n = int(table[1].split()[1])
        for i in range(1, n):
            pos = int(table[i + 2][:10])
            self.assertTrue(data[pos:].startswith(f"{i} 0 obj".encode()))

    def test_field_log(self):
        write_pdf(self.path, self.grid, 67)
        data = self.path.read_bytes()
        self.check_references(data)
        self.assertIn(b"/Count 3", data)
        self.assertIn(b"(0067) Tj", data)
        self.assertNotIn(b"/Image", data)

    @unittest.skipIf(Image is None, "image tests need Pillow")
    def test_orientation_crop_and_metadata(self):
        source = self.root / "secret-name.jpg"
        exif = Image.Exif()
        exif[274] = 6
        exif[270] = "unwanted note"
        Image.new("RGB", (48, 24), "purple").save(source, exif=exif)
        dims, _ = preview(source, 254, 127, 100, False)
        self.assertEqual(dims, (24, 48))
        dims, _ = preview(source, 254, 127, 100, True)
        self.assertEqual(dims, (100, 50))
        write_pdf(self.path, self.grid, 1, files=[source])
        data = self.path.read_bytes()
        self.check_references(data)
        for tag in [b"secret-name", b"unwanted note", os.fsencode(self.root)]:
            self.assertNotIn(tag, data)

    @unittest.skipIf(Image is None, "image tests need Pillow")
    def test_failed_decoding_preserves_existing_result(self):
        self.path.write_bytes(b"previous")
        source = self.root / "sample.png"
        Image.new("RGBA", (19, 31), (0, 0, 0, 0)).save(source)
        with self.assertRaises(OSError):
            write_pdf(
                self.path, self.grid, 2, files=[source, self.root / "missing.jpg"]
            )
        self.assertEqual(self.path.read_bytes(), b"previous")
        self.assertEqual(len(list(self.root.iterdir())), 2)
        with self.assertRaises(ValueError):
            write_pdf(source, self.grid, 1, files=[source])

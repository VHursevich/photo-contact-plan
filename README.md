# Contact sheet planner

A roll with 67 frames needs three sheets of A4 at the default size. Landscape gives six columns by five rows. Turn the paper upright and only four columns by seven rows fit.

To check the layout or print a blank field log, use Python 3.10+ without any packages.

```sh
python3 sheets.py 67 --width 42 --height 32 --gap 4 > positions.csv
python3 sheets.py 67 --blank --pdf log.pdf
```

## Print a proof

Install Pillow for the image decoder. Pass the frames in the order you want them numbered. The PDF uses four-digit labels so the original names stay off the print.

```sh
python3 -m pip install -r requirements.txt
python3 sheets.py --paper a5 --center --pdf proof.pdf roll/*.jpg
python3 sheets.py --paper letter --width 56 --height 46 --cover --pdf detail.pdf a.png b.jpg
```

The first command with photos keeps the full frame. The second crops each image around the center to fill its rectangle. Both apply EXIF orientation, place transparent areas on white and write fresh JPEG thumbnails. Only the first frame of an animated image is read. The PDF omits source paths and EXIF tags. Pictures can still contain identifying details.

Print at **actual size**. A printer's automatic fit setting can shrink the slots. The default 240 dpi limits thumbnail dimensions. Increasing `--dpi` to 300 can help with small details. The print is intended for picking frames and checking composition. It has no color-management workflow.

## Where the numbers come from

Dimensions are in millimetres, on a 0.1 mm grid. The planner uses integer arithmetic so a final column that fits exactly survives rounding.

* `--paper` accepts `a3`, `a4`, `a5` and `letter`. `--orientation auto` tries both ways and keeps portrait on a tie. Use `portrait` or `landscape` to force a direction.
* `--margin` applies to all sides. Its default is 10 mm. `--gap` is the horizontal and vertical space between slots, normally 4 mm.
* `--width` and `--height` describe one slot including the 5.5 mm caption strip. `--center` balances leftover space around the grid. The final partial page keeps the same grid origin.
* CSV coordinates measure from the top left of each page. The PDF writer converts to points with a bottom-left origin. A PDF accepts 1–9,999 frames. It replaces the output file only after all pages are complete.

Run `python3 -m unittest -v` for packing, page boundaries, PDF cross-references, rotation, metadata handling and recovery after a failed decode.

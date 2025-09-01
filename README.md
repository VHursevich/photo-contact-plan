# Contact sheet planner

A folder of 67 negatives, a stack of A4 paper and room for captions. How many pages do you need?

```sh
python3 sheets.py 67 --width 42 --height 32 --gap 4 > positions.csv
```

The planner tries portrait and landscape A4, then retains the orientation with the most complete slots. Coordinates in the CSV refer to the top left of each slot in millimetres. Each page has a 10 mm border. Include any caption in the height. The program writes positions only, leaving the photographs untouched.

Run `python3 -m unittest` for edge alignment and overflow.

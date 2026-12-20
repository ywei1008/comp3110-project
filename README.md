# Tracking Lines Across File Versions

COMP 3110 course project: a tool that maps each line of an old file to its line in a new file
(`-1` if the line was deleted). See the project report for details on the technique and results.

## Setup

Requires Python 3.9 or newer.

```bash
python -m pip install rapidfuzz
```

## Track lines between two files

```bash
python main.py OLD_FILE NEW_FILE
```

Example:

```bash
python main.py dataset/Yuling_Test2/utils_1.py dataset/Yuling_Test2/utils_2.py
```

Optional: `--k` (number of candidates, default 15) and `--threshold` (minimum similarity, default 0.50).

## Evaluate on a dataset

```bash
python evaluate_dataset.py dataset                  # our dataset
python evaluate_dataset.py path/to/eclipseTest      # provided dataset
```

Add `--show-errors` to list incorrect mappings. Each pair must be named `FILE_1.*`, `FILE_2.*`
and `FILE.xml` in the same folder.

## Bonus: bug-introducing changes

```bash
python bug_tracking.py
```

Traces a bug-fixing line backward across the five file versions in the `Bonus/` folder.

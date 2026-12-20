## Bonus Task – Identification of Bug-Introducing Changes

The bonus task uses our line tracking algorithm to trace a bug-related line backward across five versions of a file from the `github/check-all` repository.

### How to Run

Install the required library:

```bash
python -m pip install rapidfuzz
```

Run the following command from the main project directory:

```bash
python bug_tracking.py
```

### Results

- Bug-fixing commit: `3f7e0ab`
- Fixed line: 82
- Potential bug-introducing commit: `cd072e7`
- Original buggy line: 113

The program tracks the line across all five versions. The result matches our manual investigation of the repository history.

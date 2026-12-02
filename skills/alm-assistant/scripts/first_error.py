"""Finds the first real error in a build or deployment log, skipping the
summary lines that only repeat that something failed.

    python3 first_error.py build.log
    python3 first_error.py DBSync.log --context 3

Prints the first real error with its line number and a few lines before it,
then lists the later error lines so you can see which ones follow from it.
Only reads the file. Needs Python 3.9 or later, no extra packages.
"""

import re
import sys

ERROR = re.compile(r"\berror\b|\bexception\b|\bfailed\b|\bfatal\b", re.I)

# Lines that say "something failed" without saying what. They usually come
# after the real error and are the last thing people see.
SUMMARY = [
    re.compile(p, re.I)
    for p in [
        r"\bBuild FAILED\b",
        r"exited with code",
        r"\bMSB3073\b",
        r"\bMSB4181\b",
        r"returned false but did not log an error",
        r"Done Building Project .* FAILED",
        r"\b\d+ Error\(s\)",
        r"\b\d+ Warning\(s\)",
        r"\b0 errors?\b",
        r"compiled with \d+ errors?",
        r"Compilation of package .* failed",
        r"Sync failed with \d+ error",
        r"Database synchronization failed",
        r"GlobalUpdate script for service model",
        r"The step failed",
        r"Servicing status: Failed",
        r"Rerun step|Resume|Abort",
        r"previous step failed",
        r"No deployable package was published",
        r"Build failed\.",
        r"^\s*at [\w.]+\(",
        r"DBSync:\s+at ",
        r"##\[warning\]",
        r"\bwarning\b",
    ]
]


def is_summary(line):
    return any(p.search(line) for p in SUMMARY)


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    context = 2
    if "--context" in argv:
        context = int(argv[argv.index("--context") + 1])
    with open(argv[1], encoding="utf-8", errors="replace") as handle:
        lines = handle.read().splitlines()

    errors = [
        (n, line)
        for n, line in enumerate(lines, 1)
        if not line.lstrip().startswith("#") or line.lstrip().startswith("##[")
        if ERROR.search(line)
    ]
    real = [(n, line) for n, line in errors if not is_summary(line)]
    if not real:
        print("No error lines found that aren't summaries. Paste more of the log, from before the failure.")
        return 0

    first_n, first_line = real[0]
    print(f"FIRST REAL ERROR (line {first_n}):")
    print(f"  {first_line.strip()}")
    start = max(1, first_n - context)
    if start < first_n:
        print("\nLines before it:")
        for n in range(start, first_n):
            print(f"  {n}: {lines[n - 1].strip()}")
    later = [(n, line) for n, line in errors if n > first_n]
    if later:
        print(f"\nLATER ERROR LINES ({len(later)}), often caused by the first one:")
        for n, line in later[:12]:
            kind = "summary" if is_summary(line) else "error"
            print(f"  {n} [{kind}]: {line.strip()[:160]}")
        if len(later) > 12:
            print(f"  ... and {len(later) - 12} more")
    last_n, last_line = errors[-1]
    if last_n != first_n:
        print(f"\nLAST ERROR LINE (line {last_n}) is not the cause: {last_line.strip()[:160]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

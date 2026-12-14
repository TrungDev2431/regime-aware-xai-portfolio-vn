"""Run local OCR only on pages without a usable text layer."""

import subprocess, os, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from scripts.disclosures import ROOT, CACHE, index

TEXT = ROOT / "text"


def extract(job):
    h, n = job
    p = TEXT / h
    p.mkdir(parents=True, exist_ok=True)
    if any(p.glob(f"{n}.*")):
        return
    file = str(CACHE / h)
    opts = ["-f", str(n), "-l", str(n)]
    b = subprocess.run(["pdftotext", "-layout", *opts, file, "-"], capture_output=True).stdout
    kind = "txt"
    if sum(x in b"1234567890" for x in b) < 40:
        im = subprocess.run(
            ["pdftoppm", *opts, "-singlefile", "-gray", "-scale-to", "1850", file],
            capture_output=True,
        ).stdout
        if not im:
            return
        kind = "ocr"
        b = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "vie+eng", "--psm", "6"],
            input=im,
            capture_output=True,
            check=True,
            env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        ).stdout
    (p / f"{n}.{kind}").write_bytes(b)


if __name__ == "__main__":
    jobs = [
        (r["sha"], n)
        for u, r in reversed(index().items())
        if ".pdf" in u.lower()
        for n in range(int(sys.argv[1]), 1 + int(sys.argv[2]))
    ]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(extract, jobs))

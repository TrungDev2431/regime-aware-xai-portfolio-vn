import sys
from concurrent.futures import ThreadPoolExecutor

from scripts import ocr_reports as o
from scripts.field_sources import STORE, activate, d


def run(vendor=False):
    activate()
    o.CACHE = d.CACHE
    o.TEXT = STORE / "text"
    jobs = [
        (v["sha"], n)
        for u, v in d.index().items()
        if ".pdf" in u.lower()
        and v["host"] in ("www.reecorp.com", "cdn.pnj.io", "cafefnew.mediacdn.vn")
        and ("cafefnew" in u) == vendor
        for n in range(1, 10 if vendor else 14)
    ]
    with ThreadPoolExecutor(7) as ex:
        list(ex.map(o.extract, dict.fromkeys(jobs)))


if __name__ == "__main__":
    run("vendor" in sys.argv)


def columns():
    """Second OCR pass on PNJ's current-balance column. Keep evidence separate."""
    import os
    import subprocess

    from scripts.field_sources import candidates

    activate()
    idx = d.index()

    def scan(job):
        h, n = job
        dest = STORE / "balances" / h
        dest.mkdir(exist_ok=True, parents=True)
        f = dest / f"{n}.txt"
        if f.exists():
            return
        b = subprocess.run(
            [
                "pdftoppm",
                "-f",
                str(n),
                "-l",
                str(n),
                "-singlefile",
                "-scale-to",
                "2400",
                "-gray",
                "-x",
                "918",
                "-W",
                "365",
                str(d.CACHE / h),
            ],
            capture_output=True,
            check=True,
        ).stdout
        import io

        import numpy as np
        from PIL import Image
        from scipy.ndimage import binary_dilation, binary_opening

        ink = np.array(Image.open(io.BytesIO(b))) < 160
        lines = binary_opening(ink, np.ones((1, 65))) | binary_opening(ink, np.ones((70, 1)))
        ink[binary_dilation(lines)] = False
        z = io.BytesIO()
        Image.fromarray(~ink).save(z, format="PNG")
        b = z.getvalue()
        b = subprocess.run(
            [
                "tesseract",
                "stdin",
                "stdout",
                "--psm",
                "6",
                "-l",
                "eng",
                "-c",
                "tessedit_char_whitelist=0123456789.,",
            ],
            input=b,
            env={**os.environ, "OMP_THREAD_LIMIT": "1"},
            capture_output=True,
            check=True,
        ).stdout
        f.write_bytes(b)

    jobs = [
        (idx[u]["sha"], n)
        for t, _, a, u, _ in candidates()
        if t == "PNJ" and "quý" in a and u in idx
        for n in [3, 4, 5]
    ]
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(scan, jobs))


if __name__ == "__main__" and "columns" in sys.argv:
    columns()

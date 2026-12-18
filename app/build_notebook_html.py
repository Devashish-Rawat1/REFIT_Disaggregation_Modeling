"""Convert the four analysis notebooks to standalone HTML for the Streamlit "View notebooks" page.

Run from the repository root after re-running or editing a notebook:
    python app/build_notebook_html.py
The HTML files are committed (app/notebooks_html/), so the deployed app needs no Jupyter.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "notebooks_html"
OUT.mkdir(exist_ok=True)

for nb in sorted((ROOT / "notebooks").glob("0[1-4]_*.ipynb")):
    subprocess.run(
        [sys.executable, "-m", "nbconvert", "--to", "html", "--template", "classic",
         "--output-dir", str(OUT), str(nb)],
        check=True,
    )
    print("built", nb.stem)

import re
import shutil
import subprocess

import pytest

from build import facts
from db import ROOT

PDF = ROOT / "docs/executive-brief.pdf"


def test_brief_has_two_pages():
    assert len(re.findall(rb"/Type\s*/Page[^s]", PDF.read_bytes())) == 2


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="pdftotext is not installed")
def test_brief_shows_current_numbers():
    text, t = subprocess.run(["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True, check=True).stdout, facts()
    for k in ("cur.all.late", "rec.all.late", "cand.all.late", "alone.early.late", "rec.money.first", "rec.all.sure"):
        assert t[k] in text, k
    assert "[[" not in text

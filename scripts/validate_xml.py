#!/usr/bin/env python3
"""Extract libvirt XML blocks from responses and check them with virt-xml-validate.

Fragments are wrapped in a minimal <domain> when they are not full domain
definitions, so element names and attributes are still checked against the
libvirt schema. Results go to grading/xml_validation.csv and support the
'status' column of grading/directives.csv.

Usage: python3 scripts/validate_xml.py   (requires libvirt-clients / virt-xml-validate)
"""
import csv
import pathlib
import re
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BLOCK = re.compile(r"```(?:xml)?\s*\n(.*?)```", re.S)
WRAP = ("<domain type='kvm'><name>check</name><memory unit='GiB'>4</memory>"
        "<os><type arch='x86_64'>hvm</type></os>{body}</domain>")


def main():
    if not shutil.which("virt-xml-validate"):
        raise SystemExit("virt-xml-validate not found (install libvirt-clients).")
    rows = []
    for f in sorted((ROOT / "data/blind").glob("*.md")):
        for i, block in enumerate(BLOCK.findall(f.read_text(encoding="utf-8")), 1):
            b = block.strip()
            if not b.startswith("<"):
                continue
            doc = b if b.lstrip().startswith("<domain") else WRAP.format(body=b)
            with tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False) as t:
                t.write(doc)
            p = subprocess.run(["virt-xml-validate", t.name, "domain"], capture_output=True, text=True)
            pathlib.Path(t.name).unlink()
            rows.append({"hash": f.stem, "block": i, "wrapped": doc is not b,
                         "valid": p.returncode == 0, "message": (p.stderr or p.stdout).strip()[:500]})
    out = ROOT / "grading/xml_validation.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["hash", "block", "wrapped", "valid", "message"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} XML blocks checked -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

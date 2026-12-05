"""Removes auth token values from the evidence logs so nothing reusable is committed."""
import glob
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
for path in glob.glob(os.path.join(here, "..", "evidence", "api-run*.json")):
    text = open(path, encoding="utf-8").read()
    text, n1 = re.subn(r'(\\?"token\\?":\s*\\?")[0-9a-f]{6,}(\\?")', r"\1<TOKEN>\2", text)
    text, n2 = re.subn(r"token=[0-9a-f]{10,}", "token=<TOKEN>", text)
    open(path, "w", encoding="utf-8").write(text)
    print(os.path.basename(path), "token values scrubbed:", n1, n2)

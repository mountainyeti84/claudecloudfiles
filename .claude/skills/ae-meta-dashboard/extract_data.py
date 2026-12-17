#!/usr/bin/env python3
"""Pull the embedded data (const D=...;) out of a published dashboard page.
usage: python3 extract_data.py page.html > base.json"""
import sys, json
s = open(sys.argv[1]).read()
i = s.index("const D=") + len("const D=")
obj, end = json.JSONDecoder().raw_decode(s, i)
json.dump(obj, sys.stdout, ensure_ascii=False, indent=1)

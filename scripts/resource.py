"""Summarize the synthesized top-level primitives; netlist remains in build/."""
from collections import Counter
from pathlib import Path
import json
import sys

netlist, out = sys.argv[1:3]
top = json.loads(Path(netlist).read_text())['modules']['stream_ddc']
cells = dict(sorted(Counter(c['type'] for c in top['cells'].values()).items()))
ports = sum(len(p['bits']) for p in top['ports'].values())
assert all(not k.startswith('$') or k == '$scopeinfo' for k in cells), cells
assert cells.get('MULT18X18D',0)>0, cells
result = {"target": "Lattice ECP5 family", "top":"stream_ddc", "port_bits":ports, "cells":cells}
Path(out).write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))

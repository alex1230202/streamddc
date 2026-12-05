"""Extract clock-domain timing and implementation utilization from nextpnr."""
import json
from pathlib import Path
import sys

report = json.loads(Path(sys.argv[1]).read_text())
domains = report.get('fmax', {})
assert domains, 'nextpnr did not produce a clock-domain timing result'
clock, f = min(domains.items(),key=lambda v: v[1]['achieved'])
util = {k:v for k,v in report['utilization'].items() if v['used']}
info = {"device":"LFE5U-85F", "package":"CABGA381", "speed_grade":6,
        "seed":7,"io_constraints":"Unconstrained board I/O; internal clock-domain timing only",
        "clock_domain":clock,"target_mhz":f['constraint'],"achieved_mhz":f['achieved'],
        "closed":f['achieved']>=f['constraint'],"utilization":util}
Path(sys.argv[2]).write_text(json.dumps(info,indent=2)+'\n')
print(json.dumps(info,ensure_ascii=False))

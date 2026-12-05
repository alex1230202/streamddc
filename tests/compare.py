"""Extra unit coverage and a paired architectural regression."""
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import shlex
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from model.fixed import halfband

def stage_edges():
    rng=random.Random(83371)
    levels=[-131072,-131071,-91123,0,93272,131070,131071]
    x=[(levels[k%7],levels[6-k%7]) if k%3 else
       (rng.randint(-131072,131071),rng.randint(-131072,131071)) for k in range(768)]
    want=halfband(x)
    def store(name, values):
        path=root/'build'/name
        path.write_text(''.join(f'{((a&262143)<<18)|(b&262143):09x}\n' for a,b in values))
        return path
    src,ref=store('wide-stage.in',x),store('wide-stage.ref',want)
    vvp=shlex.split(os.environ.get('VVP','vvp'))
    log=[]
    for fold in [2,4]:
        r=subprocess.run(vvp+[f'build/tb-stage-{fold}',f'+src={src}',f'+gold={ref}'],cwd=root,text=True,capture_output=True,check=True,timeout=30)
        log.extend(l for l in r.stdout.splitlines() if l.startswith('PASS'))
    (root/'build/stage-edges.txt').write_text('\n'.join(log)+'\n')
    print('\n'.join(log))

def compare():
    build=root/'build'
    ref=build/'reference'
    flat=json.loads((build/'functional.json').read_text())
    orig=json.loads((ref/'functional.json').read_text())
    data={}
    for name,status in flat.items():
        a=(build/f'{name}.csv').read_bytes()
        b=(ref/f'{name}.csv').read_bytes()
        assert a==b, name
        data[name]={"complex_outputs":status['out'],"sha256":sha256(a).hexdigest(),
                    "parallel_cycles_to_first":orig[name]['latency'],"folded_cycles_to_first":status['latency']}
    (build/'architecture-comparison.json').write_text(json.dumps(data,indent=2)+'\n')
    print(f'PASS both RTL architectures agree on {sum(x["complex_outputs"] for x in data.values())} complex outputs in {len(data)} scenarios')

if __name__=='__main__':
    stage_edges() if sys.argv[1]=='edges' else compare()

"""Icarus scoreboard plus spectral and cycle measurements."""
import argparse
import cmath
import csv
import json
import math
import os
from pathlib import Path
import random
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from model.fixed import ddc, H, tuning_word
WORK = ROOT/'build'
TB = WORK/'tb'


def rtl(name, data, mode, seed=1353):
    expected = ddc(data)
    src = WORK/f'{name}.in'
    gold = WORK/f'{name}.ref'
    dump = WORK/f'{name}.csv'
    src.write_text(''.join(f'{step:08x}{i&65535:04x}{q&65535:04x}\n' for step,i,q in data),encoding='ascii')
    gold.write_text(''.join(f'{i&65535:04x}{q&65535:04x}\n' for i,q in expected),encoding='ascii')
    cmd=shlex.split(os.environ.get('VVP','vvp')) 
    run=subprocess.run(cmd+[str(TB),f'+n={len(data)}',f'+src={src}',f'+gold={gold}',f'+dump={dump}',f'+mode={mode}',f'+seed={seed}'],
                       cwd=ROOT,capture_output=True,text=True,timeout=50)
    if run.returncode: raise RuntimeError(run.stdout+run.stderr)
    vals=[tuple(map(int,r.split(','))) for r in dump.read_text().splitlines()]
    assert vals==expected, name
    info=next(l for l in run.stdout.splitlines() if l.startswith('PASS'))
    print(name,info,flush=True)
    return vals,{k:int(v) for k,v in (x.split('=') for x in info.split()[1:])}


def random_input(n, seed, fixed=None):
    r=random.Random(seed)
    return [((fixed if fixed is not None else r.getrandbits(32)),r.randint(-32768,32767),r.randint(-32768,32767)) for _ in range(n)]


def tests():
    runlog={}
    def run(name,x,mode,seed=1353):
        y,t=rtl(name,x,mode,seed)
        runlog[name]=t
        return y
    step=tuning_word(5/32)
    impulse=[(0,30000,-23000)]+[(0,0,0)]*255
    run('impulse',impulse,0)
    run('full_rate',random_input(4096,122,step),0)
    x=random_input(4099,231)
    a=run('phase_change_no_stalls',x,0)
    b=run('phase_change_stalls',x,1,13)
    assert a==b
    run('reset_with_pending_outputs',x,2,51)
    run('large_bursty',random_input(8195,922,step),1,1998)
    run('long_backpressure',random_input(2051,575),3,59)
    pos=run('positive_clip',[(tuning_word(1/8),0,0)]+[(0,32767,32767)]*255,0)
    neg=run('negative_clip',[(tuning_word(1/8),0,0)]+[(0,-32768,-32768)]*255,0)
    assert pos[-1]==(32767,0) and neg[-1]==(-32768,0)
    assert run('zero_and_tail',[(step,0,0)]*21,0)==[(0,0)]*5
    path=WORK/'functional.json'
    path.write_text(json.dumps(runlog,indent=2)+'\n')
    print(f'PASS {len(runlog)} scenarios, {sum(x["out"] for x in runlog.values())} exact complex outputs')


def tone_case(name, deltas, n=4608):
    center=5/32
    amp=9000
    signal=[]
    for k in range(n):
        z=sum((amp*cmath.exp(2j*math.pi*(center+f)*k) for f in deltas),0j)
        signal.append((tuning_word(center),round(z.real),round(z.imag)))
    y,status=rtl(name,signal,0)
    # Skip initial filter transient. Remaining 1024 output samples are coherent.
    values=[complex(i,q) for i,q in y[-1024:]]
    gain=[]
    for f in deltas:
        amp_out=abs(sum(z*cmath.exp(-2j*math.pi*(f*4)*k) for k,z in enumerate(values)))/len(values)
        gain.append(20*math.log10(max(amp_out/amp,1e-7)))
    return gain,status


def measure():
    measured=[]
    for j,d in enumerate([0,1/64,3/64,5/64,7/64,9/64,11/64,12/64,14/64,18/64,22/64,27/64]):
        g,_=tone_case(f'sweep_{j}',[d]); measured.append((d,g[0]))
    g,timing=tone_case('two_tone',[3/64,12/64])
    assert abs(g[0])<.25 and g[0]-g[1]>57, g
    with (WORK/'spectrum.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['delta_over_fs','predicted_db','rtl_tone_db']);values=dict(measured)
        for n in range(513):
            f0=n/1024
            a=abs(sum(v*cmath.exp(-2j*math.pi*f0*k) for k,v in enumerate(H)))/131072
            b=abs(sum(v*cmath.exp(-4j*math.pi*f0*k) for k,v in enumerate(H)))/131072
            w.writerow([f0,20*math.log10(max(a*b,1e-7)),values.get(f0,'')])
    result={'wanted_delta_over_fs':3/64,'blocker_delta_over_fs':12/64,'wanted_gain_db':g[0],
            'blocker_gain_db':g[1],'blocker_rejection_relative_db':g[0]-g[1],
            'normalization':'Fs = accepted input sample rate', 'first_output_latency_cycles':timing['latency'],
            'steady_input_samples_per_clk':1,'steady_output_samples_per_4clk':1}
    (WORK/'spectral_metrics.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--measure',action='store_true')
    p.add_argument('--tb', type=Path, default=TB)
    p.add_argument('--outdir', type=Path, default=WORK)
    args=p.parse_args()
    WORK=args.outdir.resolve()
    TB=args.tb.resolve()
    WORK.mkdir(parents=True,exist_ok=True)
    measure() if args.measure else tests()

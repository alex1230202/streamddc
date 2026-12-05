"""Generate deterministic ROMs with Python stdlib only (checked into source)."""
from math import pi, sin, sqrt
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parents[1]


def i0(x):
    term = total = 1.0
    for n in range(1, 28):
        term *= (x/(2*n))**2
        total += term
    return total


def halfband():
    radii = range(15, 0, -2)
    lobes = [sin(pi*d/2)/(pi*d) * i0(7.4*sqrt(1-(d/15)**2))/i0(7.4) for d in radii]
    coefficients = [round(v*(1<<15)/sum(lobes)) for v in lobes]
    coefficients[-1] += (1<<15) - sum(coefficients)
    return coefficients


def tables():
    # Use a symmetric signed amplitude of 32767 (no special -32768).
    rom = ''.join(f'{round(32767*sin(2*pi*k/1024))&65535:04x}\n' for k in range(1024))
    coeff = "// Outer pairs toward center. Q1.17; center=65536. Generated.\n"
    coeff += ''.join(f"            {i}: hb_coefficient = {'-' if v < 0 else ''}18'sd{abs(v)};\n" for i,v in enumerate(halfband()))
    return {'sine_q15.hex': rom, 'hb_coeff.svh': coeff}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    opts = p.parse_args()
    for name, data in tables().items():
        path = ROOT/'rtl'/name
        if opts.check:
            assert path.read_text() == data, f'stale table: {name}'
        else:
            path.write_text(data)


if __name__ == '__main__':
    main()

"""Quarter-wave transformer calculator for microstrip.

Works out the transformer impedance, the width and length of each microstrip
line, and the reflection with and without the transformer.

    python qwt.py
    python qwt.py --z0 50 --zl 100 --freq 2 --er 3.38 --height 0.813

Only the standard library is needed.
"""

import argparse
import cmath
import math
from dataclasses import dataclass

C = 299_792_458.0            # speed of light, m/s
MU0 = 4e-7 * math.pi         # permeability of free space, H/m
ETA0 = MU0 * C               # impedance of free space, ohm


@dataclass
class Board:
    """Substrate and copper. Lengths are in millimetres."""

    er: float = 3.38          # relative permittivity
    height: float = 0.813     # substrate height
    copper: float = 0.017     # copper thickness
    tan_d: float = 0.0027     # loss tangent
    sigma: float = 4.1e7      # copper conductivity, S/m


@dataclass
class Line:
    """One microstrip line. Width and length are in millimetres."""

    width: float
    length: float


# --------------------------------------------------------------------------
# Impedances
# --------------------------------------------------------------------------
def transformer_impedance(z0, zl):
    """Impedance of the quarter-wave line that matches a real zl to z0."""
    if z0 <= 0 or zl <= 0:
        raise ValueError("a single quarter-wave line only matches positive, real impedances")
    return math.sqrt(z0 * zl)


def fractional_bandwidth(z0, zl, gamma_max):
    """Bandwidth over f0 where |reflection| stays below gamma_max (ideal lines)."""
    if z0 == zl or gamma_max >= abs(zl - z0) / (zl + z0):
        return 2.0
    x = gamma_max / math.sqrt(1 - gamma_max**2) * 2 * math.sqrt(z0 * zl) / abs(zl - z0)
    return 2 - 4 / math.pi * math.acos(x)


# --------------------------------------------------------------------------
# Microstrip: Hammerstad and Jensen, with Kirschning and Jansen dispersion
# --------------------------------------------------------------------------
def _z_air(u):
    f = 6 + (2 * math.pi - 6) * math.exp(-((30.666 / u) ** 0.7528))
    return ETA0 / (2 * math.pi) * math.log(f / u + math.sqrt(1 + (2 / u) ** 2))


def _e_eff(u, er):
    a = (1 + math.log((u**4 + (u / 52) ** 2) / (u**4 + 0.432)) / 49
         + math.log(1 + (u / 18.1) ** 3) / 18.7)
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    return (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)


def microstrip(width, freq_ghz, board=Board()):
    """Return (impedance in ohm, effective permittivity) of a microstrip line."""
    u, t, er = width / board.height, board.copper / board.height, board.er
    if t > 0:   # the copper thickness makes the line look slightly wider
        coth = 1 / math.tanh(math.sqrt(6.517 * u))
        extra_air = t / math.pi * math.log(1 + 4 * math.e / (t * coth**2))
        extra = extra_air * (1 + 1 / math.cosh(math.sqrt(er - 1))) / 2
    else:
        extra_air = extra = 0.0
    u_air, u_sub = u + extra_air, u + extra
    e_static = _e_eff(u_sub, er) * (_z_air(u_air) / _z_air(u_sub)) ** 2
    z_static = _z_air(u_sub) / math.sqrt(_e_eff(u_sub, er))

    fn = freq_ghz * board.height          # GHz mm
    p1 = (0.27488 + (0.6315 + 0.525 / (1 + 0.0157 * fn) ** 20) * u
          - 0.065683 * math.exp(-8.7513 * u))
    p2 = 0.33622 * (1 - math.exp(-0.03442 * er))
    p3 = 0.0363 * math.exp(-4.6 * u) * (1 - math.exp(-((fn / 38.7) ** 4.97)))
    p4 = 1 + 2.751 * (1 - math.exp(-((er / 15.916) ** 8)))
    p = p1 * p2 * ((0.1844 + p3 * p4) * fn) ** 1.5763
    e_f = er - (er - e_static) / (1 + p)
    z_f = z_static * math.sqrt(e_static / e_f) * (e_f - 1) / (e_static - 1)
    return z_f, e_f


def width_for(impedance, freq_ghz, board=Board()):
    """Microstrip width in mm that gives the wanted impedance."""
    low, high = 0.01 * board.height, 40 * board.height
    if not microstrip(high, freq_ghz, board)[0] < impedance < microstrip(low, freq_ghz, board)[0]:
        raise ValueError(f"{impedance} ohm can't be made on this board")
    for _ in range(80):     # a wider line always has a lower impedance
        mid = (low + high) / 2
        if microstrip(mid, freq_ghz, board)[0] > impedance:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def wavelength(width, freq_ghz, board=Board()):
    """Guided wavelength in mm."""
    return C / (freq_ghz * 1e9 * math.sqrt(microstrip(width, freq_ghz, board)[1])) * 1e3


def design_line(impedance, wavelengths, freq_ghz, board=Board()):
    width = width_for(impedance, freq_ghz, board)
    return Line(width, wavelengths * wavelength(width, freq_ghz, board))


# --------------------------------------------------------------------------
# Reflection and transmission of lines in a row
# --------------------------------------------------------------------------
def _loss(width, freq_ghz, board):
    """Attenuation in Np/m: substrate loss plus copper loss."""
    z, e = microstrip(width, freq_ghz, board)
    f = freq_ghz * 1e9
    k0 = 2 * math.pi * f / C
    dielectric = k0 * board.er * (e - 1) * board.tan_d / (2 * math.sqrt(e) * (board.er - 1))
    if not board.sigma:
        return dielectric
    rs = math.sqrt(math.pi * f * MU0 / board.sigma)
    crowding = math.exp(-1.2 * (z * math.sqrt(e) / ETA0) ** 0.7)
    return dielectric + rs / (z * width * 1e-3) * crowding


def simulate(lines, z_in, z_out, freq_ghz, board=Board()):
    """Return (S11, S21) of the lines between a z_in port and a z_out port."""
    a, b, c, d = 1, 0, 0, 1
    for line in lines:
        z, e = microstrip(line.width, freq_ghz, board)
        gamma = complex(_loss(line.width, freq_ghz, board),
                        2 * math.pi * freq_ghz * 1e9 * math.sqrt(e) / C)
        gl = gamma * line.length * 1e-3
        ch, sh = cmath.cosh(gl), cmath.sinh(gl)
        a, b, c, d = (a * ch + b * sh / z, a * z * sh + b * ch,
                      c * ch + d * sh / z, c * z * sh + d * ch)
    total = a * z_out + b + c * z_in * z_out + d * z_in
    return ((a * z_out + b - c * z_in * z_out - d * z_in) / total,
            2 * math.sqrt(z_in * z_out) / total)


def db(value):
    return 20 * math.log10(abs(value))


# --------------------------------------------------------------------------
def main(argv=None):
    p = argparse.ArgumentParser(description="Design a microstrip quarter-wave transformer.")
    p.add_argument("--z0", type=float, default=50, help="line impedance, ohm")
    p.add_argument("--zl", type=float, default=100, help="load impedance, ohm")
    p.add_argument("--freq", type=float, default=2, help="frequency, GHz")
    p.add_argument("--er", type=float, default=3.38, help="relative permittivity")
    p.add_argument("--height", type=float, default=0.813, help="substrate height, mm")
    p.add_argument("--copper", type=float, default=0.017, help="copper thickness, mm")
    p.add_argument("--tand", type=float, default=0.0027, help="loss tangent")
    a = p.parse_args(argv)
    board = Board(a.er, a.height, a.copper, a.tand)
    try:
        zt = transformer_impedance(a.z0, a.zl)
        feed = design_line(a.z0, 0.25, a.freq, board)
        transformer = design_line(zt, 0.25, a.freq, board)
        load = design_line(a.zl, 0.5, a.freq, board)
    except ValueError as error:
        p.error(str(error))

    print(f"Match {a.zl:g} ohm to {a.z0:g} ohm at {a.freq:g} GHz\n")
    print("Line          Impedance     Width       Length")
    for name, z, line, part in (("Input line", a.z0, feed, "1/4 wl"),
                                ("Transformer", zt, transformer, "1/4 wl"),
                                ("Load line", a.zl, load, "1/2 wl")):
        print(f"{name:<12}{z:>7.2f} ohm  {line.width:>6.3f} mm  {line.length:>7.2f} mm  ({part})")

    before = simulate([feed, load], a.z0, a.zl, a.freq, board)[0]
    after = simulate([feed, transformer, load], a.z0, a.zl, a.freq, board)[0]
    print("\nReflection at the input (S11)")
    print(f"  without the transformer  {db(before):7.2f} dB   {abs(before)**2:7.2%} of the power")
    print(f"  with the transformer     {db(after):7.2f} dB   {abs(after)**2:7.2%} of the power")
    width = fractional_bandwidth(a.z0, a.zl, 0.1)
    print(f"\nBandwidth for S11 below -20 dB: {width * a.freq:.2f} GHz ({width:.0%}), ideal lines")


if __name__ == "__main__":
    main()

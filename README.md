# Quarter-Wave Transformer at 2 GHz

## Description

A microstrip matching network that connects a 100 ohm load to a 50 ohm line at 2 GHz. It was designed and simulated in Keysight ADS, then checked with a 3D electromagnetic simulation in CST Studio Suite.

- One quarter-wave line of 70.71 ohm between the 50 ohm line and the load.
- The same board simulated with and without the transformer, in both programs.
- A small Python calculator that repeats the design for other impedances, frequencies and boards.

### Goal

Without matching, about 11% of the power bounces back from the 100 ohm load. The transformer should bring that below 1%, which is an S11 below -20 dB, at 2 GHz.

## Theory

Part of a signal is reflected wherever the impedance changes. A line that is a quarter of a wavelength long can hide the change if it has the right impedance [1].

**1. Find the reflection without matching.** For 50 and 100 ohm it is 1/3, or -9.54 dB.

$$\Gamma = \frac{Z_L - Z_0}{Z_L + Z_0}$$

**2. Find the transformer impedance.** A quarter-wave line of impedance Z₁ turns the load into Z₁²/ZL, where ZL is the load. Setting that equal to Z₀ gives 70.71 ohm.

$$Z_1 = \sqrt{Z_0 Z_L}$$

**3. Find the length.** Part of the field is in the air above the board, so the wavelength depends on the effective permittivity of each line and not on the board's own value of 3.38.

$$\lambda_g = \frac{c}{f\sqrt{\varepsilon_{eff}}} \qquad l = \frac{\lambda_g}{4}$$

**4. Check the bandwidth.** The line is only a quarter wavelength long at one frequency. For a largest accepted reflection Γₘ, the bandwidth is

$$\frac{\Delta f}{f_0} = 2 - \frac{4}{\pi}\arccos\left[\frac{\Gamma_m}{\sqrt{1-\Gamma_m^2}} \cdot \frac{2\sqrt{Z_0 Z_L}}{|Z_L - Z_0|}\right]$$

For an S11 below -20 dB (Γₘ = 0.1) this gives 0.73 GHz.

## Results

### Design requirement

Match 100 ohm to 50 ohm at 2 GHz on this board:

| Permittivity | Loss tangent | Board height | Copper thickness |
|---|---|---|---|
| 3.38 | 0.0027 | 0.813 mm | 0.017 mm |

### Designing the network

The network is three microstrip lines in a row. The drawing shows the board from above, with the widths enlarged five times:

![Board layout with the input line, transformer and load line](docs/layout.png)

We calculated the sizes in two programs, ADS LineCalc and the calculator built into CST:

| Line | Impedance | Width, ADS | Length, ADS | Width, CST | Length, CST |
|---|---|---|---|---|---|
| Input line (λ/4) | 50 Ω | 1.858 mm | 22.94 mm | 1.863 mm | 20.38 mm |
| Transformer (λ/4) | 70.71 Ω | 1.008 mm | 23.51 mm | 1.000 mm | 20.38 mm |
| Load line (λ/2) | 100 Ω | 0.458 mm | 48.17 mm | 0.447 mm | 40.75 mm |

The widths agree within 2.5%, but the CST lengths are 11 to 15% shorter. They come from the board's own permittivity instead of the effective one (step 3), which would tune the match to about 2.3 GHz. So we used the ADS sizes in every simulation.

### Comparing with and without the transformer

| Result at 2 GHz | Without transformer | With transformer |
|---|---|---|
| S11, ADS | -9.62 dB | -55.66 dB |
| S11, CST | -9.28 dB | -22.36 dB |
| Reflected power, ADS | 10.9% | 0.0003% |
| Reflected power, CST | 11.8% | 0.6% |
| Power reaching the load, ADS | 86.6% | 96.6% |
| Power reaching the load, CST | 88.2% | 99.4% |

The goal is met in both programs: less than 1% of the power is reflected. This is S11 over frequency:

![S11 with and without the transformer in ADS and CST](docs/reflection.png)

Without the transformer (gold), the reflection is almost the same at every frequency. With it (purple), S11 stays below -20 dB from 1.64 to 2.36 GHz in ADS and from 1.73 to 2.25 GHz in CST. The ADS bandwidth of 0.72 GHz is very close to the 0.73 GHz from theory.

## Discussion

- The two programs differ most at 2 GHz. ADS joins ideal line sections, while CST solves the whole board, including the steps in width, on the coarse mesh that its student edition allows.
- The CST model has no copper or board loss, so slightly more power reaches the load than in ADS, which includes both.
- The match is narrow because there is only one section. Several sections in a row would widen it [1].
- A quarter-wave line only matches a real load. A load with a reactive part needs that part removed first.
- The CST curve is the [final saved run](data/cst_matched.csv). Without the transformer, only the value at 2 GHz was saved.

## Background

**June 2025**

This was a group assignment for the Microwave Engineering course at Universiti Teknologi Malaysia, by Mohamed Sharfi Abdelgadir Omer, Mohammed Mubarak Alkhalifa Alhussien and Sadia Bintay Asad. The Python calculator, `qwt.py`, was added in December 2026. It uses the microstrip equations from [2] and [3], and its sizes are within 1% of ADS LineCalc.

## References

1. D. M. Pozar, *Microwave Engineering*, 4th ed. Hoboken, NJ, USA: Wiley, 2011, sec. 5.4, "The Quarter-Wave Transformer".
2. E. Hammerstad and O. Jensen, "Accurate Models for Microstrip Computer-Aided Design," *IEEE MTT-S International Microwave Symposium Digest*, 1980, pp. 407-409. [doi:10.1109/MWSYM.1980.1124303](https://doi.org/10.1109/MWSYM.1980.1124303)
3. M. Kirschning and R. H. Jansen, "Accurate model for effective dielectric constant of microstrip with validity up to millimetre-wave frequencies," *Electronics Letters*, vol. 18, no. 6, pp. 272-273, 1982. [doi:10.1049/el:19820186](https://doi.org/10.1049/el:19820186)
4. T. Satitchantrakul, N. Chudpooti, P. Akkaraekthalin, R. Silapunt and D. Torrungrueng, "An Implementation of Compact Quarter-Wave-Like-Transformers Using Multi-section Transmission Lines," *Radioengineering*, vol. 27, no. 1, pp. 101-109, 2018. [doi:10.13164/re.2018.0101](https://doi.org/10.13164/re.2018.0101)
5. S. Kittiwittayapong et al., "Wideband Impedance Matching Using Quarter-Wave-Like-Transformers Implemented by Asymmetric Compact Microstrip Resonant Cells," *RI2C*, 2021, pp. 149-153. [doi:10.1109/RI2C51727.2021.9559819](https://doi.org/10.1109/RI2C51727.2021.9559819)

## License

[MIT](LICENSE)

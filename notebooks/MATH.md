# The answer key: fixed points and eigenvalues from the circuit equations

**Why.** Many methods claim to recover the stability of a system's fixed points from a time series: where the equilibria are, and whether small disturbances grow or die away (the eigenvalues). Testing them needs real, noisy data from a system whose answer is known. Simulations have a known answer but no real noise; lab experiments have real noise but no exact answer.

**What.** This board gives both. The board is an analog computer that solves Lorenz's 1963 equations [8] in real time: three op-amp integrators and two analog multipliers. The board's signal traces the butterfly, circling two unstable fixed points, both saddle foci, without ever settling. Every part obeys a known law, so the equations and their answer can be written down, and the board measures its own equations to pin that answer to each physical copy. This page is the answer key.

**How.** The same steps run in code, with every number on this page checked, in [`math.ipynb`](math.ipynb). The page goes **circuit → ODEs → prediction → experiment**: the parts' laws give the ODEs, the ODEs give the fixed points and eigenvalues, tolerances and calibration say how sure that prediction is, and the recorded data test it.

## 1. The circuit

<p align="center"><img src="../circuit/doc/math/lorenz-circuit.svg" width="100%" alt="Simplified schematic of the Lorenz board: three inverting integrators U1A, U1B, U1C and two AD633 multipliers U3 and U4, with labelled nets"></p>

*Simplified, checked against the KiCad netlist; the hold-and-release switches, ADC buffers and power left out. The exact circuit is the full schematic (source [`circuit/kicad/lorenz.kicad_sch`](../circuit/kicad/lorenz.kicad_sch), PDF in the [board-v1.0 release](https://github.com/martykube/chaotic-lorenz-circuit/releases/tag/board-v1.0)).*

The method is the textbook one [7]: element laws, then Kirchhoff's current law (KCL) at each node. The laws: $`v = iR`$, $`i = C\,dv/dt`$, and an ideal op-amp holds its − input at the + input's voltage (here 0 V, a *virtual ground*) while drawing no current.

**Integrator.** The input currents $`V_i/R_i`$ can only flow into the capacitor:

<p align="center"><img src="../circuit/doc/integrator.svg" width="480" alt="Inverting summing integrator: inputs v1 to vn through R1 to Rn into the minus input of the op-amp, capacitor C from the output back to that input, plus input grounded"></p>

```math
C\,\frac{dV_{\text{out}}}{dt} = -\sum_i \frac{V_i}{R_i} . \qquad\qquad (1)
```
Each output is a state variable; choosing the resistors chooses the equation.

**Multiplier** (AD633). The Lorenz equations need two products, $`xz`$ and $`xy`$. The AD633's law is $`W = (X_1 - X_2)(Y_1 - Y_2)/10\ \text{V} + Z`$. With the unused inputs grounded, U3 gives $`W_1 = -XZ/10`$ and U4 gives $`W_2 = X \cdot YM/10`$.

<p align="center"><img src="../circuit/doc/math/multiplier.svg" width="420" alt="AD633 multiplier: inputs X1, X2, Y1, Y2, output W = (X1 − X2)(Y1 − Y2)/10 V + Z, Z grounded"></p>

**KCL at the three integrators**, with C1 = C2 = C3 = $`C`$ = 47 nF:

```math
\begin{aligned}
C\,\dot X &= -\left( \frac{X}{R_1} + \frac{YM}{R_2} \right) && \text{(U1A)} \\
C\,\dot{YM} &= -\left( \frac{X}{R_3} + \frac{YM}{R_4} + \frac{W_1}{R_5} \right) && \text{(U1B)} \\
C\,\dot Z &= -\left( \frac{Z}{R_6} + \frac{W_2}{R_7} \right) && \text{(U1C)}
\end{aligned} \qquad\qquad (2)
```

**Rescaling to the Lorenz equations.** The Lorenz variables swing too far for a ±12 V board ($`z`$ reaches about 48), so the board carries scaled copies:

```math
X = x/S_X, \qquad YM = -y/S_Y, \qquad Z = z/S_Z, \qquad (S_X, S_Y, S_Z) = (3.054,\ 4.591,\ 7.515) .
```
Substitute these and the multiplier laws into (2), multiply by $`R_4`$, and count time in units of $`\tau = R_4 C = 750\ \text{k}\Omega \times 47\ \text{nF} = 35.25`$ ms:

```math
\begin{aligned}
\dot x &= -\frac{R_4}{R_1}\, x + \frac{R_4 S_X}{R_2 S_Y}\, y \\
\dot y &= \frac{R_4 S_Y}{R_3 S_X}\, x - y - \frac{R_4 S_Y}{10 R_5 S_X S_Z}\, xz \\
\dot z &= -\frac{R_4}{R_6}\, z + \frac{R_4 S_Z}{10 R_7 S_X S_Y}\, xy
\end{aligned} \qquad\qquad (3)
```
Each coefficient is a resistor ratio times a scale ratio, and the values make them the Lorenz parameters:

| Coefficient | Value | Is |
|---|---|---|
| $`R_4/R_1 = 750\text{k}/75\text{k}`$ | 10.000 | $`\sigma`$ |
| $`R_4 S_X / (R_2 S_Y)`$ | 10.0 | $`\sigma`$ again |
| $`R_4 S_Y / (R_3 S_X)`$ | 28.04 | $`\rho`$ |
| $`R_4/R_6 = 750\text{k}/280\text{k}`$ | 2.679 | $`\beta`$ |
| the two product terms | 1.000 | 1 |

The scales were chosen to make the product coefficients exactly 1 and the two $`\sigma`$ terms equal. So the board computes

```math
\dot x = \sigma(y - x), \qquad \dot y = x(\rho - z) - y, \qquad \dot z = xy - \beta z \qquad\qquad (4)
```
with $`\sigma = 10.000`$, $`\rho = 28.041`$, $`\beta = 2.679`$ (`circuit/design.py`). Read line by line, this is the circuit:
- $`\dot x = \sigma(y - x)`$: U1A sums $`X`$ through R1 and $`YM`$ through R2.
- $`\dot y = x(\rho - z) - y`$: U1B sums $`X`$ through R3 ($`\rho x`$), its own output through R4 ($`-y`$), and the product $`xz`$ from U3 through R5.
- $`\dot z = xy - \beta z`$: U1C sums its own output through R6 ($`-\beta z`$) and the product $`xy`$ from U4 through R7.

These are Lorenz's equations, with time in units of $`\tau`$. Scaling the variables changes no eigenvalue; only the time unit does. The real board differs by part tolerances and, above all, the multipliers' gain and offset errors, which is why the board measures its own equations (section 4).

## 2. Solving the ODEs

Everything from here works on (4) alone; the circuit has done its job.

**Fixed points.** All rates zero gives $`y = x`$, $`x^2 = \beta z`$ and $`x(\rho - 1 - z) = 0`$, so three points:

```math
O = (0, 0, 0), \qquad C_\pm = \left(\pm\sqrt{\beta(\rho - 1)},\ \pm\sqrt{\beta(\rho - 1)},\ \rho - 1\right) = (\pm 8.511, \pm 8.511, 27.041). \qquad\qquad (5)
```
On the board, $`C_\pm`$ sits at $`X = \pm 2.787`$ V, $`YM = \mp 1.854`$ V, $`Z = 3.598`$ V.

**Linearised.** Near a fixed point, small offsets obey $`\dot{\boldsymbol\delta} = J\boldsymbol\delta`$ with

```math
J = \begin{pmatrix} -\sigma & \sigma & 0 \\ \rho - z & -1 & -x \\ y & x & -\beta \end{pmatrix} . \qquad\qquad (6)
```
$`J`$ depends on where you are: the multipliers' products curve the flow. That curvature is what this board is for.

## 3. The prediction: fixed points and eigenvalues

> *If I have seen further it is by standing on the shoulders of Giants.*
> — Sir Isaac Newton, letter to Robert Hooke, 1675/6 [1]

None of this is new. Lagrange (1788) [2] read the stability of an equilibrium from the roots of one algebraic equation, now the characteristic equation. Maxwell (1868) [3] applied it to a machine, the steam-engine governor: stable when the real parts of all roots are negative. Routh (1877) [4] and Hurwitz (1895) [5] found tests without root-solving, and Lyapunov (1892) [6] proved that the linearised equations decide the nonlinear ones unless an eigenvalue sits on the imaginary axis.

Try $`\boldsymbol\delta = \mathbf v\, e^{\lambda t}`$; a solution needs $`\det(\lambda I - J) = 0`$.

**At the origin** the $`z`$ direction separates ($`\lambda = -\beta`$) and the $`x, y`$ block gives $`\lambda^2 + (\sigma + 1)\lambda - \sigma(\rho - 1) = 0`$: eigenvalues 11.840, −22.840 and −2.679, a saddle.

**At $`C_\pm`$**, with $`x^* = y^* = c`$ and $`c^2 = \beta(\rho - 1)`$, the **characteristic equation** is

```math
\lambda^3 + (\sigma + \beta + 1)\lambda^2 + \beta(\sigma + \rho)\lambda + 2\sigma\beta(\rho - 1) = 0 , \qquad\qquad (7)
```
with roots

```math
\lambda_r = -13.865, \qquad \lambda_c = 0.0932 \pm 10.221\,i \quad (\text{per time unit}). \qquad\qquad (8)
```
A **saddle focus**: fast decay along one direction, a slow outward spiral in the other two, growing only $`1.059\times`$ per turn. In real time: growth 2.64 s⁻¹, rotation 46.1 Hz, decay −393 s⁻¹. (Check: the roots sum to $`-(\sigma + \beta + 1)`$. ✓)

| Point | Location ($`x, y, z`$) | Eigenvalues (per time unit) | Per second |
|---|---|---|---|
| $`O`$ | $`(0, 0, 0)`$ | 11.840, −22.840, −2.679 | 336, −648, −76 |
| $`C_\pm`$ | $`(\pm 8.511, \pm 8.511, 27.041)`$ | −13.865, 0.0932 ± 10.221 i | −393, 2.64 ± 290 i |

## 4. How sure: tolerances and fitting the board

The multipliers are the weak spot: the AD633 has up to 2 % total error and millivolt offsets. So each board's answer comes in steps:

1. **Nominal:** the numbers above.
2. **Tolerance band:** 2000 simulated boards with random parts, built from this board's resistors and scales (`notebooks/math.ipynb`; `circuit/truth_mc.py` is the design-stage version, at $`\rho = 28`$). With typical multipliers the growth rate could be anywhere in about $`0.093 \pm 0.049`$, half its size, and the multipliers' offsets, not their gains, set it. That is why this board calibrates.
3. **Fitted on the board:** the multipliers' errors cannot be timed on a ramp, so the board measures whole equations (`bench/fit_cal.py`). Switches freeze two signals and release the third, and the firmware records how it moves; about 120 releases per signal, each frozen after a random 60–120 ms of chaotic running, so the frozen values spread over the attractor. With the other two frozen, each equation of (4) is linear in the released signal, so each gets its own coefficients, constant term included, in the volts the ADC reports:

```math
\begin{aligned}
\dot X &= a_0 + a_1\,YM + b_X\,X \\
\dot{YM} &= c_0 + c_1 X + c_2 Z + c_3\,XZ + b_Y\,YM \\
\dot Z &= e_0 + e_1 X + e_2\,YM + e_3\,X\,YM + b_Z\,Z
\end{aligned} \qquad\qquad (9)
```
   During one release the frozen terms are a constant $`k`$, so the signal follows $`v(t) = v_0 e^{bt} + k\,(e^{bt} - 1)/b`$ exactly, and no derivatives are needed. For each equation, $`b`$ is a one-parameter nonlinear least-squares fit over all its releases; given $`b`$, the coefficients are linear and each release's starting value $`v_0`$ drops out. The fixed points then come from a numerical root-find of (9), started at the design's $`C_\pm`$ and $`O`$, and the eigenvalues from its Jacobian, as in (6) but with the fitted numbers.
4. **Compare:** each fitted board should land inside the band. If not, something is wrong, and we find out before using its data.

Growth rate Re $`\lambda_c`$ at $`C_\pm`$ (the hard one):

| | Re $`\lambda_c`$ | Other eigenvalues |
|---|---|---|
| Nominal (schematic) | 0.0932 | as in the table above |
| Parts as rated, uncalibrated (95 %) | about ±0.049 | real ±1.1 %, Im ±1.5 % |
| After calibration (simulated, 24 boards, 90th percentile) | within 0.009 | within 0.4 % |

The simulated calibration includes the ADC's noise and bow; switch charge injection and hold droop are not yet in it (`circuit/DESIGN.md`).

### Three levels for one board

| Level | What it knows | Where |
|---|---|---|
| 1. Circuit equations | the schematic and nominal part values | sections 1-3 |
| 2. Circuit equations fitted to the board | the equations' form; coefficients fitted to the board's hold-and-release recordings (step 3 above) | `bench/fit_cal.py` |
| 3. Estimate from the recording | nothing about the equations: the full state, or one signal by delay embedding | any analysis method; compare it with level 2 |

Level 2 is computed in the raw ADC volts the chaotic records use: an ADC gain or offset error moves the fixed points slightly but not the eigenvalues, and the methods see the same volts, so the comparison at level 3 is like for like. First two boards (2026-12-27/28), growth rate and rotation at $`C_\pm`$:

| | $`C_+`$ | $`C_-`$ |
|---|---|---|
| Level 1 (design, $`\rho = 28.04`$) | $`0.093 \pm 10.22\,i`$ | $`0.093 \pm 10.22\,i`$ |
| Level 2, board 1 (three calibrations agree within 0.3 %) | $`0.090 \pm 10.07\,i`$ | $`0.077 \pm 10.08\,i`$ |
| Level 2, board 2 | $`0.097 \pm 10.05\,i`$ | $`0.077 \pm 10.07\,i`$ |

Both boards sit about 1.5 % below the design in rotation, and both show $`C_+`$ growing faster than $`C_-`$; that asymmetry is still to be explained (design, a shared offset, or the fit).

## 5. The experiment: testing the prediction with data

The board records X, YM and Z, the full state, so a method needs no delay embedding. The trajectory circles $`C_+`$ and $`C_-`$ in turn and visits each only briefly before being thrown to the other, so a method has to infer the fixed points and eigenvalues from short, repeated passes.

- **Easy:** the locations $`C_\pm`$ and the rotation Im $`\lambda_c = 10.2`$, visible in every turn.
- **Hard:** the growth rate Re $`\lambda_c = 0.0932`$, about 1 % of the rotation, so the spiral grows only 6 % per turn; it is also the number the calibration matters most for (section 4).
- **Scoring:** each estimate is compared with the board's fitted answer (level 2) and its range, in the raw ADC volts both sides share.


## References

Sources for the history in §3, the circuit method in §1 and the equations.

1. I. Newton, letter to R. Hooke, 5 February 1675/6. In *The Correspondence of Isaac Newton*, vol. 1, ed. H. W. Turnbull (Cambridge University Press, 1959), p. 416.
2. J.-L. Lagrange, *Méchanique analitique* (Paris: Veuve Desaint, 1788). Later editions: *Mécanique analytique*.
3. J. C. Maxwell, "On governors," *Proceedings of the Royal Society of London* **16**, 270–283 (1868). [doi:10.1098/rspl.1867.0055](https://doi.org/10.1098/rspl.1867.0055)
4. E. J. Routh, *A Treatise on the Stability of a Given State of Motion* (Adams Prize essay; London: Macmillan, 1877).
5. A. Hurwitz, "Ueber die Bedingungen, unter welchen eine Gleichung nur Wurzeln mit negativen reellen Theilen besitzt," *Mathematische Annalen* **46**, 273–284 (1895). [doi:10.1007/BF01446812](https://doi.org/10.1007/BF01446812)
6. A. M. Lyapunov, *The General Problem of the Stability of Motion* (Kharkov Mathematical Society, 1892; in Russian). English translation by A. T. Fuller, *International Journal of Control* **55**(3) (1992). [doi:10.1080/00207179208934253](https://doi.org/10.1080/00207179208934253)
7. A. Agarwal and J. H. Lang, *Foundations of Analog and Digital Electronic Circuits* (Morgan Kaufmann, 2005). The textbook of MIT 6.002.
8. E. N. Lorenz, "Deterministic nonperiodic flow," *Journal of the Atmospheric Sciences* **20**, 130–141 (1963). [doi:10.1175/1520-0469(1963)020<0130:DNF>2.0.CO;2](https://doi.org/10.1175/1520-0469(1963)020%3C0130:DNF%3E2.0.CO;2)

### The giants

<table><tr>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/newton.jpg" width="110" alt="Isaac Newton"><br><sub>Sir Isaac Newton<br>1643–1727</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/lagrange.jpg" width="110" alt="Joseph-Louis Lagrange"><br><sub>Joseph-Louis Lagrange<br>1736–1813</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/maxwell.jpg" width="110" alt="James Clerk Maxwell"><br><sub>James Clerk Maxwell<br>1831–1879</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/routh.jpg" width="110" alt="Edward Routh"><br><sub>Edward Routh<br>1831–1907</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/hurwitz.jpg" width="110" alt="Adolf Hurwitz"><br><sub>Adolf Hurwitz<br>1859–1919</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/lyapunov.jpg" width="110" alt="Aleksandr Lyapunov"><br><sub>Aleksandr Lyapunov<br>1857–1918</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/agarwal.jpg" width="110" alt="Anant Agarwal"><br><sub>Anant Agarwal<br>with Jeffrey H. Lang<br>circuits textbook, 2005</sub></td>
<td align="center" valign="top"><img src="../circuit/art/badge.png" width="110" alt="The Lorenz butterfly badge"><br><sub>Edward N. Lorenz<br>1917–2008<br><i>who gave us the butterfly</i></sub></td>
</tr></table>

<sub>Portraits from Wikimedia Commons: [Isaac Newton](https://commons.wikimedia.org/wiki/File:Portrait_of_Sir_Isaac_Newton,_1689_(brightened).jpg) (public domain); [Joseph-Louis Lagrange](https://commons.wikimedia.org/wiki/File:Lagrange_crop.jpg) (cc0); [James Clerk Maxwell](https://commons.wikimedia.org/wiki/File:James-Clerk-Maxwell-1831-1879.jpg) (public domain); [Edward Routh](https://commons.wikimedia.org/wiki/File:Edward_J_Routh.jpg) (public domain); [Adolf Hurwitz](https://commons.wikimedia.org/wiki/File:Adolf_Hurwitz.jpg) (public domain); [Aleksandr Lyapunov](https://commons.wikimedia.org/wiki/File:Alexander_Ljapunow_jung.jpg) (public domain); [Anant Agarwal](https://commons.wikimedia.org/wiki/File:Anant_Agarwal_in_2015_New_America_panel.jpg) (New America, CC BY 3.0, cropped).</sub>

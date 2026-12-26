# The answer key: fixed points and eigenvalues from the circuit equations

<img src="circuit/art/badge.png" align="right" width="150" alt="The Chaotic Lorenz badge from the back of the board">

The circuit is an analog computer: its op-amp integrators simulate a dynamical system in real time, and the board records the result. We solve the circuit's equations for the expected answer (fixed points and eigenvalues), then measure the real board with its calibration switches and compare the expected answer with the calibrated one. Methods that estimate stability from the recorded signal are then scored against that calibrated answer.

Solving the equations takes three steps: find the fixed points, linearise around each one, take eigenvalues.

## 0. From the circuit to the equations

Both boards are built from one textbook block, the **inverting op-amp integrator**: an op-amp with a capacitor $`C`$ from its output back to its inverting input (the *summing node*), and each input voltage $`V_i`$ fed to that node through its own resistor $`R_i`$. The op-amp drives its output so that the summing node sits at 0 V (a *virtual ground*). Each input then pushes a current $`V_i/R_i`$ into the node. Nothing flows into the op-amp itself, so all of that current must go through the capacitor, and a capacitor's current is $`C\, dV/dt`$. 

<p align="center"><img src="circuit/doc/integrator.svg" width="560" alt="Inverting summing integrator: inputs v1 to vn through R1 to Rn into the minus input of the op-amp, capacitor C from the output back to that input, plus input grounded"></p>

With the output on the far side of the capacitor:

```math
C\,\frac{dV_{\text{out}}}{dt} = -\sum_i \frac{V_i}{R_i} \qquad\qquad (1)
```
That is the whole trick: **each integrator output is a state variable, and its rate of change is a weighted sum of the voltages wired into it**, with weight $`1/R_i`$ and a minus sign. Choosing the resistors chooses the equation.

The Lorenz system also needs products ($`xz`$ and $`xy`$). Those come from two **AD633 analog multipliers**, whose output is $`W = (X_1 - X_2)(Y_1 - Y_2)/10\ \text{V}`$. Part numbers below are from the schematic ([`circuit/kicad/lorenz.kicad_sch`](circuit/kicad/lorenz.kicad_sch)); the three integrator capacitors C1 to C3 are 47 nF C0G (1 %) and the resistors are 0.1 %.

| Block | Parts | Inputs (through) | Gives |
|---|---|---|---|
| U3, multiplier | AD633 | $`X_1`$ = ground, $`X_2`$ = X, $`Y_1`$ = Z | $`W_1 = -XZ/10`$ |
| U4, multiplier | AD633 | $`X_1`$ = X, $`Y_1`$ = YM | $`W_2 = X\cdot YM/10`$ |
| U1A, integrator → X | C1 | X (R1 75k), YM (R2 49.9k) | $`C\dot X = -X/R_1 - YM/R_2`$ |
| U1B, integrator → YM | C2 | X (R3 40.2k), YM (R4 750k), $`W_1`$ (R5 15k) | $`C\dot{YM} = -X/R_3 - YM/R_4 - W_1/R_5`$ |
| U1C, integrator → Z | C3 | Z (R6 280k), $`W_2`$ (R7 40.2k) | $`C\dot Z = -Z/R_6 - W_2/R_7`$ |

Each integrator's input resistors meet at one pole of the 74HC4053 switch U6 (nodes S1, S2, S3): RUN connects them to the summing node, HOLD to ground. That is the hold-and-release calibration: hold two integrators, release the third, and record how it moves.

The board's voltages are scaled copies of the Lorenz variables, chosen to keep every signal inside the ±12 V supply: $`X = x/S_X`$, $`YM = -y/S_Y`$, $`Z = z/S_Z`$. Substitute them and multiply through by $`\tau = R_4 C = 750\text{k} \times 47\text{n}`$. For the first line, for example:

```math
\tau\,\dot x = -\frac{R_4}{R_1}\,x + \frac{R_4\,S_X}{R_2\,S_Y}\,y \qquad\qquad (2)
```
which is $`\dot x = \sigma(y - x)`$ in units of $`\tau`$ once the two coefficients are equal: $`\sigma = R_4/R_1 = 750\text{k}/75\text{k} = 10`$, and the scale ratio $`S_Y/S_X`$ is chosen to make the second one 10 too. The other two lines work the same way: $`\rho = 28.04`$ comes from R3, $`\beta = R_4/R_6 = 750\text{k}/280\text{k} = 2.679`$, and the scales $`S_X, S_Y, S_Z`$ (3.05, 4.59, 7.52) are set so that the product terms come out with coefficient exactly 1. So the equation's parameters are resistor ratios, the time unit is $`R_4 C_2 = 35.25`$ ms, and the multipliers' small gain and offset errors are what the calibration measures.

## 1. The equations

```math
\begin{aligned}
\dot x &= \sigma(y - x) \\
\dot y &= x(\rho - z) - y \\
\dot z &= xy - \beta z
\end{aligned} \qquad\qquad (3)
```
From the component values (`circuit/design.py`): $`\sigma = 10.000`$, $`\rho = 28.041`$, $`\beta = 2.679`$, and one time unit is $`\tau = 750\ \text{k}\Omega \times 47\ \text{nF} = 35.25`$ ms. The board's voltages are scaled copies: $`X = x/3.054`$, $`YM = -y/4.591`$, $`Z = z/7.515`$ (volts). Scaling the variables does not change the eigenvalues; only the time unit does.

## 2. Fixed points: set every rate to zero

- $`\dot x = 0`$ gives $`y = x`$.
- $`\dot z = 0`$ with $`y = x`$ gives $`x^2 = \beta z`$.
- $`\dot y = 0`$ with $`y = x`$ gives $`x(\rho - 1 - z) = 0`$: either $`x = 0`$, or $`z = \rho - 1`$.

So there are three fixed points:

```math
O = (0, 0, 0), \qquad C_\pm = \left(\pm\sqrt{\beta(\rho - 1)},\ \pm\sqrt{\beta(\rho - 1)},\ \rho - 1\right). \qquad\qquad (4)
```
With the board's values, $`\sqrt{2.679 \times 27.041} = 8.511`$, so $`C_\pm = (\pm 8.511, \pm 8.511, 27.041)`$. On the board that is $`X = \pm 2.787`$ V, $`YM = \mp 1.854`$ V, $`Z = 3.598`$ V.

## 3. Linearise: the Jacobian

Near a fixed point, write $`x = x^* + \delta x`$ (and the same for $`y, z`$) and keep only first-order terms. The three equations then stack into one matrix equation for the small offsets:

```math
\frac{d}{dt}\begin{pmatrix} \delta x \\ \delta y \\ \delta z \end{pmatrix} = J \begin{pmatrix} \delta x \\ \delta y \\ \delta z \end{pmatrix},
\qquad
J = \begin{pmatrix} \dfrac{\partial \dot x}{\partial x} & \dfrac{\partial \dot x}{\partial y} & \dfrac{\partial \dot x}{\partial z} \\[8pt] \dfrac{\partial \dot y}{\partial x} & \dfrac{\partial \dot y}{\partial y} & \dfrac{\partial \dot y}{\partial z} \\[8pt] \dfrac{\partial \dot z}{\partial x} & \dfrac{\partial \dot z}{\partial y} & \dfrac{\partial \dot z}{\partial z} \end{pmatrix}
= \begin{pmatrix} -\sigma & \sigma & 0 \\ \rho - z & -1 & -x \\ y & x & -\beta \end{pmatrix} \qquad\qquad (5)
```
Unlike the jerk board, $`J`$ depends on where you are: the product terms $`xz`$ and $`xy`$ (the two AD633 multipliers) curve the flow. That curvature is what this board is for.

## 4. Eigenvalues

> *If I have seen further it is by standing on the shoulders of Giants.*
> — Isaac Newton, letter to Robert Hooke, 1675/6 [1]

None of this section is new. Newton did not do this analysis himself, but the giants who did came soon after. Lagrange, in *Mécanique analytique* (1788) [2], linearised a mechanical system about its equilibrium (small oscillations of a loaded string, then the planets) and read its stability from the roots of one algebraic equation, long called the "secular equation" and now the characteristic equation. The first stability analysis of a machine was Maxwell's "On Governors" (*Proc. R. Soc.* **16**, 270, 1868) [3], on the steam-engine governor. His rule is the one used here: the motion is stable when "all the possible roots, and all the possible parts of the impossible roots" are negative, that is, the real roots and the real parts of the complex ones. Routh (1877) [4] and Hurwitz (1895) [5] found tests that need no root-solving. Lyapunov (1892) [6] proved that the linearised equations decide the stability of the full nonlinear ones whenever no eigenvalue lies on the imaginary axis.

Try a solution $`\boldsymbol\delta = \mathbf v\, e^{\lambda t}`$. Then $`(\lambda I - J)\,\mathbf v = 0`$, which has a solution $`\mathbf v \neq 0`$ only if $`\det(\lambda I - J) = 0`$.

**At the origin**, put $`x = y = z = 0`$ in $`J`$:

```math
\det(\lambda I - J) = \begin{vmatrix} \lambda + \sigma & -\sigma & 0 \\ -\rho & \lambda + 1 & 0 \\ 0 & 0 & \lambda + \beta \end{vmatrix} = (\lambda + \beta)\begin{vmatrix} \lambda + \sigma & -\sigma \\ -\rho & \lambda + 1 \end{vmatrix} = 0 \qquad\qquad (6)
```
The $`z`$ row and column stand alone, giving $`\lambda = -\beta`$; the $`x, y`$ block gives the rest:

```math
\begin{vmatrix} \lambda + \sigma & -\sigma \\ -\rho & \lambda + 1 \end{vmatrix} = \lambda^2 + (\sigma + 1)\lambda - \sigma(\rho - 1) = 0 \ \Rightarrow\ \lambda = \frac{-(\sigma+1) \pm \sqrt{(\sigma+1)^2 + 4\sigma(\rho-1)}}{2}. \qquad\qquad (7)
```
Board values: $`\lambda = (-11 \pm 34.679)/2 = 11.840`$ and $`-22.840`$, plus $`-2.679`$. A saddle: one direction out, two in.

**At $`C_\pm`$**, use $`\rho - z^* = 1`$ and $`x^* = y^* = c`$ with $`c^2 = \beta(\rho - 1)`$:

```math
\det(\lambda I - J) = \det\left[\, \lambda \begin{pmatrix} 1 & 0 & 0 \\ 0 & 1 & 0 \\ 0 & 0 & 1 \end{pmatrix} - \begin{pmatrix} -\sigma & \sigma & 0 \\ 1 & -1 & -c \\ c & c & -\beta \end{pmatrix} \right] = \begin{vmatrix} \lambda + \sigma & -\sigma & 0 \\ -1 & \lambda + 1 & c \\ -c & -c & \lambda + \beta \end{vmatrix} \qquad\qquad (8)
```
Expand along the first row (each entry times the 2×2 determinant left when its row and column are crossed out, with signs $`+,-,+`$):

```math
\begin{aligned}
&= (\lambda + \sigma)\begin{vmatrix} \lambda + 1 & c \\ -c & \lambda + \beta \end{vmatrix} - (-\sigma)\begin{vmatrix} -1 & c \\ -c & \lambda + \beta \end{vmatrix} + 0 \\[6pt]
&= (\lambda+\sigma)\left[(\lambda+1)(\lambda+\beta) + c^2\right] + \sigma\left[c^2 - (\lambda + \beta)\right]
\end{aligned} \qquad\qquad (9)
```
Multiplying out and using $`c^2 = \beta(\rho-1)`$, the $`\sigma\beta`$ terms cancel and setting it to zero gives the **characteristic equation**

```math
\lambda^3 + (\sigma + \beta + 1)\lambda^2 + \beta(\sigma + \rho)\lambda + 2\sigma\beta(\rho - 1) = 0 . \qquad\qquad (10)
```
Board values: $`\lambda^3 + 13.679\lambda^2 + 101.91\lambda + 1448.86 = 0`$, with roots

```math
\lambda_r = -13.865, \qquad \lambda_c = 0.0932 \pm 10.222\,i \quad (\text{per time unit}). \qquad\qquad (11)
```
Check: the roots add to $`-13.679`$: $`-13.865 + 2(0.0932) = -13.679`$. ✓

What it means: each of $`C_\pm`$ is a **saddle focus**. One direction decays fast; in the other two the offset spirals out slowly, growing only $`e^{2\pi \cdot 0.0932/10.222} = 1.059\times`$ per turn. That small growth rate (0.0932, against a rotation of 10.2) is the number that is hardest to estimate from data and the one the benchmark cares most about. In real time, divide by $`\tau`$: growth $`2.64\ \text{s}^{-1}`$, rotation $`10.222/(2\pi \cdot 35.25\ \text{ms}) = 46.2`$ Hz, decay $`-393\ \text{s}^{-1}`$.

| Point | Location ($`x, y, z`$) | Eigenvalues (per time unit) | Per second |
|---|---|---|---|
| $`O`$ | $`(0, 0, 0)`$ | 11.840, −22.840, −2.679 | 336, −648, −76 |
| $`C_\pm`$ | $`(\pm 8.511, \pm 8.511, 27.041)`$ | −13.865, 0.0932 ± 10.222 i | −393, 2.64 ± 290 i |

## 5. Nominal, then calibrated, then compare

Real parts differ from their ratings, and the multipliers are the weak spot: the AD633 has up to 2 % total error and millivolt offsets. So each board's answer is found in three steps, and checked at each.

1. **Nominal:** the numbers above, from the schematic's part values.
2. **Tolerance band:** what a board built from parts anywhere within their ratings could give (`circuit/truth_mc.py`). With typical multipliers, the growth rate at $`C_\pm`$ could be anywhere in about $`0.093 \pm 0.032`$, a third of its size. With pessimistic multipliers even its sign is unsure. That is why this board has to calibrate.
3. **Calibrated:** switches at the integrators' inputs freeze two signals at whatever values they hold and release the third; the firmware records how it moves. Repeating that about 120 times per signal measures each equation, offsets and cross terms included (`bench/fit_cal.py` fits $`\dot x`$ on $`1, x, y`$; $`\dot y`$ on $`1, x, y, z, xz`$; $`\dot z`$ on $`1, x, y, z, xy`$). With the offsets, step 2 (fixed points) no longer has a closed form, so it becomes a small numerical root-find; the Jacobian and eigenvalues are found the same way as above.
4. **Compare:** each calibrated board should land inside the tolerance band. If one does not, something is wrong with that board or with the model, and we find out before using its data. The calibrated value, with its much narrower range, is that board's answer key for the benchmark.

Growth rate Re $`\lambda_c`$ at $`C_\pm`$ (the hard one):

| | Re $`\lambda_c`$ | Other eigenvalues |
|---|---|---|
| Nominal (schematic) | 0.0932 | as in the table above |
| Parts as rated, uncalibrated (95 %) | about ±0.032 | real ±0.9 %, Im ±1.1 % |
| After calibration (simulated, 24 boards, 90th percentile) | within 0.009 | within 0.4 % |
| Board 1 to 5, calibrated | *at bring-up* | |

The simulated calibration assumes the ADC's noise and bow; switch charge injection and hold droop are not yet simulated (`circuit/DESIGN.md`). The real boards will say whether 0.009 holds.

## References

The history in §4, with the original sources.

1. I. Newton, letter to R. Hooke, 5 February 1675/6. In *The Correspondence of Isaac Newton*, vol. 1, ed. H. W. Turnbull (Cambridge University Press, 1959), p. 416.
2. J.-L. Lagrange, *Méchanique analitique* (Paris: Veuve Desaint, 1788). Later editions: *Mécanique analytique*.
3. J. C. Maxwell, "On governors," *Proceedings of the Royal Society of London* **16**, 270–283 (1868). [doi:10.1098/rspl.1867.0055](https://doi.org/10.1098/rspl.1867.0055)
4. E. J. Routh, *A Treatise on the Stability of a Given State of Motion* (Adams Prize essay; London: Macmillan, 1877).
5. A. Hurwitz, "Ueber die Bedingungen, unter welchen eine Gleichung nur Wurzeln mit negativen reellen Theilen besitzt," *Mathematische Annalen* **46**, 273–284 (1895). [doi:10.1007/BF01446812](https://doi.org/10.1007/BF01446812)
6. A. M. Lyapunov, *The General Problem of the Stability of Motion* (Kharkov Mathematical Society, 1892; in Russian). English translation by A. T. Fuller, *International Journal of Control* **55**(3) (1992). [doi:10.1080/00207179208934253](https://doi.org/10.1080/00207179208934253)

### The giants

<table><tr>
<td align="center" valign="top"><img src="circuit/doc/math/giants/newton.jpg" width="110" alt="Isaac Newton"><br><sub>Isaac Newton<br>1643–1727</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/lagrange.jpg" width="110" alt="Joseph-Louis Lagrange"><br><sub>Joseph-Louis Lagrange<br>1736–1813</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/maxwell.jpg" width="110" alt="James Clerk Maxwell"><br><sub>James Clerk Maxwell<br>1831–1879</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/routh.jpg" width="110" alt="Edward Routh"><br><sub>Edward Routh<br>1831–1907</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/hurwitz.jpg" width="110" alt="Adolf Hurwitz"><br><sub>Adolf Hurwitz<br>1859–1919</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/lyapunov.jpg" width="110" alt="Aleksandr Lyapunov"><br><sub>Aleksandr Lyapunov<br>1857–1918</sub></td>
<td align="center" valign="top"><img src="circuit/art/badge.png" width="110" alt="The Lorenz butterfly badge"><br><sub>Edward N. Lorenz<br>1917–2008<br><i>who gave us the butterfly</i></sub></td>
</tr></table>

<sub>Portraits from Wikimedia Commons: [Isaac Newton](https://commons.wikimedia.org/wiki/File:Portrait_of_Sir_Isaac_Newton,_1689_(brightened).jpg) (public domain); [Joseph-Louis Lagrange](https://commons.wikimedia.org/wiki/File:Lagrange_crop.jpg) (cc0); [James Clerk Maxwell](https://commons.wikimedia.org/wiki/File:James-Clerk-Maxwell-1831-1879.jpg) (public domain); [Edward Routh](https://commons.wikimedia.org/wiki/File:Edward_J_Routh.jpg) (public domain); [Adolf Hurwitz](https://commons.wikimedia.org/wiki/File:Adolf_Hurwitz.jpg) (public domain); [Aleksandr Lyapunov](https://commons.wikimedia.org/wiki/File:Alexander_Ljapunow_jung.jpg) (public domain).</sub>

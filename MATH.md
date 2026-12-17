# The answer key: fixed points and eigenvalues from the circuit equations

The circuit is an analog computer: its op-amp integrators simulate a dynamical system in real time, and the board records the result. We solve the circuit's equations for the expected answer (fixed points and eigenvalues), then measure the real board with its calibration switches and compare the expected answer with the calibrated one. Methods that estimate stability from the recorded signal are then scored against that calibrated answer.

Solving the equations takes three steps: find the fixed points, linearise around each one, take eigenvalues.

## 1. The equations

```math
\dot x = \sigma(y - x), \qquad \dot y = x(\rho - z) - y, \qquad \dot z = xy - \beta z
```
From the component values (`circuit/design.py`): $`\sigma = 10.000`$, $`\rho = 28.041`$, $`\beta = 2.679`$, and one time unit is $`\tau = 750\ \text{k}\Omega \times 47\ \text{nF} = 35.25`$ ms. The board's voltages are scaled copies: $`X = x/3.054`$, $`YM = -y/4.591`$, $`Z = z/7.515`$ (volts). Scaling the variables does not change the eigenvalues; only the time unit does.

## 2. Fixed points: set every rate to zero

- $`\dot x = 0`$ gives $`y = x`$.
- $`\dot z = 0`$ with $`y = x`$ gives $`x^2 = \beta z`$.
- $`\dot y = 0`$ with $`y = x`$ gives $`x(\rho - 1 - z) = 0`$: either $`x = 0`$, or $`z = \rho - 1`$.

So there are three fixed points:

```math
O = (0, 0, 0), \qquad C_\pm = \left(\pm\sqrt{\beta(\rho - 1)},\ \pm\sqrt{\beta(\rho - 1)},\ \rho - 1\right).
```
With the board's values, $`\sqrt{2.679 \times 27.041} = 8.511`$, so $`C_\pm = (\pm 8.511, \pm 8.511, 27.041)`$. On the board that is $`X = \pm 2.787`$ V, $`YM = \mp 1.854`$ V, $`Z = 3.598`$ V.

## 3. Linearise: the Jacobian

Near a fixed point, small offsets $`\boldsymbol\delta`$ obey $`\dot{\boldsymbol\delta} = J\boldsymbol\delta`$, with $`J`$ the matrix of partial derivatives:

```math
J = \begin{pmatrix} -\sigma & \sigma & 0 \\ \rho - z & -1 & -x \\ y & x & -\beta \end{pmatrix}
```
Unlike the jerk board, $`J`$ depends on where you are: the product terms $`xz`$ and $`xy`$ (the two AD633 multipliers) curve the flow. That curvature is what this board is for.

## 4. Eigenvalues

Solutions of $`\dot{\boldsymbol\delta} = J\boldsymbol\delta`$ go as $`e^{\lambda t}`$, where $`\det(\lambda I - J) = 0`$.

**At the origin**, $`J`$ splits into two pieces: $`z`$ on its own ($`\lambda = -\beta`$), and $`x, y`$ together:

```math
\det\begin{pmatrix} \lambda + \sigma & -\sigma \\ -\rho & \lambda + 1 \end{pmatrix} = \lambda^2 + (\sigma + 1)\lambda - \sigma(\rho - 1) = 0 \ \Rightarrow\ \lambda = \frac{-(\sigma+1) \pm \sqrt{(\sigma+1)^2 + 4\sigma(\rho-1)}}{2}.
```
Board values: $`\lambda = (-11 \pm 34.679)/2 = 11.840`$ and $`-22.840`$, plus $`-2.679`$. A saddle: one direction out, two in.

**At $`C_\pm`$**, use $`\rho - z^* = 1`$ and $`x^* = y^* = c`$ with $`c^2 = \beta(\rho - 1)`$:

```math
\det\begin{pmatrix} \lambda + \sigma & -\sigma & 0 \\ -1 & \lambda + 1 & c \\ -c & -c & \lambda + \beta \end{pmatrix} = (\lambda+\sigma)\left[(\lambda+1)(\lambda+\beta) + c^2\right] + \sigma\left[c^2 - (\lambda + \beta)\right].
```
Multiplying out and using $`c^2 = \beta(\rho-1)`$, the $`\sigma\beta`$ terms cancel and it collapses to

```math
\lambda^3 + (\sigma + \beta + 1)\lambda^2 + \beta(\sigma + \rho)\lambda + 2\sigma\beta(\rho - 1) = 0 .
```
Board values: $`\lambda^3 + 13.679\lambda^2 + 101.91\lambda + 1448.86 = 0`$, with roots

```math
\lambda_r = -13.865, \qquad \lambda_c = 0.0932 \pm 10.222\,i \quad (\text{per time unit}).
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

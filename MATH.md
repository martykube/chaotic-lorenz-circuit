# The answer key: fixed points and eigenvalues from the circuit equations

The point of this board is that its fixed points and their eigenvalues can be **worked out by hand** from its equations, then compared with what a method estimates from the recorded signals. Three steps: find the fixed points, linearise around each one, take eigenvalues.

## 1. The equations

$$\dot x = \sigma(y - x), \qquad \dot y = x(\rho - z) - y, \qquad \dot z = xy - \beta z$$

From the component values (`circuit/design.py`): $\sigma = 10.000$, $\rho = 28.041$, $\beta = 2.679$, and one time unit is $\tau = 750\ \text{k}\Omega \times 47\ \text{nF} = 35.25$ ms. The board's voltages are scaled copies: $X = x/3.054$, $YM = -y/4.591$, $Z = z/7.515$ (volts). Scaling the variables does not change the eigenvalues; only the time unit does.

## 2. Fixed points: set every rate to zero

- $\dot x = 0$ gives $y = x$.
- $\dot z = 0$ with $y = x$ gives $x^2 = \beta z$.
- $\dot y = 0$ with $y = x$ gives $x(\rho - 1 - z) = 0$: either $x = 0$, or $z = \rho - 1$.

So there are three fixed points:

$$O = (0, 0, 0), \qquad C_\pm = \left(\pm\sqrt{\beta(\rho - 1)},\ \pm\sqrt{\beta(\rho - 1)},\ \rho - 1\right).$$

With the board's values, $\sqrt{2.679 \times 27.041} = 8.511$, so $C_\pm = (\pm 8.511, \pm 8.511, 27.041)$. On the board that is $X = \pm 2.787$ V, $YM = \mp 1.854$ V, $Z = 3.598$ V.

## 3. Linearise: the Jacobian

Near a fixed point, small offsets $\boldsymbol\delta$ obey $\dot{\boldsymbol\delta} = J\boldsymbol\delta$, with $J$ the matrix of partial derivatives:

$$J = \begin{pmatrix} -\sigma & \sigma & 0 \\ \rho - z & -1 & -x \\ y & x & -\beta \end{pmatrix}$$

Unlike the jerk board, $J$ depends on where you are: the product terms $xz$ and $xy$ (the two AD633 multipliers) curve the flow. That curvature is what this board is for.

## 4. Eigenvalues

Solutions of $\dot{\boldsymbol\delta} = J\boldsymbol\delta$ go as $e^{\lambda t}$, where $\det(\lambda I - J) = 0$.

**At the origin**, $J$ splits into two pieces: $z$ on its own ($\lambda = -\beta$), and $x, y$ together:

$$\det\begin{pmatrix} \lambda + \sigma & -\sigma \\ -\rho & \lambda + 1 \end{pmatrix} = \lambda^2 + (\sigma + 1)\lambda - \sigma(\rho - 1) = 0 \ \Rightarrow\ \lambda = \frac{-(\sigma+1) \pm \sqrt{(\sigma+1)^2 + 4\sigma(\rho-1)}}{2}.$$

Board values: $\lambda = (-11 \pm 34.679)/2 = 11.840$ and $-22.840$, plus $-2.679$. A saddle: one direction out, two in.

**At $C_\pm$**, use $\rho - z^* = 1$ and $x^* = y^* = c$ with $c^2 = \beta(\rho - 1)$:

$$\det\begin{pmatrix} \lambda + \sigma & -\sigma & 0 \\ -1 & \lambda + 1 & c \\ -c & -c & \lambda + \beta \end{pmatrix} = (\lambda+\sigma)\left[(\lambda+1)(\lambda+\beta) + c^2\right] + \sigma\left[c^2 - (\lambda + \beta)\right].$$

Multiplying out and using $c^2 = \beta(\rho-1)$, the $\sigma\beta$ terms cancel and it collapses to

$$\lambda^3 + (\sigma + \beta + 1)\lambda^2 + \beta(\sigma + \rho)\lambda + 2\sigma\beta(\rho - 1) = 0 .$$

Board values: $\lambda^3 + 13.679\lambda^2 + 101.91\lambda + 1448.86 = 0$, with roots

$$\lambda_r = -13.865, \qquad \lambda_c = 0.0932 \pm 10.222\,i \quad (\text{per time unit}).$$

Check: the roots add to $-13.679$: $-13.865 + 2(0.0932) = -13.679$. ✓

What it means: each of $C_\pm$ is a **saddle focus**. One direction decays fast; in the other two the offset spirals out slowly, growing only $e^{2\pi \cdot 0.0932/10.222} = 1.059\times$ per turn. That small growth rate (0.0932, against a rotation of 10.2) is the number that is hardest to estimate from data and the one the benchmark cares most about. In real time, divide by $\tau$: growth $2.64\ \text{s}^{-1}$, rotation $10.222/(2\pi \cdot 35.25\ \text{ms}) = 46.2$ Hz, decay $-393\ \text{s}^{-1}$.

| Point | Location ($x, y, z$) | Eigenvalues (per time unit) | Per second |
|---|---|---|---|
| $O$ | $(0, 0, 0)$ | 11.840, −22.840, −2.679 | 336, −648, −76 |
| $C_\pm$ | $(\pm 8.511, \pm 8.511, 27.041)$ | −13.865, 0.0932 ± 10.222 i | −393, 2.64 ± 290 i |

## 5. From ideal to real

The multipliers and resistors are not exact: gain errors and offsets add small constant and cross terms to each equation, so the real board's equations are Lorenz plus small corrections. The hold-and-release calibration measures each equation directly (`bench/fit_cal.py` fits $\dot x$ on $1, x, y$; $\dot y$ on $1, x, y, z, xz$; $\dot z$ on $1, x, y, z, xy$). With the offsets, step 2 no longer has a closed form, so it is a small numerical root-find; steps 3 and 4 are the same. Simulated over 24 boards, that gives every eigenvalue within 0.4 % (90th percentile; see `circuit/DESIGN.md`).

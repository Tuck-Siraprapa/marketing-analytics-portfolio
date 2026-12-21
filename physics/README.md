# Physics reasoning and evaluation

Three illustrative grading exercises. The answers in quotation marks are hypothetical. Each criterion earns one point. A correct intermediate result earns credit even if the conclusion is wrong.

## 1. Relativistic cyclotron motion

A particle of rest mass $m$ and nonzero charge $q$ moves perpendicular to a uniform magnetic field $B$ at $v=0.60c$. Ignore radiation. Calculate the Lorentz factor, compare the radius and laboratory period with their classical values at the same speed, and check the low-speed limit.

> The Lorentz factor is 1.25. The radius increases by 25%, but the period stays at the classical value because speed cancels.

### Reference solution

The magnetic force is perpendicular to the velocity. It rotates the momentum without changing its magnitude. The Lorentz factor is

$$\gamma=(1-v^2/c^2)^{-1/2}=1.25.$$

For circular motion the momentum vector rotates at angular speed $v/r$. Equating the magnitude of its time derivative to the magnetic force gives

$$|q|vB=\frac{pv}{r},\qquad r=\frac{p}{|q|B}=\frac{\gamma mv}{|q|B}.$$

The time for one revolution in the laboratory is

$$T=\frac{2\pi r}{v}=\frac{2\pi\gamma m}{|q|B}.$$

Both ratios to the respective classical predictions equal 1.25. For $v\ll c$, $\gamma\to1$, recovering $r=mv/(|q|B)$ and $T=2\pi m/(|q|B)$ to leading order.

**Feedback** — Substitute the corrected radius before cancelling speed. The Lorentz factor still depends on speed.

**Score 2/4** — Credit the Lorentz factor and radius ratio. The period ratio is wrong and the low-speed check is missing.

## 2. Free expansion of a van der Waals gas

One mole expands freely into vacuum from $V$ to $2V$ in a rigid insulated vessel. Assume a single phase, constant heat capacity $C_V$ and $P=RT/(V-b)-a/V^2$. Find the temperature change and check the ideal-gas limit.

> No heat or work crosses the boundary, so the internal energy and temperature both stay constant.

### Reference solution

Since $Q=W=0$, the first law gives $\Delta U=0$. To find the dependence of internal energy on volume, combine $dU=T\,dS-P\,dV$ with the Maxwell relation $(\partial S/\partial V)_T=(\partial P/\partial T)_V$.

$$dU=C_V\,dT+\left[T\left(\frac{\partial P}{\partial T}\right)_V-P\right]dV.$$

The equation of state gives $(\partial P/\partial T)_V=R/(V-b)$. The bracket simplifies to $a/V^2$. Because internal energy is a state function, integrate between the equilibrium endpoints without assuming that the actual expansion is reversible.

$$0=C_V\Delta T+\int_V^{2V}\frac{a}{x^2}\,dx=C_V\Delta T+\frac{a}{2V}.$$

Thus $\Delta T=-a/(2VC_V)$. For positive $a$ the gas cools. In the ideal-gas limit $a,b\to0$, the temperature change vanishes.

**Feedback** — Retain the energy balance. Check how internal energy depends on volume before concluding that temperature is constant.

**Score 1/4** — Credit energy conservation. The volume dependence of internal energy, temperature change and ideal-gas check are missing or incorrect.

## 3. Rolling without slipping

A uniform solid sphere starts from rest and rolls without slipping down a fixed incline through vertical height $h$. Ignore dissipative losses. Find its final speed.

> Energy is conserved, so the speed is $\sqrt{2gh}$.

### Reference solution

Static friction does no work because the instantaneous point of contact is at rest. Both translation and rotation contribute to kinetic energy. With $I=2mR^2/5$ and $\omega=v/R$,

$$mgh=\frac12 mv^2+\frac12 I\omega^2=\frac7{10}mv^2.$$

Therefore $v=\sqrt{10gh/7}$. This is below the speed of a frictionless sliding object starting from the same height.

**Feedback** — Keep the conservation law and include the rotational kinetic energy. Use the rolling constraint to eliminate angular speed.

**Score 1/3** — Credit conservation of energy. The rotational term and final speed are incorrect.

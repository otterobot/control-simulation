# DC Motor Parameter Identification — N20 Gearmotor

This folder contains experimentally obtained parameters for an N20 DC gearmotor with encoder and a 20:1 gearbox.

The goal was to stop guessing motor parameters and build a first model from real measurements.

The measurements were done in several stages:

1. resistance measurement
2. inductance measurement
3. startup current observation with oscilloscope
4. coast-down / back-EMF measurement
5. speed measurement with encoder and STM32 NUCLEO-G474RE
6. static operating point measurements at several voltages
7. step response measurement through a motor driver

---

## Motor under test

- **Motor type:** N20 brushed DC gearmotor
- **Nominal voltage:** 6 V
- **Gear ratio:** 20:1
- **Encoder:** quadrature encoder
- **Controller board:** STM32 NUCLEO-G474RE

For the main model I used **Motor 2**, because most oscilloscope and dynamic measurements were taken on this one.

---

## Final parameter set used for the first model

### Electrical parameters

**Armature resistance**

$$
R = 3.9\ \Omega
$$

**Armature inductance**

$$
L = 3.107\ \text{mH}
$$

**Electrical time constant**

$$
\tau_e = \frac{L}{R} = \frac{3.107 \cdot 10^{-3}}{3.9} \approx 0.797\ \text{ms}
$$

**Back-EMF constant**

$$
K_e \approx 0.00661\ \mathrm{V\,s/rad}
$$

**Torque constant**

In SI units:

$$
K_t \approx K_e \approx 0.00661\ \mathrm{N\,m/A}
$$

### Mechanical / dynamic estimate

**Effective coast-down time constant**

Approximate value from the free coast-down measurement:

$$
\tau_{\text{coast}} \approx 132\ \text{ms}
$$

This is an effective parameter, not a full identification of $J$ and $b$.

---

# 1. Resistance measurement

Resistance was measured between `M+` and `M-` in different rotor positions.

For **Motor 2**, the value changed depending on rotor position, which is expected for a brushed DC motor because the current path depends on the commutator and brush contact.

Repeated measurements for Motor 2 clustered mostly around **3.7–4.0 Ω**, with some higher values.
For the first model I used:

$$
R = 3.9\ \Omega
$$

For comparison, Motor 1 was much more consistent.

## Resistance measurement plot

![Repeated resistance measurements](../../docs/summary_resistance_measurements.png)

---

# 2. Inductance measurement

Inductance was measured using an **Escort ELC-132A LCR meter**.

Settings used:

- mode: **L**
- test frequency: **1 kHz**
- motor fully disconnected from the rest of the circuit

Average value for **Motor 2**:

$$
L = 3.107\ \text{mH}
$$

This was used as the armature inductance in the first model.

---

# 3. Electrical time constant

Using the measured $R$ and $L$:

$$
\tau_e = \frac{L}{R}
$$

$$
\tau_e = \frac{3.107\cdot10^{-3}}{3.9} \approx 0.000797\ \text{s}
$$

$$
\boxed{\tau_e \approx 0.797\ \text{ms}}
$$

This means the electrical dynamics of the motor are much faster than the mechanical ones.

---

# 4. Startup measurement with oscilloscope

I measured startup current and voltage directly on the motor.

- **CH1**: motor current
- **CH2**: voltage at motor terminals

This was useful to estimate startup behavior and confirm the order of magnitude of the stall / startup current.

## Startup current

![Motor startup current](../../docs/summary_startup_current.png)

## Startup voltage

![Motor startup voltage](../../docs/summary_startup_voltage.png)

### Observation

The lab power supply did not create an ideal fast voltage step.
Because of that, this measurement is useful for understanding startup behavior, but not ideal for accurate identification of $L$ from current rise.

Measured startup current peak was approximately:

$$
I_{\text{start,peak}} \approx 0.78\ \text{A}
$$

---

# 5. Coast-down and back-EMF measurement

Two shutdown methods were compared:

1. **Power supply output OFF**
2. **Manual disconnect of the motor from the supply**

The second method is much more useful for observing the motor’s own back-EMF during free rotation.

## Comparison of both methods

![Disconnect comparison](../../docs/summary_disconnect_comparison.png)

After manual disconnection:

- current quickly drops to zero
- voltage remains on the motor terminals for some time
- this voltage is interpreted as **back-EMF**
- back-EMF is approximately proportional to speed

$$
E(t) \approx K_e \omega(t)
$$

## Coast-down voltage

![Coast-down back-EMF](../../docs/summary_coastdown_voltage.png)

Assuming an approximately exponential decay:

$$
U(t) = U_0 e^{-t/\tau_{\text{coast}}}
$$

I obtained an approximate effective coast-down time constant:

$$
\boxed{\tau_{\text{coast}} \approx 132\ \text{ms}}
$$

This value is useful as a first dynamic estimate, but it is **not yet** a separate identification of moment of inertia $J$ and viscous friction $b$.

---

# 6. Encoder measurement with STM32 NUCLEO-G474RE

The encoder was connected to **TIM2** on the STM32 board.

## Encoder assumptions

- encoder: **7 pulses per revolution** on motor shaft
- quadrature decoding: **x4**
- gearbox ratio: **20:1**

So the output shaft count per revolution is:

$$
CPR = 7 \cdot 4 \cdot 20 = 560
$$

Output shaft speed was calculated as:

$$
RPM_{\text{out}} = \frac{\Delta N \cdot 60}{560 \cdot \Delta t}
$$

Motor shaft speed:

$$
\omega_m = 20 \cdot RPM_{\text{out}} \cdot \frac{2\pi}{60}
$$

---

# 7. Static measurements: voltage, current, speed

The motor was run without external load and measurements were taken at several operating points.

## Measured data for Motor 2

| Voltage at motor [V] | Current [A] | Output speed [RPM] |
|---:|---:|---:|
| 2.118 | 0.11 | 123.27 |
| 3.072 | 0.13 | 186.72 |
| 4.120 | 0.14 | 256.41 |
| 5.051 | 0.15 | 320.39 |
| 6.028 | 0.16 | 389.56 |

---

# 8. Calculating the back-EMF constant $K_e$

For steady-state operation, I used:

$$
U = IR + K_e \omega_m
$$

So:

$$
K_e = \frac{U - IR}{\omega_m}
$$

### Example for 2.118 V

Measured:

- $U = 2.118\ \text{V}$
- $I = 0.11\ \text{A}$
- $R = 3.9\ \Omega$
- $RPM_{\text{out}} = 123.27$

Back-EMF:

$$
E = U - IR = 2.118 - 0.11 \cdot 3.9 = 1.689\ \text{V}
$$

Motor shaft speed:

$$
\omega_m = 123.27 \cdot 20 \cdot \frac{2\pi}{60} \approx 258.18\ \text{rad/s}
$$

Then:

$$
K_e = \frac{1.689}{258.18} \approx 0.00654\ \mathrm{V\,s/rad}
$$

The same method was used for all operating points.

## Calculated $K_e$ values

| Voltage [V] | Current [A] | Output speed [RPM] | $K_e$ [V·s/rad] |
|---:|---:|---:|---:|
| 2.118 | 0.11 | 123.27 | 0.00654 |
| 3.072 | 0.13 | 186.72 | 0.00656 |
| 4.120 | 0.14 | 256.41 | 0.00666 |
| 5.051 | 0.15 | 320.39 | 0.00666 |
| 6.028 | 0.16 | 389.56 | 0.00662 |

Average value used for the model:

$$
\boxed{K_e \approx 0.00661\ \mathrm{V\,s/rad}}
$$

Since SI units are used:

$$
\boxed{K_t \approx K_e \approx 0.00661\ \mathrm{N\,m/A}}
$$

---

# 9. Step response with motor driver

To measure dynamic behavior more cleanly, the motor was driven through a driver and speed was logged through the encoder.

For one representative step-response measurement:

- power supply setting: **4.8 V**
- measured voltage at motor terminals: **4.697 V**
- steady-state current: **0.15 A**
- steady-state speed: **about 284 RPM**

This was slightly lower than the direct power-supply measurement at a similar voltage, but most of the difference can be explained by the lower actual voltage at the motor.

The driver voltage drop in this case was:

$$
4.800 - 4.697 = 0.103\ \text{V}
$$

---

# 10. Notes and limitations

This is a **first experimental model**, not a perfect full identification.

Some important limitations:

- resistance changes with rotor position
- low-cost brushed motors have brush / commutator effects
- gearbox friction is not purely viscous
- coast-down is not perfectly exponential
- the lab power supply does not create an ideal voltage step
- precise identification of $J$, $b$, and Coulomb friction still requires model fitting

So this README documents a **practical first-pass identification**, which is already good enough to start simulation and controller development.

## Mechanical Parameter Identification (Preliminary)

After measuring the electrical parameters, I started identifying the mechanical parameters of Motor 2:

- **J** — Moment of inertia
- **b** — Viscous friction coefficient
- **Tc** — Coulomb friction torque

For this, I recorded the motor's speed during startup and free coast-down using the STM32 encoder interface. The motor was powered through a DRV8876 driver.

### Step response measurement

The experiment consisted of three phases:

1. Motor OFF for 200 ms.
2. Motor ON for 1200 ms.
3. Motor OFF (Coast mode) for 1000 ms.

Encoder counts were recorded every 5 ms. Since the speed resolution at this sampling interval is relatively low, the data was smoothed for visualization.

**Measured operating conditions:**

| Parameter | Value |
|---|---:|
| Power supply voltage | 4.800 V |
| Measured motor voltage | 4.697 V |
| Steady-state current | 0.15 A |
| Steady-state speed | ≈ 284 RPM |
| Gear ratio | 20:1 |

![Measured step response and model comparison](../../docs/motor2_identification.png)

The motor reached approximately 284 RPM after around 500–600 ms. After switching the driver to Coast mode at 1200 ms, it stopped within approximately 400 ms.

### Coast-down model

I first fitted the coast-down data using a model with viscous and Coulomb friction:

$$
J\frac{d\omega}{dt}=-b\omega-T_c
$$

For positive rotational speed, this can be rewritten as:

$$
\frac{d\omega}{dt}=-\alpha\omega-\beta
$$

where:

$$
\alpha=\frac{b}{J},\qquad \beta=\frac{T_c}{J}
$$

The fitted values were:

| Parameter | Fitted value |
|---|---:|
| α = b/J | ≈ 2.55 s⁻¹ |
| β = Tc/J | ≈ 849 rad/s² |

![Coast-down model fit](../../docs/motor2_coast_fit.png)

The fitted model reproduced the coast-down encoder counts very closely, with an RMS error of approximately 0.31 counts.

### Preliminary mechanical parameters

Using the measured steady-state current, speed, and the previously estimated torque constant, I calculated the following preliminary parameters.

At steady state, the motor torque balances the friction torque:

$$
K_t I_{\mathrm{ss}}=b\omega_{\mathrm{ss}}+T_c
$$

Substituting the fitted ratios gives:

$$
J=\frac{K_t I_{\mathrm{ss}}}{\alpha\omega_{\mathrm{ss}}+\beta}
$$

The remaining parameters can then be calculated as:

$$
b=\alpha J
$$

$$
T_c=\beta J
$$

The resulting estimates are:

| Parameter | Estimate | Unit |
|---|---:|---|
| J | 4.20 × 10⁻⁷ | kg·m² |
| b | 1.07 × 10⁻⁶ | N·m·s/rad |
| Tc | 3.56 × 10⁻⁴ | N·m |

These values are referred to the motor shaft before the gearbox.

They are **model-dependent estimates**, not independently measured physical parameters. The calculation assumes that the measured steady-state supply current approximates the motor winding current and that the same friction model applies during powered operation and free coast-down.

### Comparing the model with the real motor

The coast-down model fits the measured data well. However, using these parameters in the complete DC motor model produces a much faster startup than observed experimentally.

At approximately 250 ms:

| | Speed |
|---|---:|
| Measured motor | ≈ 180 RPM |
| Simulated motor | ≈ 296 RPM |

This suggests that the current model does not fully describe the startup behavior.

Possible explanations include motor driver current limiting, non-ideal voltage rise, or mechanical effects not included in the model. The available measurements do not yet distinguish between these possibilities.

### Next steps

The next experiment will measure motor terminal voltage and winding current during startup, especially during the first 500 ms.

This should help separate the electrical behavior of the motor and driver from the mechanical dynamics, allowing a more reliable estimation of J, b, and Tc.

Until then, the mechanical parameters remain preliminary and should not be treated as validated model parameters.
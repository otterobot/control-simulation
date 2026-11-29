
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib
matplotlib.use("TkAgg")

import matplotlib.pyplot as plt

import yaml

with open("../parameters/real_motor.yaml", "r") as file:
    motor_params = yaml.safe_load(file)

with open("../experiments/step_response.yaml", "r") as file:
    experiment_params = yaml.safe_load(file)

# Motor parameters (illustrative values)
R = motor_params["R"]        # Armature resistance [Ohm]
L = motor_params["L"]      # Armature inductance [H]
Ke = motor_params["Ke"]      # Back EMF constant [V*s/rad]
Kt = motor_params["Kt"]      # Torque constant [N*m/A]
J = motor_params["J"]     # Moment of inertia [kg*m^2]
b = motor_params["b"]    # Viscous friction coefficient [N*m*s/rad]
Tc = motor_params["Tc"]  # Coulomb friction [N*m]
gear_ratio = motor_params["gear_ratio"]  # Gear ratio
Ts = Tc  # Static friction torque, not measured for now

# Input parameters
V = experiment_params["input"]["voltage"]       # Applied voltage [V]
T_load = experiment_params["input"]["load_torque"]  # Load torque [N*m]

def breakaway_event(t, x):
    current = x[0]
    T_applied = Kt * current - T_load

    return abs(T_applied) - Ts

def stop_event(t, x, direction):
    return direction*x[1]

def motor_dynamics_STICK(t, x):
    current, omega = x

    # Electrical dynamics
    dI_dt = (V - R * current) / L

    # Mechanical dynamics
    domega_dt = 0.0

    return [dI_dt, domega_dt]

def motor_dynamics_SLIP(t, x, direction):
    current, omega = x

    # Electrical dynamics
    dI_dt = (V - R * current - Ke * omega) / L

    # Mechanical dynamics
    domega_dt = (Kt * current - b * omega - T_load - Tc*direction) / J

    return [dI_dt, domega_dt]

def motor_dynamics_COAST(t, x, direction):
    current, omega = x

    dI_dt = 0
    domega_dt = (-b * omega - T_load - Tc*direction) / J

    return [dI_dt, domega_dt]

stop_event.terminal = True

breakaway_event.terminal = True
breakaway_event.direction = 1

# Initial conditions
x0 = [0.0, 0.0]  # [Current, Angular velocity]

# Simulation settings
t_start = 0.0
t_end = experiment_params["simulation"]["duration"]

t_eval = np.linspace(t_start, t_end, experiment_params["simulation"]["samples"])

solution_stick = solve_ivp(
    motor_dynamics_STICK,
    (t_start, t_end),
    x0,
    method="RK45",
    rtol=1e-7,
    atol=1e-9,
    events=breakaway_event
)

if not solution_stick.success:
    raise RuntimeError(solution_stick.message)

t_breakaway = solution_stick.t_events[0][0]
x_breakaway = solution_stick.y_events[0][0]

T_applied = Kt * x_breakaway[0] - T_load
direction = np.sign(T_applied)

solution_slip = solve_ivp(
    motor_dynamics_SLIP,
    (t_breakaway, 1.2),
    x_breakaway,
    args=(direction,),
    method="RK45",
    rtol=1e-7,
    atol=1e-9
)

if not solution_slip.success:
    raise RuntimeError(solution_slip.message)

x0_coast = [0.0, solution_slip.y[1, -1]]

solution_coast = solve_ivp(
    motor_dynamics_COAST,
    (1.2, 2.2),
    x0_coast,
    args=(direction,),
    events=stop_event,
    method="RK45",
    rtol=1e-7,
    atol=1e-9
)

print("Coast event times:", solution_coast.t_events[0])
print("Coast event states:", solution_coast.y_events[0])

print("Direction:", direction)
print("Final current:", solution_slip.y[0, -1])
print("Final omega:", solution_slip.y[1, -1])

print("Event times:", solution_stick.t_events[0])
print("Event states:", solution_stick.y_events[0])

# Get stop time
t_stop = solution_coast.t_events[0][0]

# Time points after motor stops
t_stick_end = np.linspace(t_stop, t_end, 100)

# Combine time arrays
time = np.concatenate((
    solution_stick.t,
    solution_slip.t[1:],
    solution_coast.t[1:],
    t_stick_end[1:]
))

# Combine angular velocity arrays
omega = np.concatenate((
    solution_stick.y[1],
    solution_slip.y[1, 1:],
    solution_coast.y[1, 1:],
    np.zeros(len(t_stick_end) - 1)
))

# Convert motor shaft speed to gearbox output RPM
gear_ratio = 20

rpm = omega * 60 / (2 * np.pi * gear_ratio)

# Plot
plt.figure(figsize=(10, 5))
plt.plot(time, rpm, label="Simulated motor speed")

plt.axvline(1.2, color="gray", linestyle="--",
            label="Motor OFF")

plt.xlabel("Time [s]")
plt.ylabel("Output Shaft Speed [RPM]")
plt.title("DC Motor - Step Response with Coulomb Friction")
plt.grid(True)
plt.legend()

plt.tight_layout()
plt.savefig("motor_response_hybrid.png", dpi=150)
plt.show()

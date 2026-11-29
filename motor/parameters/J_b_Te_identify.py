#!/usr/bin/env python3
"""Identify reduced motor+gearbox friction from N20 encoder coast-down.

Usage:
    python identify_n20.py "Eingefügter Text(1).txt"

Dependencies: numpy, scipy, pandas, matplotlib, pyyaml (optional)

All J, b, Tc are referred to the *motor shaft* (gear ratio 20:1).
Absolute coefficients assume motor current equals 0.15 A in steady state,
and identical friction during powered running and coast-down.
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt

R = 3.9
L = 0.003107
KE = KT = 0.00661
GEAR = 20.0
CPR = 560.0
U_MEASURED = 4.697
I_SS = 0.15  # PSU current, approximately the motor current in steady state
ON_S = 1.2
RAD_PER_OUTPUT_RPM = GEAR * 2 * np.pi / 60


def coast_velocity_counts(t_s, rpm0, alpha, crpm):
    """Coast speed in output RPM and cumulative encoder counts.

    drpm/dt = -alpha*rpm - crpm, stopped at rpm=0.
    """
    t_s = np.asarray(t_s, dtype=float)
    if alpha < 1e-8:
        stop = rpm0 / crpm
        tt = np.clip(t_s, 0, stop)
        v = np.maximum(rpm0 - crpm*t_s, 0)
        revolutions_rpm_seconds = rpm0*tt - 0.5*crpm*tt**2
    else:
        stop = np.log1p(alpha*rpm0/crpm)/alpha
        tt = np.clip(t_s, 0, stop)
        v = np.maximum((rpm0+crpm/alpha)*np.exp(-alpha*t_s)-crpm/alpha, 0)
        revolutions_rpm_seconds = (rpm0+crpm/alpha)*(-np.expm1(-alpha*tt))/alpha - crpm*tt/alpha
    return v, revolutions_rpm_seconds*CPR/60, stop


def main(csv):
    csv = Path(csv)
    df = pd.read_csv(csv)
    t = df.time_ms.to_numpy(dtype=float) / 1000.0
    count = df['count'].to_numpy(dtype=float)
    use = (t >= ON_S) & (t <= 1.60)
    ts = t[use]-ON_S
    ns = count[use]
    n0 = ns[0]

    def error(p):
        rpm, add, _ = coast_velocity_counts(ts, *p)
        return n0 + add - ns
    solution = least_squares(error, x0=[284, 2.0, 550], bounds=([250, 0, 0.01],[330, 30, 4000]), xtol=1e-12, ftol=1e-12)
    rpm0, alpha, crpm = solution.x
    beta = crpm*RAD_PER_OUTPUT_RPM

    # Least-squares average steady RPM from encoder counts, no 5ms quantization.
    plateau = (t >= 0.8) & (t <= 1.195)
    slope_counts_sec = np.polyfit(t[plateau], count[plateau], 1)[0]
    rpm_ss = slope_counts_sec * 60/CPR
    w_ss = rpm_ss * RAD_PER_OUTPUT_RPM
    J = KT*I_SS/(alpha*w_ss+beta)
    b = alpha*J
    Tc = beta*J
    U_eff = R*I_SS+KE*w_ss

    def dynamics(tt, state, voltage):
        i, w = state
        di=(voltage-R*i-KE*w)/L
        # Motion assumed in positive direction, stick at zero
        torque=KT*i-b*w-Tc
        dw=torque/J if (w>0 or torque>0) else 0.0
        return [di, dw]

    initial=[0.0, 0.0]
    def run_model(voltage):
        driven=solve_ivp(lambda tt,s:dynamics(tt,s,voltage),(0,ON_S),initial,rtol=1e-8,atol=1e-10,dense_output=True,max_step=0.001)
        # Coast separately: no electrical braking, mechanical fit analytic.
        # Starting from powered model's terminal speed.
        ws=driven.y[1,-1]
        out=np.zeros_like(t)
        tp=(t>=0)&(t<ON_S)
        out[tp]=driven.sol(t[tp])[1]/RAD_PER_OUTPUT_RPM
        tc=(t>=ON_S)
        out[tc]=coast_velocity_counts(t[tc]-ON_S,ws/RAD_PER_OUTPUT_RPM,alpha,crpm)[0]
        return out

    model_measured=run_model(U_MEASURED)
    model_calibrated=run_model(U_eff)
    # Smoothed encoder rate: centered rolling difference over 30ms
    window=6
    speed = np.full_like(t,np.nan)
    speed[window:-window] = (count[2*window:] - count[:-2*window]) / (t[2*window:] - t[:-2*window]) * 60/CPR
    # Plot fit and model check
    fig, (ax1,ax2)=plt.subplots(2,1,figsize=(10,8),constrained_layout=True)
    ax1.plot(t,speed,label='Measured RPM (60 ms count window)',linewidth=2)
    ax1.plot(t,model_measured,'--',label='Model with 4.697 V (measured)',linewidth=1.5)
    ax1.plot(t,model_calibrated,':',label=f'Model with {U_eff:.3f} V (calibrated steady state)',linewidth=1.8)
    ax1.axvline(0,color='grey',ls=':',linewidth=1)
    ax1.axvline(ON_S,color='grey',ls=':',linewidth=1)
    ax1.set(xlim=(-0.05,1.75),ylim=(-5,None),xlabel='Time relative to motor ON (s)',ylabel='Output shaft speed (RPM)',title='Motor 2: measured step response versus simple DC motor model')
    ax1.legend(fontsize=8);ax1.grid(alpha=.25)

    tco=np.linspace(0,.5,400)
    vco,nco,stop=coast_velocity_counts(tco,rpm0,alpha,crpm)
    ax2.plot(t[use]-ON_S,ns-n0,'o',ms=3,label='Encoder count measured')
    ax2.plot(tco,nco,'-',label='Coulomb + viscous friction fit')
    ax2.set(xlim=(0,.5),xlabel='Time since Coast (s)',ylabel='Encoder counts since Coast',title=f'Coast-down fit (RMSE {np.sqrt(np.mean(solution.fun**2)):.2f} counts)')
    ax2.legend();ax2.grid(alpha=.25)
    plotpath=csv.with_name('motor2_identification.png'); fig.savefig(plotpath,dpi=170)
    plt.close(fig)

    plt.figure(figsize=(9,4.7))
    coast=(t>=ON_S)&(t<=1.7)
    plt.plot(t[coast]-ON_S,speed[coast],'o',ms=3,alpha=.7,label='Measured (60 ms count window)')
    plt.plot(tco,vco,'-',lw=2,label='Coast-down model')
    plt.xlabel('Time since disabling bridge (s)'); plt.ylabel('Output RPM');plt.title('Motor 2: coast-down speed');plt.grid(alpha=.25);plt.legend()
    plt.tight_layout();plt.savefig(csv.with_name('motor2_coast_fit.png'),dpi=170);plt.close()

    print(f'Coast fit alpha=b/J: {alpha:.6f} 1/s')
    print(f'Coast fit beta=Tc/J: {beta:.3f} rad/s^2')
    print(f'Start of coast speed: {rpm0:.2f} RPM')
    print(f'Coast fit RMSE: {np.sqrt(np.mean(solution.fun**2)):.3f} encoder counts')
    print(f'Model stop after coast: {stop:.3f} s')
    print(f'Steady speed (linear fit 0.8-1.195s): {rpm_ss:.2f} RPM')
    print(f'Assumed steady motor current: {I_SS:.3f} A')
    print(f'Preliminary J: {J:.5g} kg m^2')
    print(f'Preliminary b: {b:.5g} N m s/rad')
    print(f'Preliminary Tc: {Tc:.5g} N m')
    print(f'Effective U from I_ss, Ke, RPM: {U_eff:.4f} V; measured U: {U_MEASURED:.3f} V')
    print(f'Model at t=0.25s (measured U): {np.interp(.25,t,model_measured):.1f} RPM; measured: {np.interp(.25,t,speed):.1f} RPM')
    print('WARNING: powered acceleration is not reproduced; J, b, Tc are NOT independently validated.')
    txt = f'''# N20 Motor 2 - provisional mechanical parameters
# Source: step response CSV, coast segment 1.2 - 1.6 seconds
# Absolute values conditional on 0.15 A == motor armature current at steady state
# and on identical friction under drive and during Coast
# This model does NOT reproduce observed acceleration; not a validated mechanical identification.
name: "N20 Motor 2 (preliminary)"
R: {R:.6g}            # Ohm
L: {L:.6g}       # H
Ke: {KE:.6g}       # V*s/rad, motor shaft
Kt: {KT:.6g}       # N*m/A, motor shaft
J: {J:.8g}      # kg*m^2, provisional equivalent at motor shaft
b: {b:.8g}      # N*m*s/rad, provisional
Tc: {Tc:.8g}     # N*m, Coulomb friction; REQUIRES code/model extension
gear_ratio: {int(GEAR)}
encoder_cpr_output: {int(CPR)}
'''
    yamlpath=csv.with_name('motor2_preliminary.yaml')
    yamlpath.write_text(txt,encoding='utf-8')
    print('Saved:',plotpath, yamlpath)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('csv',help='CSV file with time_ms,count,delta,dt_ms,motor_on,rpm columns')
    main(parser.parse_args().csv)

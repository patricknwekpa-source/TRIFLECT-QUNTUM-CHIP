#!/usr/bin/env python3
"""TRIFLECT v7 reproducible first-order simulation checks.

Models: normal-incidence lossless DBR transfer matrix; scalar effective-index
slab waveguide approximation; and transparent link-budget arithmetic.
Not a 3-D Maxwell solver, vector eigenmode solver, cavity-QED model, or measured data.
"""
from __future__ import annotations
import csv, json, math, argparse
from pathlib import Path
import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import eigsh
import matplotlib.pyplot as plt

_parser = argparse.ArgumentParser(description='Run TRIFLECT v7 first-order component simulations')
_parser.add_argument('--output-dir', default=str(Path(__file__).resolve().parents[1] / 'results' / 'v7_first_order'))
OUT = Path(_parser.parse_args().output_dir).resolve()
OUT.mkdir(parents=True, exist_ok=True)

# Input values transcribed from TRIFLECT v6, not independently measured values.
LAMBDA0_NM = 619.0
N_DIA = 2.41
N_SIO2 = 1.457
N_TA2O5 = 2.12
N_SI3N4 = 2.04
D_SIO2_NM = LAMBDA0_NM/(4*N_SIO2)
D_TA2O5_NM = LAMBDA0_NM/(4*N_TA2O5)
N_PAIRS = 12


def dbR(lam_nm: float, thickness_scale: float = 1.0) -> float:
    """Normal-incidence reflectance; incident medium diamond, exit medium silica."""
    ns = [N_SIO2, N_TA2O5] * N_PAIRS  # first layer adjacent to diamond is SiO2
    ds = [D_SIO2_NM, D_TA2O5_NM] * N_PAIRS
    M = np.eye(2, dtype=complex)
    for n, d in zip(ns, ds):
        delta = 2*np.pi*n*d*thickness_scale/lam_nm
        layer = np.array([[np.cos(delta), 1j*np.sin(delta)/n],
                          [1j*n*np.sin(delta), np.cos(delta)]], dtype=complex)
        M = M @ layer
    Y0, Ys = N_DIA, N_SIO2
    B = M[0,0] + M[0,1]*Ys
    C = M[1,0] + M[1,1]*Ys
    r = (Y0*B-C)/(Y0*B+C)
    return float(abs(r)**2)

wavelengths = np.linspace(500, 750, 1001)
R = np.array([dbR(float(w)) for w in wavelengths])
R619 = dbR(619)
# Reflectance bands that contain central design wavelength.
def contiguous_band(threshold: float):
    idx = np.where(R >= threshold)[0]
    center_idx = int(np.argmin(np.abs(wavelengths-LAMBDA0_NM)))
    if center_idx not in idx:
        return None
    lo = center_idx
    hi = center_idx
    while lo-1 in idx: lo -= 1
    while hi+1 in idx: hi += 1
    return (float(wavelengths[lo]), float(wavelengths[hi]))

thickness_rows=[]
for eps in [-0.05,-0.02,-0.01,0,0.01,0.02,0.05]:
    thickness_rows.append({'uniform_thickness_error_pct':eps*100,
                           'reflectance_at_619_pct':100*dbR(619,1+eps)})

# Wavelength and thickness error plots.
plt.figure(figsize=(8.0,4.6))
plt.plot(wavelengths, 100*R, linewidth=2)
plt.axvline(619, linestyle='--', linewidth=1, label='SnV design wavelength 619 nm')
plt.axhline(99, linestyle=':', linewidth=1, label='99% reference')
plt.axhline(99.9, linestyle='-.', linewidth=1, label='99.9% reference')
plt.xlabel('Wavelength (nm)'); plt.ylabel('Reflectance (%)')
plt.title('TRIFLECT v7: 12-pair SiO2/Ta2O5 DBR (first-order TMM)')
plt.ylim(0,100.2); plt.grid(alpha=.22); plt.legend(fontsize=8); plt.tight_layout()
plt.savefig(OUT/'dbr_spectrum.png', dpi=220); plt.savefig(OUT/'dbr_spectrum.svg', format='svg'); plt.close()

plt.figure(figsize=(7.2,4.3))
plt.plot([x['uniform_thickness_error_pct'] for x in thickness_rows],
         [x['reflectance_at_619_pct'] for x in thickness_rows], marker='o')
plt.xlabel('Uniform layer-thickness error (%)'); plt.ylabel('Reflectance at 619 nm (%)')
plt.title('DBR sensitivity to common thickness scale error')
plt.grid(alpha=.25); plt.tight_layout()
plt.savefig(OUT/'dbr_thickness_sensitivity.png', dpi=220); plt.savefig(OUT/'dbr_thickness_sensitivity.svg', format='svg'); plt.close()

# Scalar 1-D finite-difference slab eigenproblem, repeated as an effective-index method.
def slab_modes(core_n: float, clad_n: float, core_width_nm: float,
               wavelength_nm: float=619.0, domain_um: float=4.0, points: int=1600):
    """Return bound scalar TE slab effective indices; simplified EIM building block."""
    k0 = 2*np.pi/(wavelength_nm*1e-9)
    x = np.linspace(-domain_um*0.5e-6, domain_um*0.5e-6, points)
    dx=x[1]-x[0]
    n=np.full(points, clad_n, dtype=float)
    n[np.abs(x) <= core_width_nm*0.5e-9]=core_n
    main=k0*k0*n*n - 2/(dx*dx)
    off=np.full(points-1,1/(dx*dx))
    A=diags([off,main,off],[-1,0,1],format='csc')
    vals=eigsh(A,k=8,which='LA',return_eigenvectors=False,tol=1e-9)
    vals=np.sort(vals)[::-1]
    neffs=np.sqrt(np.maximum(vals,0))/k0
    return [float(v) for v in neffs if v>clad_n+1e-6]

# Vertical slab: finite 120-nm Si3N4 thickness in silica.
vertical = slab_modes(N_SI3N4,N_SIO2,120.0,points=1800)
if not vertical:
    raise RuntimeError('No bound vertical slab mode found with stated model inputs')
vertical_fundamental=vertical[0]

# Lateral EIM: the vertical effective index is the effective lateral core index.
def lateral_modes(width_nm: float):
    return slab_modes(vertical_fundamental,N_SIO2,width_nm,points=1600)

widths=np.arange(200,501,10)
width_rows=[]
for width in widths:
    modes=lateral_modes(float(width))
    width_rows.append({'waveguide_width_nm':int(width),
                       'lateral_bound_mode_count_scalar_eim':len(modes),
                       'fundamental_effective_index':modes[0] if modes else None,
                       'higher_order_mode_neff':modes[1] if len(modes)>1 else None})
chosen=lateral_modes(300.0)
waveguide_summary={
    'wavelength_nm':619.0,
    'si3n4_core_index_input':N_SI3N4,
    'silica_cladding_index_input':N_SIO2,
    'core_height_nm':120.0,
    'core_width_nm':300.0,
    'vertical_scalar_slab_bound_modes':vertical,
    'vertical_fundamental_neff':vertical_fundamental,
    'lateral_scalar_eim_bound_modes_at_300nm':chosen,
    'lateral_mode_count_at_300nm':len(chosen),
    'model_label':'scalar TE slab + effective-index approximation; not full-vector 2D/3D Maxwell'
}
plt.figure(figsize=(7.6,4.4))
plt.plot(widths,[r['fundamental_effective_index'] for r in width_rows],label='fundamental')
second=[r['higher_order_mode_neff'] for r in width_rows]
plt.plot(widths,[np.nan if x is None else x for x in second],label='first higher-order mode')
plt.axvline(300,linestyle='--',linewidth=1,label='v6 selected width: 300 nm')
plt.axhline(N_SIO2,linestyle=':',linewidth=1,label='silica cladding index')
plt.xlabel('Si3N4 core width (nm)'); plt.ylabel('Effective index')
plt.title('TRIFLECT v7: lateral effective-index sweep at 619 nm')
plt.grid(alpha=.22); plt.legend(fontsize=8); plt.tight_layout()
plt.savefig(OUT/'waveguide_eim_width_sweep.png',dpi=220); plt.savefig(OUT/'waveguide_eim_width_sweep.svg',format='svg'); plt.close()

# Link budget: audit v6 multiplication and derive an internal-consistency alternative.
# It is a product-only detection probability, not entanglement success or fidelity.
base = {
    'emission_collection':0.50,
    'source_to_waveguide_transfer':0.70,
    'waveguide_transmission_3dB':10**(-3.0/10.0),
    'receiver_return_or_port_coupling':0.60,
    'routing_to_detector':0.90,
    'detector_efficiency':0.80,
}
optionA_product=float(np.prod(list(base.values())))
per_node_optionB=float(np.prod([base['emission_collection'],base['source_to_waveguide_transfer'],base['waveguide_transmission_3dB'],base['routing_to_detector'],base['detector_efficiency']]))
optionB_product=0.5*per_node_optionB**2
scenario_rows=[]
for loss_db in [1.0,1.5,3.0,4.5,6.0]:
    tx=10**(-loss_db/10)
    p=base['emission_collection']*base['source_to_waveguide_transfer']*tx*base['receiver_return_or_port_coupling']*base['routing_to_detector']*base['detector_efficiency']
    scenario_rows.append({'waveguide_path_loss_db':loss_db,'product_only_optionA_probability_pct':100*p,
                          'caveat':'all other v6 assumptions held fixed; not physical entanglement fidelity'})

# Summary machine-readable results
summary={
 'document_version':'TRIFLECT v7 - computational design update',
 'simulation_inputs_are_from_v6_not_measured':True,
 'dbr':{
  'pairs':N_PAIRS,'incident_index_diamond':N_DIA,'exit_index_silica':N_SIO2,
  'layer_order_from_diamond':['SiO2','Ta2O5']*N_PAIRS,
  'refractive_indices_assumed':{'SiO2':N_SIO2,'Ta2O5':N_TA2O5},
  'quarter_wave_thickness_nm':{'SiO2':D_SIO2_NM,'Ta2O5':D_TA2O5_NM},
  'reflectance_at_619_pct':100*R619,
  'band_above_99_pct_nm':contiguous_band(.99),
  'band_above_99_9_pct_nm':contiguous_band(.999),
  'uniform_thickness_sensitivity':thickness_rows,
  'model_label':'normal-incidence, lossless, isotropic, planar TMM; no roughness, absorption, angle/polarization spread or cavity coupling'
 },
 'waveguide':waveguide_summary,
 'link_budget':{
  'v6_optionA_product_pct':7.56,
  'recomputed_from_rounded_v6_inputs_pct':100*optionA_product,
  'per_node_optionB_detection_product_pct':100*per_node_optionB,
  'optionB_with_half_bell_projection_pct':100*optionB_product,
  'v6_optionB_assumed_per_photon_efficiency_pct':17.8,
  'note':'The listed v6 stage efficiencies give 12.6% per node when using the listed source collection, taper, 3 dB path, routing and detector factors; this differs from the 17.8% per-photon input stated for Option B. These product-only estimates omit protocol-specific spin-photon fidelity, interference visibility, indistinguishability, excitation/reset, dark counts, memory decoherence and false heralds.',
  'optionA_path_loss_sweep':scenario_rows
 }
}
(OUT/'simulation_summary.json').write_text(json.dumps(summary,indent=2))
with (OUT/'dbr_thickness_sensitivity.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=thickness_rows[0].keys()); w.writeheader(); w.writerows(thickness_rows)
with (OUT/'waveguide_width_sweep.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=width_rows[0].keys()); w.writeheader(); w.writerows(width_rows)
with (OUT/'link_budget_path_loss_sweep.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=scenario_rows[0].keys()); w.writeheader(); w.writerows(scenario_rows)
print(json.dumps(summary,indent=2))

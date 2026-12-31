"""Make a deterministic, allowlisted reproduction bundle with text checksums."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
MODULES = """diamond_screen shared_junction extension_review propagate twin
sn_v_cavity_qed_input_output layer2_virtual_gate_benchmark virtual_motion_robustness
time_domain_virtual_gate node_pair reflection_pair motion_compensation feedback predictive
stack_review""".split()
FILES = [
    'LICENSE','docs/TWIN_REPRODUCTION.md','docs/TRIFLECT_CONTACT_STUDY.md',
    'design/nominal_integration_design_v0_2.json','design/shared_diamond_candidate.json',
    'config/layer2_virtual_gate_benchmark_assumptions.json',
    'config/material_properties_template.csv','experiments/measurement_metadata_template.csv',
    'simulations/junction_fdtd.cpp','tools/twin_template.html','tests/twin_ui.cjs',
    'tests/check_contact_integral.py','tests/verify_twin.py',
    'results/stack_review/summary.json','results/twin/flux.json','results/twin/screen.json',
    'results/twin/index.html','tools/package_twin.py',
    *['simulations/'+name+'.py' for name in MODULES]]


def package():
    files = {}
    for path in sorted(FILES):
        source = ROOT/path
        if not source.resolve().is_relative_to(ROOT) or source.is_symlink():
            raise ValueError(path)
        files[path] = source.read_bytes()
    files['SHA256SUMS'] = ''.join(f'{sha256(data).hexdigest()}  {name}\n'
                                  for name,data in files.items()).encode()
    target = ROOT/'build/triflect-replay.zip'
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target,'w') as z:
        for name,data in files.items():
            z.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    print(target)


if __name__=='__main__':
    package()

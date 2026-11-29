"""Bind protected production binaries separately from conditional diagnostics."""
import hashlib
import json
import subprocess
from pathlib import Path
from run_native import here, sha

def collect():
    original=json.loads((here/'CANDIDATE_BINDING.json').read_text())
    def git(*args):
        return subprocess.check_output(['git','-C',here,*args])
    production=git('rev-parse','69eecdd1f^{commit}').decode().strip()
    for name,expected in original['sources'].items():
        assert hashlib.sha256(git('show',f'{production}:{name}')).hexdigest()==expected
    for name,record in original['binaries'].items():
        assert sha(here/'build'/name)==record['sha256'],name
    target=here/'runs/dense_mapped_build'
    artifacts=['build/profile/vpr','build/cpu_profile.so','build/gpu_profile.so',
               'build/gpu_trace.so','build/dense_mapped.so','build/backend_test']
    src=here.parents[1]/'accel/lookahead/gemm_bnn_native_completion/source'
    current=dict(original['sources'])
    for name in current:
        current[name]=sha(here.parents[1]/name)
    for p in [src/'round6_1/dense_mapped.cu',src/'round6_1/cuda_solver61.cuh',here/'check_device_waves.hpp',here/'reference.hpp']:
        current[str(p.relative_to(here.parents[1]))]=sha(p)
    dlls=[]
    for p in sorted((here/'runs/qual').glob('*/*/*/loader.json')):
        d=json.loads((p.parent/'receipt.json').read_text())
        inv=json.loads((p.parent/'invocation.json').read_text())
        selected=inv['environment']['VPR_LA_BACKEND']
        assert selected in json.loads(p.read_text()) and d['loaded_backend_observed'],p
        assert sha(Path(selected))==d['backend']
        dlls.append(dict(qualification=str(p.parent.relative_to(here/'runs')),library=Path(selected).name,sha256=d['backend']))
    result=dict(production_digest_matching_source_commit=production,
                protected_binaries={k:v['sha256'] for k,v in original['binaries'].items()},
                later_diagnostic_sources=current, conditional_builds={a:sha(here/a) for a in artifacts},
                native_profile_commands='profile_native_commands.json',
                device_build_commands=json.loads((target/'receipt.json').read_text()),
                device_test_output=(target/'device_tests.txt').read_text(),directly_observed_loads=dlls)
    (here/'DIAGNOSTIC_BINDING.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    collect()

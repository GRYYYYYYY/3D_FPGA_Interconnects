"""Summarize source bindings, protected refs and local software receipts."""
from pathlib import Path
import hashlib,json,subprocess
from run_native import here,root,sha
def main():
    papers=root/'LA_unified_paper';orig=root/'3D_FPGA_Interconnects'
    scopes=['main','paper/dac2027-v3-main3-source-grounded','experiment/dac2027-unified-v3-20261118','experiment/dac2027-v3-lstm-resume-20261118']
    remote=subprocess.check_output(['git','-C',orig,'ls-remote','origin',*[f'refs/heads/{s}' for s in scopes]],text=True)
    refs=dict(line.split()[::-1] for line in remote.splitlines())
    golden=papers/'paper/dac2027_unified_v3'
    freeze=root/'3D_FPGA_Interconnects_PAPER_V3_MAIN3_REVISION/paper/dac2027_unified_v3'
    record=dict(protected_remote=refs,original_worktree_head=subprocess.check_output(['git','-C',orig,'rev-parse','HEAD'],text=True).strip(),
                frozen_pdf=sha(freeze/'main.pdf'),frozen_source=sha(freeze/'anonymous_source.zip'),
                original_tracked_changes=subprocess.check_output(['git','-C',orig,'diff','--name-only','HEAD'],text=True).splitlines())
    assert refs['refs/heads/main']=='068aabd0f604a094c3b42b378028d9e9b5f54b39'
    assert refs['refs/heads/paper/dac2027-v3-main3-source-grounded']=='a9a2b1c2598a9b779ac539e6e53a18af55794d49'
    anchor=refs['refs/heads/paper/dac2027-v3-main3-source-grounded']
    for field,name in [('frozen_pdf','main.pdf'),('frozen_source','anonymous_source.zip')]:
        source=subprocess.check_output(['git','-C',orig,'show',f'{anchor}:paper/dac2027_unified_v3/{name}'])
        assert hashlib.sha256(source).hexdigest()==record[field],name
    (here/'PROTECTED_REFS.json').write_text(json.dumps(record,indent=2)+'\n')
if __name__=='__main__':main()

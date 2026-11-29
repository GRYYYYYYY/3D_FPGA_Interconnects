"""Regenerate the closed evidence and paper data after release of the final worker."""
from run_native import here
from account_resources import account
from diagnostic_binding import collect
from verify_matrix import verify
from result_tables import summarize
from storage_ledger import make as storage
from profile_tables import make as phases
from archive_receipts import archive
from checkpoint import main as protected_refs
from export_paper_data import export

def finalize():
    if not (here/'runs/capacity-ended.json').is_file():
        raise RuntimeError('capacity allocation is still outstanding')
    account()
    verify()
    collect()
    storage()
    phases()
    archive()
    protected_refs()
    export()
    summarize()

if __name__=='__main__':
    finalize()

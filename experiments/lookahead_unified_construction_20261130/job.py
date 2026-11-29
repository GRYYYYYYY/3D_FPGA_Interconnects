from run_native import here,v3
import json,sys
case,attempt=sys.argv[1:]
manifest=json.loads((v3/'allocation_b/job.json').read_text())
manifest.update(name='la-unified-'+attempt,command=f'cd {here} && python3 -u worker.py {case} {attempt}',
                max_running_time_ms='7100000' if case!='dev' else '3600000',reserve_on_fail_ms='60000',reserve_on_success_ms='60000',
                description='Complete native software lookahead qualification and differential checks.')
(here/f'job-{attempt}.json').write_text(json.dumps(manifest,indent=2)+'\n')

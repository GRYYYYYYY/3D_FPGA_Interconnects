"""Verify actual input, resource, executable and timing scope for each matched block."""
import json
from pathlib import Path
from run_native import here, sha

def read(path):
    return json.loads(path.read_text())

def digest(path, cache):
    info = path.stat()
    key = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    if key not in cache:
        cache[key] = sha(path)
    return cache[key]

def verify():
    inputs = read(here / 'INPUT_MANIFEST.json')
    samples = read(here / 'samples.json')
    workers = {}
    for p in (here / 'runs/workers').glob('*/environment.json'):
        env = read(p)
        if env['case'] in ('dev', 'capacity'):
            continue
        case, first, last = env['case'].split('-')
        repeats=range(int(first), int(last)+1)
        for f in (here/'evidence').glob('lstm_stock_failure*.json'):
            recovery=read(f)
            if recovery['attempt']==p.parent.name:
                repeats=recovery['accepted_repeats']
        for i in repeats:
            workers[case, i] = env
    digests, blocks = {}, {}
    direct = inherited = 0
    for path in sorted((here / 'runs/formal').glob('*/*/*/receipt.json')):
        case, repeat, arm = path.parent.parts[-3:]
        key = case, int(repeat)
        worker = workers[key]
        inv = read(path.parent / 'invocation.json')
        rec = read(path)
        args = inv['command'][:]
        env = inv['environment']
        assert rec['binary'] == digest(Path(args[0]), digests)
        if rec['backend']:
            assert rec['backend'] == digest(Path(env['VPR_LA_BACKEND']), digests)
        live=[line for line in rec['metrics'] if line.startswith('LA_LIVE ')]
        if rec['backend']:
            assert len(live)==1
            fields=dict(token.split('=',1) for token in live[0].split()[1:])
            backend_kind='1' if arm in ('M1','M2','alt_cpu') else '2'
            assert fields['kind']==backend_kind and int(fields['samples'])==samples[case]['samples']
            assert fields['contexts']=='8' and fields['cold_service']=='1'
        else:
            assert not live
        if 'host' in inv:
            assert inv['host'] == worker['host'] and inv['affinity'] == worker['cpus']
            assert worker['gpu'].split(',')[0] == inv['gpu']
            direct += 1
        else:
            inherited += 1
        assert '--analysis' in args and '--route' in args and args[args.index('--num_workers')+1]=='8'
        assert args[args.index('--router_algorithm')+1]=='parallel' and args[args.index('--check_route')+1]=='full'
        assert not {'LA_CHECK_MAPPING','LA_SAMPLE_OUTPUT','R61_CAPTURE','R61_VERIFY_CPU'}.intersection(env)
        if env.get('VPR_LA_MODE')=='ALT_BUCKET_FP32_V1':
            assert env['VPR_LA_BUCKET_SHIFT']=='20'
        refs = inputs[case]
        roles = {'architecture':1,'circuit':2,'packed_netlist':args.index('--net_file')+1,
                 'placement':args.index('--place_file')+1,'rr_graph':args.index('--read_rr_graph')+1}
        for role, index in roles.items():
            p = Path(args[index]).resolve(strict=True)
            expected = refs['inputs'][role]['sha256'] if 'inputs' in refs else refs[str(p)]
            assert digest(p, digests)==expected, (case, arm, p, role)
            args[index] = role
        for opt in ('--route_file','--write_router_lookahead'):
            args[args.index(opt)+1] = opt.strip('-')
        block = blocks.setdefault(key, dict(host=worker['host'], arms=[], arguments=args[1:]))
        assert block['arguments']==args[1:], (case,repeat,arm)
        block['arms'].append(arm)
    summary = dict(processes=direct+inherited, direct_worker_receipts=direct,
                   inherited_from_serial_block=inherited, distinct_hashed_files=len(digests),
                   blocks={f'{c}/{r}':b for (c,r),b in blocks.items()})
    (here/'MATCHED_INPUT_BINDING.json').write_text(json.dumps(summary,indent=2)+'\n')

if __name__=='__main__':
    verify()

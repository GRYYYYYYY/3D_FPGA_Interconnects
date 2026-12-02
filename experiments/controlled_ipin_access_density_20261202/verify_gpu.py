"""Reconcile the input payload in every CUDA frontier call with its H2D counter."""
import re
import struct
from common import D, read, save, table, write_table

root = D / 'runs/gpu01'
assert read(root / 'complete.json')['trials'] == 100
runtime = read(root / 'environment.json')
binaries = read(D / 'cpu_runtime_binding.json')['binaries']
inputs = {r['level']: r for r in table(D / 'IPIN_ACCESS_STATISTICS.csv')}
records = []
for trial in read(root / 'order.json'):
    level, batch, arm = (trial[k] for k in ('level', 'batch', 'arm'))
    p = root / level / str(trial['rep']) / str(batch) / arm
    invocation = read(p / 'invocation.json')
    assert invocation['host'] == runtime['host']
    assert invocation['binary'] == binaries['observed-vpr']['sha256']
    assert invocation['backend'] == binaries['dispatcher.so']['sha256']
    assert read(p / 'check.json')['frontier_sha256'] == binaries['gpu_profile.so']['sha256']
    with (D / 'runs/qual01' / level / 'ref/capture.bin').open('rb') as f:
        _, nodes, edges, jobs, costs, _, _ = struct.unpack('=7Q', f.read(56))
    pins = int(inputs[level]['ipins'])
    graph_bytes = 8 * (nodes + 1) + 16 * nodes + 8 * edges + 8 * costs
    # Job descriptors and exact target counts are copied in each slice.
    common_bytes = graph_bytes + (24 + 4) * batch
    if arm == 'dense':
        map_bytes = 4 * nodes * batch
    elif arm == 'compact':
        map_bytes = 4 * nodes + 4 * pins * batch
    else:
        map_bytes = 4 * nodes + 20 * pins + 28 * batch
    expected = common_bytes + map_bytes
    log = re.sub(r'V3_COMPUTE_NS [0-9]+\r?\n', '', (p / 'process.log').read_text())
    actual = re.findall(r'^LA_FRONTIER .*?h2d_bytes=(\d+)', log, re.M)
    assert len(actual) * batch == jobs
    for i, counter in enumerate(actual):
        assert int(counter) == expected, (p, i, counter, expected)
        records.append(dict(**trial, first_source=i * batch, graph_bytes=graph_bytes,
                            mapping_bytes=map_bytes, expected_h2d=expected, observed_h2d=int(counter)))
assert len(records) == 140
write_table(D / 'gpu_slice_bytes.csv', records)
save(D / 'gpu_verification.json', dict(**runtime, trials=100, slices=len(records),
     observed_vpr=binaries['observed-vpr']['sha256'], dispatcher=binaries['dispatcher.so']['sha256'],
     frontier=binaries['gpu_profile.so']['sha256']))

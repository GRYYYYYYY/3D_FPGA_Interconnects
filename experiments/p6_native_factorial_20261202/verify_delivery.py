from study import *
import zipfile,hashlib,json,re
g=read(P/'graph_controls.json');cells=table(P/'factor_cells.csv')
assert {(int(r['sources']),int(r['ipins'])) for r in cells}=={(s,p) for s in (8,16) for p in (20114,29848)}
assert len({r['placement_sha'] for r in cells})==1
for key in ('tiles','complexblocklist','packed_payload_sha','device'):
    assert len({g[c][key] for c in CASES})==1
for a,b in [('A','B'),('C','D')]:
    for k in ('segmentlist','switchblocklist','channel_geometry_sha','channel_edges_sha','sample_channel_geometry'):
        assert g[a][k]==g[b][k]
for a,b in [('A','C'),('B','D')]:
    assert g[a]['ipin_locations_sha']==g[b]['ipin_locations_sha']
    assert g[a]['channel_edges_sha']!=g[b]['channel_edges_sha']
assert len(table(P/'paired_blocks.csv'))==60
assert len(table(P/'cold_processes.csv'))==120
assert len(table(P/'external_cpu_processes.csv'))==20
assert len(table(P/'stock_map_differences.csv'))==91
assert read(P/'platform/terminal.json')['status']=='job_succeeded'
for p in P.glob('*.md'):
    for target in re.findall(r'\]\(([^)]+)\)',p.read_text()):assert (P/target).exists(),(p,target)
for p in (P/'raw').glob('*.zip'):
    with zipfile.ZipFile(p) as z:
        manifest=json.loads(z.read('FILE_MANIFEST.json'))
        for name,sha in {(o['entry'],o['sha256']) for o in manifest.values()}:
            assert hashlib.sha256(z.read(name)).hexdigest()==sha,(p,name)

"""Check published crosswalks, completeness, diagnostic provenance and seven reports."""
from audit import *
import collections
reports=['P8_GLOBAL_EVIDENCE_AUDIT','P8_REAL_WORKLOAD_ASSESSMENT','P8_SERVICE_ECONOMICS','P8_GEOMETRIC_CONTRIBUTION_AUDIT','P8_CORRECTNESS_OPEN_ISSUES','P8_FINAL_RESEARCH_SCOPE','FINAL_EXPERIMENT_COMPLETENESS']
for n in reports:
    for link in re.findall(r'\]\(([^)]+)\)',(D/(n+'.md')).read_text()):assert (D/link).exists(),(n,link)
x=read(D/'audit_receipt.json');assert all(j['actual']==j['expected'] for j in x['bindings'].values())
assert sum(r['other_schema'] for r in x['full_sta'].values())==0
assert set(x['byte_checks'].values())=={100,20,140,570,152,40,820}
r=rows(D/'request_provenance.csv');assert len({tuple(j[k] for k in ('block','profile','mode','arm','id')) for j in r})==720
assert sum(int(j['cache_hit']) for j in r)==110 and sum(int(j['gpu_rebuild']) for j in r)==610
assert all(int(j['external_arrival_known'])==0 for j in r)
assert len(rows(D/'break_even_sensitivity.csv'))==81
dif={(j['case'],j['coord']):j for j in rows(P6/'stock_map_differences.csv') if j['case'] in ('C','D')}
lineage=rows(D/'p6_cell_lineage.csv');assert len(dif)==len(lineage)==49
for j in lineage:
    v=dif[j['case'],j['coord']]
    for side in ('stock','fixed'):
        assert (int(j[side+'_cong_bits'])<<32 | int(j['delay_bits']))==int(v[side+'_bits'],16)
    assert j['stock_ipins_lex_matches_fixed']=='True'
for c,s in read(D/'trace_summary.json').items():
    assert s['equal_delay_same_ipin']==s['different_same_ipin'] and s['counterfactual_all_map_mismatches']==0
with zipfile.ZipFile(D/'cpu_diagnostic.zip') as z:
    assert z.testzip() is None
    for c in 'CD':
        binding=json.loads(z.read(c+'/binding.json'))
        stock=read(P6/'runs/qualification'/c/'stock/receipt.json')
        assert binding['map']==stock['wire_map.bin'] and binding['route']==stock['routed.route']
        rb=json.loads(z.read(c+'/readback/receipt.json'));assert rb['full'] and (rb['cpd'],rb['wirelength'])==(stock['cpd'],stock['wirelength'])
print('7 reports, 720 provenance rows, 81 scenarios, 49 bit-exact difference entries, 2 independent native readbacks')

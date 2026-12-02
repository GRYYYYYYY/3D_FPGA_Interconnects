from audit import *
with zipfile.ZipFile(P7/'raw/trace-provenance.zip') as z:
    index=json.loads(z.read('index.json'))
    def get(n):return json.loads(z.read('sha256/'+index[n]))
    q=read(P7/'requests.json');ins=read(P7/'inputs.json')
    for i,r in enumerate(q['replay']):
        p=get('P5/'+r['origin']);assert p['start_ns']==r['historical_dispatch_ns']
        assert p['start_ns']-q['replay'][0]['historical_dispatch_ns']==r['arrival_ns']
        assert p['routed.route']==ins[r['case']]['expected_route']
    for r,old in zip(q['sweep'],get('ipin/cpu_order.json')[:6]):
        assert r['case']=={'I0':'Z','I3':'W'}[old['level']] and r['batch']==old['batch'] and r['arrival_ns']==0
    assert q['burst1']==q['burst2']
    v=read(P7/'research_sweep_inventory.json')
    assert len(v['requests'])==16 and index['sweep_prepare_v4.json']==v['sha']
    for i,k in enumerate(v['requests']):
        name=f'exploration/{i}/manifest.json'
        assert k['status']=='completed' and index[name]==k['sha256'] and k['process_created_utc']==get(name)['utc']
    print('16 exploration manifests, 6 archived process clocks, 6 sweep inputs and matched synthetic schedules verified')

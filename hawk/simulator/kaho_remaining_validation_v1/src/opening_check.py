from campaign import *
# Measure realized commitments on the first confirmation map of each setting.
p=path(7);table=[]
for j in read(p/'evaluation/seeds.json'):
    if (j[-1]-params(7)['eval_base'])%params(7)['stride']:continue
    for r in unpack(bundle_path(*j))['records']:
        opening=[e for e in r['log'] if e['t']==0 and e['e']=='assign']
        aids=sum(e['kind']=='assistance' for e in opening)
        table.append(dict(scenario=j[2],seed=j[3],arm=r['arm'],physical=r['active']+r['reserve'],initial=r['extra']['initial_split'],after_bargaining=r['active'],bargained=r['extra']['bargained'],joint_launch=aids,launched=len(opening)))
csvout(p/'opening_sample.csv',table)
for r in table:
    if r['arm']=='G' and r['physical']==dict(default=10,low=6,high=12,short=12,long=7).get(r['scenario']):print(*r.values())

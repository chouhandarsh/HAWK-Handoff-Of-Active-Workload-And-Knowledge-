from stages import *
k=int(sys.argv[1])
checks=[]
for j in read(path(k)/'evaluation/seeds.json'):
    if (j[-1]-params(k)['eval_base'])%params(k)['stride']:continue
    w,b=simulate(j);old=unpack(bundle_path(*j))
    new=orjson.loads(orjson.dumps(b['records']))
    assert len(old['records'])==len(new)
    for x,y in zip(old['records'],new):
        assert x['log']==y['log'] and x['check']==y['check']
    checks.append(dict(seed=j[-1],matched=len(new)))
write(path(k)/'replay_json.json',checks)
print('matches',sum(c['matched'] for c in checks))

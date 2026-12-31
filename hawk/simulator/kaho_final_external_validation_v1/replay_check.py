from fleet import *
seeds=read(HERE/'evaluation_complete.json')['seeds']
out=[]
for seed in [seeds[0],seeds[len(seeds)//2],seeds[-1]]:
    b=unpack(HERE/'runs/evaluation'/f'{seed}.json.zst');w=Map('short',seed)
    for old in b['records']:
        a=old['extra']['initial_split'];n=old['active']+old['reserve']
        new,_=trial_ext(w,old['arm'],a,n)
        assert json.loads(json.dumps(new['log']))==old['log']
        assert all(abs(x-y)<1e-8 for x,y in zip(new['check'],old['check']))
        out.append(dict(seed=seed,arm=old['arm'],physical=n))
write(HERE/'replay.json',out)
print('matched',len(out))

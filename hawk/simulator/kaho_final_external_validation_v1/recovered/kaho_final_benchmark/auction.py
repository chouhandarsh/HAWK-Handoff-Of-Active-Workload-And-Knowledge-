"""Synchronous all-to-all CBBA for bounded, finite route menus."""
import json
from math import inf

def auction(ids, menus):
    # Each menu maps ordered tuples of distinct cells to local scores.
    routes={i:() for i in ids}
    bundles={i:[] for i in ids}
    beliefs={}
    if not ids: return {},dict(rounds=0,messages=0,bytes=0)
    seen=set()
    messages=octets=rounds=0
    while True:
        state=(tuple((i,routes[i],tuple(bundles[i])) for i in ids),tuple(sorted(beliefs.items())))
        if state in seen:
            raise RuntimeError('auction cycle')
        seen.add(state)
        rounds+=1
        for i in ids:
            route=routes[i]
            while True:
                options=[]
                for new,score in menus[i].items():
                    if len(new)!=len(route)+1: continue
                    for pos,cell in enumerate(new):
                        if new[:pos]+new[pos+1:]!=route: continue
                        bid=score-menus[i][route]
                        last=beliefs.get(cell,(0.,0))
                        if bid>1e-12 and (bid,-i)>last:
                            options.append((bid,cell,pos,new))
                if not options: break
                bid,cell,_,route=min(options,key=lambda x:(-x[0],x[1],x[2]))
                bundles[i].append((cell,bid))
            routes[i]=route
        wins={}
        for i in ids:
            payload=json.dumps([rounds,i,bundles[i]],separators=(',',':')).encode()
            octets+=len(payload)*(len(ids)-1)
            messages+=len(ids)-1
            for cell,bid in bundles[i]:
                wins[cell]=max(wins.get(cell,(-inf,0)),(bid,-i))
        conflict=False
        for i in ids:
            for j,(cell,bid) in enumerate(bundles[i]):
                if wins[cell][1]!=-i:
                    drop={c for c,_ in bundles[i][j:]}
                    del bundles[i][j:]
                    routes[i]=tuple(c for c in routes[i] if c not in drop)
                    conflict=True
                    break
        if not conflict:
            return routes,dict(rounds=rounds,messages=messages,bytes=octets)
        # Reliable barrier: send retained self-claims after suffix releases.
        beliefs={}
        for i in ids:
            payload=json.dumps([rounds,i,bundles[i]],separators=(',',':')).encode()
            octets+=len(payload)*(len(ids)-1)
            messages+=len(ids)-1
            for c,b in bundles[i]:
                beliefs[c]=max(beliefs.get(c,(-inf,0)),(b,-i))



from campaign import *
from inference import *
from art import *
def data(k,split):
    root=path(k)/split;grid=[]
    for item in csv.DictReader((root/'index.csv').open()):
        p=root/item['job'];assert sha(p)==item['sha256']
        rows=unpack(p.with_suffix('.scores'))
        if k==4:
            info=unpack(p)['info']
            for g in info:grid.append(dict(**g,scenario=rows[0]['scenario'],seed=rows[0]['seed']))
            for x in rows:
                x['predicted']=sum(g['predicted'] for g in info);x['exact']=sum(g['exact'] for g in info)
                x['offset']=x['active']-x['predicted']
        yield from rows
    if grid:pd.DataFrame(grid).to_csv(path(k)/'grids.csv',index=False)
def report(k):
    out=path(k);d=params(k);folder=out/'figures'
    if k==7:
        stream=iter(data(k,'evaluation'))
        first=next(stream)
        cols=list(dict.fromkeys([*first,'allocation','objective','optimal_product','ir','extras','zero_product']))
        with (out/'raw_results.csv').open('w',newline='') as dest:
            cw=csv.DictWriter(dest,cols);cw.writeheader();cw.writerow(first);cw.writerows(stream)
        f=pd.read_csv(out/'raw_results.csv',usecols='seed scenario arm active reserve initial_split initial_pool physical violations work_pct full jain energy_j interruption_s any_shortage shortage_episodes solve_s'.split())
    else:
        f=pd.DataFrame(data(k,'evaluation')).fillna({'solve_s':0})
        f.to_csv(out/'raw_results.csv',index=False)
    assert len(f)==read(out/'evaluation/complete.json')['cases']
    keys=['scenario']+{4:['offset'],5:['extras'],6:[],7:['physical']}[k]
    compare=f
    if k==4:compare=f[(f.arm!='G5')&f.offset.between(-2,2)]
    metrics=['work_pct','full','jain','worst_grid_pct','energy_j','interruption_s','bytes','violations','shortage_episodes','retirements','sorties','utilization','restored','solve_s','remaining_wu','completion_s','imbalance','productive_s','energy_per_wu','preservation_j','replacements','handoff_misses','uploads','duplicate_tasks','physical','active','reserve','any_shortage','capped_s','upload_failures','skips','proximity','objective','initial_split','initial_pool','assists','bargained']
    metrics=[m for m in metrics if m in f and m not in keys]
    summary=describe(compare,keys+['arm'],metrics,['full','any_shortage'],d['bootstrap'],['work_pct','jain'])
    summary.to_csv(out/'summary.csv',index=False)
    pairs=[]
    for key,g in compare.groupby(keys):
        var=dict(zip(keys,key if isinstance(key,tuple) else (key,)))
        ref={4:'dynamic',5:'Nash',6:'G',7:'G'}[k]
        for arm,b in g.groupby('arm'):
            if arm==ref:continue
            pairs+=contrast(g[g.arm==ref],b,['work_pct','full','jain'] if k!=7 else ['work_pct','full'],['full'],d['bootstrap'],dict(**var,left=ref,right=arm))
    pc=pd.DataFrame(pairs);ok=pc.scenario.isin(d['primary'])&pc.p.notna()
    pc.loc[ok,'holm_p']=holm(pc.loc[ok,'p'])
    pc.to_csv(out/'paired_comparisons.csv',index=False)
    draw=plotter(folder)
    z=summary[summary.scenario=='default']
    if k==4:
        grid=pd.read_csv(out/'grids.csv')
        a=f[f.arm=='G5'][['seed','scenario','predicted','exact','full','work_pct']].copy()
        a['error']=a.predicted-a.exact
        for arm in ['dynamic','static']:
            a[arm]=a.seed.map(f[(f.arm==arm)&(f.full==1)].groupby('seed').active.min())
        assert (a.static==a.exact).all()
        a['verified_error']=a.static-a.exact
        t=grid.groupby('seed')[['estimate','observed','known']].sum()
        a['shortfall_pct']=a.seed.map(100*(1-t.estimate/t.observed))
        a.to_csv(out/'sizing.csv',index=False)
        draw('01_work',grid,'estimate','observed','Estimated workload (WU)','Local survey duration (s)',scatter=True)
        draw('02_count',a,'predicted','exact','G5 aircraft','Verified aircraft',scatter=True)
        draw('03_deadline',f[(f.scenario=='default')&(f.arm!='G5')].groupby(['arm','active'],as_index=False).full.mean(),'active','full','Active budget','Completion probability','arm')
        draw('04_error',a[['error','verified_error']].abs().rename(columns={'error':'G5','verified_error':'Verified'}).mean().rename_axis('method').reset_index(name='mae'),'method','mae','Estimator','Mean absolute error (aircraft)')
        draw('05_density',grid,'density','exact','Follow-ups per square kilometre','Aircraft per grid',scatter=True)
        print(a.groupby('scenario')[['predicted','exact','dynamic','shortfall_pct']].mean(),(a.error<0).sum(),grid.partitions.sum())
    if k==5:
        q=z[z.extras==2]
        for i,(m,l) in enumerate([('work_pct','Work completed (%)'),('jain','Jain fairness index')]):draw(str(i)+'_policy',q,'arm',m,'Policy',l)
        draw('03_extras',z,'extras','work_pct','Additional aircraft','Work completed (%)','arm')
        u=f[(f.scenario=='heterogeneous')&(f.extras==2)]
        v=u.allocation.str.split('|',expand=True).astype(float).groupby(u.arm).mean().T
        v.index=np.arange(1,len(v)+1)
        draw('04_grid',v.rename_axis('grid').reset_index().melt('grid',var_name='arm'),'grid','value','Grid','Mean additional aircraft','arm')
    if k==6:
        for i,(m,l) in enumerate([('work_pct','Work completed (%)'),('full','Completion probability'),('energy_j','Energy (J)'),('interruption_s','Interruption (s)'),('bytes','Communication (bytes)')]):draw(str(i)+'_'+m,z,'arm',m,'Policy',l)
        draw('06_ablation',pc[(pc.scenario=='default')&(pc.metric=='work_pct')],'right','difference','Comparator','G minus comparator (pp)')
    if k==7:
        summary['bound']=[lower(x,n,.05/75) for x,n in zip(summary.full_successes,summary.n)]
        summary.to_csv(out/'certificates.csv',index=False)
        res=[]
        for (s,arm),g in summary.groupby(['scenario','arm']):
            for target in [.9,.95,.99]:
                b=g[(g.bound>=target)&(g.violations==0)].sort_values('physical')
                res.append(dict(scenario=s,arm=arm,target=target,minimum=b.physical.min(),active=b.active.iloc[0] if len(b) else None,reserve=b.reserve.iloc[0] if len(b) else None))
        a=pd.DataFrame(res)
        a=a.merge(a[a.arm=='G'][['scenario','target','minimum']].rename(columns={'minimum':'joint'}),on=['scenario','target'],validate='m:1')
        a['reduction']=100*(a.minimum-a.joint)/a.minimum
        a.to_csv(out/'fleet.csv',index=False);print(a[a.target==.95].pivot(index='scenario',columns='arm',values='minimum'))
        for m,l in [('full','Completion probability'),('work_pct','Work completed (%)')]:draw(m,z,'physical',m,'Physical aircraft',l,'arm')
        q=a[(a.target==.95)&(a.scenario=='default')]
        draw('minimum',q,'arm','minimum','Policy','Smallest verified fleet')
        fig,ax=panel()
        ax.bar(q.arm,q.active,label='Active',color=colors[0])
        ax.bar(q.arm,q.reserve,bottom=q.active,label='Standby',color=colors[1],hatch='///')
        ax.set(xlabel='Policy',ylabel='Physical aircraft');ax.legend(loc='upper left',bbox_to_anchor=(0,1.2),ncol=2)
        save(fig,folder,'composition',q)
        for key,settings,metric in [('density',{'low':200,'default':600,'high':1000},'reduction'),('deadline',{'short':3600,'default':5400,'long':7200},'minimum')]:
            t=a[(a.target==.95)&a.scenario.isin(settings)].copy();t[key]=t.scenario.map(settings)
            draw(key,t,key,metric,'Buildings per square kilometre' if key=='density' else 'Deadline (s)','Reduction (%)' if key=='density' else 'Verified aircraft','arm')
    print(z[['arm','work_pct','full','jain']].head(16))

def plotter(folder):
    def draw(name,df,x,y,xlabel,ylabel,series=None,scatter=False):
        fig,ax=panel(wide=len(df[x].unique())>9 and pd.api.types.is_string_dtype(df[x]),h=2.8)
        for i,(s,v) in enumerate(df.groupby(series) if series else [('',df)]):
            v=v.sort_values(x)
            if scatter:ax.scatter(v[x],v[y],s=6,color=colors[i],alpha=.35,label=s)
            elif pd.api.types.is_string_dtype(v[x]):
                for j,(_,row) in enumerate(v.iterrows()):
                    label=row[x];col=colors[int(label in ['G','Nash','Verified'])]
                    ax.plot(j,row[y],marker=markers[int(col==colors[1])],color=col,ls='none')
                    if y+'_lo' in v:ax.vlines(j,row[y+'_lo'],row[y+'_hi'],color=col)
                    elif 'ci_low' in v:ax.vlines(j,row.ci_low,row.ci_high,color=col)
                ax.set_xticks(range(len(v)),v[x],rotation=32 if len(v)>5 else 0)
                if y=='difference':ax.axhline(0,lw=.6,color='k')
            else:
                line(ax,v[x],v[y],s,i)
                if y+'_lo' in v:ax.vlines(v[x],v[y+'_lo'],v[y+'_hi'],color=colors[i])
        ax.set(xlabel=xlabel,ylabel=ylabel)
        if series:ax.legend(fontsize=6,ncol=min(4,df[series].nunique()),loc='lower center',bbox_to_anchor=(.5,1))
        if x in ('extras','grid'):ax.set_xticks(sorted(df[x].unique()))
        save(fig,folder,name,df)
    return draw

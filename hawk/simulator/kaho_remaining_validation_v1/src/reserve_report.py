"""Read only confirmed jobs. No estimator selection on held-out trajectories."""
from reserve import *
from inference import *
from art import *
from scipy.stats import poisson
from math import sqrt
from collections import Counter
from reconcile import avg
from itertools import combinations

def diagnostics(group,mu,D,s,a):
    req=[i['details']['request_s'] for i in group]
    k=np.array([len(x) for x in req])
    bins=np.array([np.histogram(x,bins=np.linspace(0,D,13))[0] for x in req])
    x=bins[:,:-1].ravel();y=bins[:,1:].ravel()
    inter=[b-t for v in req for t,b in zip(v,v[1:])]
    init=[i['details']['initial'] for i in group]
    paired=sum(sum(abs(v-u)<60 for v,u in combinations(times,2)) for times in init)
    total=sum(len(z)*(len(z)-1)//2 for z in init)
    # Negative control pairs same launch IDs across independent maps in a circular shift.
    cross=[(i,j) for f,g in zip(init,init[1:]+init[:1]) for i in f for j in g]
    service=[t for i in group for t in i['details']['service_s']]
    spans=[t-b for i in group for b,t in i['details']['occupied']]
    horizon=Counter();size=max(P['reserves'])
    for i in group:
        events=sorted([(u,1) for u,v in i['details']['occupied'] if u<D]+[(v,-1) for u,v in i['details']['occupied'] if v<=D])
        t=n=0
        for u,step in events+[(D,0)]:
            horizon[n]+=u-t;t=u;n+=step
    prob=[horizon[j]/(D*len(group)) for j in range(max(max(horizon),size)+1)]
    assert abs(sum(prob)-1)<1e-6
    m=sum(j*p for j,p in enumerate(prob))
    v=sum(p*(j-m)**2 for j,p in enumerate(prob))
    row=dict(scenario=s,active=a,n=len(group),request_mean=k.mean(),request_variance=k.var(ddof=1),
        dispersion=k.var(ddof=1)/k.mean() if k.mean() else None,
        equal_window_mean=bins.mean(),equal_window_variance=bins.var(ddof=1),lag1=np.corrcoef(x,y)[0,1] if x.std() and y.std() else None,
        interarrival_s=avg(inter),median_interarrival_s=np.median(inter) if inter else None,
        interarrival_cv=np.std(inter)/np.mean(inter) if inter and np.mean(inter) else None,
        simultaneous_gaps=sum(t<=EPS for t in inter),gaps=len(inter),fraction_under60=np.mean(np.array(inter)<60) if inter else None,
        first_wave_pairs_under60=paired/total if total else None,
        across_maps_first_wave_under60=avg([int(abs(i-j)<60) for i,j in cross]),
        mean_service_s=avg(service),service_sd_s=np.std(service,ddof=1) if len(service)>1 else None,
        occupancy_mean_s=avg(spans),occupancy_sd_s=np.std(spans,ddof=1) if len(spans)>1 else None,
        predicted_mean=mu,observed_time_mean=m,observed_time_variance=v,
        observed_peak_mean=np.mean([i['metrics']['peak_occupied'] for i in group]),
        reference_shortage_rate=np.mean([i['metrics']['any_shortage'] for i in group]),
        **{'bin'+str(j+1):u for j,u in enumerate(bins.mean(axis=0))})
    return row,np.clip(np.cumsum(prob),0.,1.)

def report():
    out=path(3);seed=P['bootstrap']
    est=pd.read_csv(out/'development/estimates.csv')
    frames=[];paired=[];stats=[];observations=[];diag=[];occup=[];vary=[];nonmono=[];first=True
    binary=['no_shortage','any_shortage','full','any_delayed']
    primary=['work_pct','full','no_shortage','mean_wait_s','energy_j','interruption_s']
    for scenario in P['settings']:
        print(scenario,flush=True)
        dat=list(setting_rows('evaluation',scenario))
        frame=pd.DataFrame([d['metrics'] for d in dat])
        frame['predicted_95']=frame.active.map(est[(est.scenario==scenario)&(est.target==.95)].set_index('active').prediction)
        frame['candidate_95']=frame.active.map(est[(est.scenario==scenario)&(est.target==.95)].set_index('active').empirical_candidate)
        frame.to_csv(out/'raw_results.csv',mode='w' if first else 'a',index=False,header=first)
        first=False
        D=make_config(scenario).deadline_s
        metrics=[m for m in frame.columns if m not in ['arm','scenario','seed','active','reserve','map_id','grid_pct','predicted_95','candidate_95']]
        sm=describe(frame,['scenario','active','reserve'],metrics,binary,seed,intervals=primary)
        for a,g in frame.groupby('active'):
            condition=est[(est.scenario==scenario)&(est.active==a)]
            st=sm[sm.active==a].copy()
            trials=g.reserve.nunique()
            for m in ('no_shortage','full'):
                st[m+'_adjusted_lcb']=[lower(x,n,.05/trials) for x,n in zip(st[m+'_successes'],st.n)]
            masks=g[g.reserve<=12].pivot(index='seed',columns='reserve',values='no_shortage')
            f=g[g.reserve<=12].pivot(index='seed',columns='reserve',values='work_pct')
            per=masks.apply(lambda x: x[x>0].index.min() if x.any() else np.nan,axis=1)
            nonmono.append(dict(scenario=scenario,active=a,maps=len(per),unresolved=per.isna().sum(),
                mission_shortage_reversals=(masks.diff(axis=1)<0).any(axis=1).sum(),work_decrease=((f.diff(axis=1)<-1e-8).any(axis=1)).sum()))
            observations.extend(dict(scenario=scenario,active=a,seed=z,first_sufficient=n) for z,n in per.items())
            grp=[i for i in dat if i['metrics']['active']==a and i['metrics']['reserve']==12]
            d,cdf=diagnostics(grp,condition.mu.iloc[0],D,scenario,a);diag.append(d)
            for v,b in g.groupby('reserve'):
                selected=st.reserve==v
                den=b.requests.sum()
                sel=[i['details'] for i in dat if i['metrics']['active']==a and i['metrics']['reserve']==v]
                wait=[t for i in sel for t in i['wait_s']]
                for key,value in dict(request_total=den,immediate_total=b.immediate.sum(),pooled_immediate=b.immediate.sum()/den if den else None,
                    pooled_shortage=b.shortage_episodes.sum()/den if den else None,pooled_wait_s=avg(wait),
                    pooled_median_wait_s=np.median(wait) if wait else None,pooled_p95_wait_s=np.quantile(wait,.95) if wait else None,
                    predicted_95=condition[condition.target==.95].prediction.iloc[0],
                    expected_pointwise=poisson.cdf(v,d['predicted_mean']),actual_pointwise=cdf[min(v,len(cdf)-1)],
                    poisson_arrival_idle=poisson.cdf(v-1,d['predicted_mean'])).items():st.loc[selected,key]=value
                if v!=2:
                    paired.extend(contrast(b,g[g.reserve==2],primary if a==4 and scenario in P['primary'] else ['work_pct','full','no_shortage'],
                        binary,seed,dict(scenario=scenario,active=a,left=v,right=2)))
            for _,item in condition.iterrows():
                target=item.target
                def smallest(col,cap=12):
                    v=st[(st[col]>=target)&(st.reserve<=cap)]
                    return int(v.reserve.min()) if len(v) else None
                tested=st.set_index('reserve')
                for key in ['prediction','empirical_peak','empirical_candidate']:
                    val=item[key]
                    if pd.isna(val):result={}
                    else:
                        b=tested.loc[int(val)]
                        result=dict(confirmed_no_shortage=b.no_shortage,confirmed_lcb=b.no_shortage_lcb,simultaneous_lcb=b.no_shortage_adjusted_lcb,
                            immediate=b.pooled_immediate,mission_completion=b.full,pointwise_reference=b.actual_pointwise,
                            predicted_pointwise=b.expected_pointwise,meets_individual=bool(b.no_shortage_lcb>=target),
                            meets_simultaneous=bool(b.no_shortage_adjusted_lcb>=target))
                    stats.append(dict(scenario=scenario,active=a,n=len(grp),target=target,model=key,predicted=val,
                        smallest_observed=smallest('no_shortage'),smallest_certified=smallest('no_shortage_adjusted_lcb'),
                        smallest_individual=smallest('no_shortage_lcb'),any_tested_certified=smallest('no_shortage_adjusted_lcb',1000),
                        peak_quantile=high_quantile([i['metrics']['peak_occupied'] for i in grp],target),
                        smallest_work_certified=smallest('full_adjusted_lcb'),**result))
                for lam,tau,ready,floor in [(1,1,1,0),(.75,1,1,0),(1.25,1,1,0),(1,.75,1,0),(1,1.25,1,0),(1,1,.8,0),(1,1,.9,0),(1,1,1,2)]:
                    q=g7(item.mu*lam*tau,target)
                    assert q==poisson.ppf(target,item.mu*lam*tau)
                    vary.append(dict(scenario=scenario,active=a,target=target,lambda_factor=lam,occupancy_factor=tau,
                        p_ready=ready,floor=floor,q=q,reserves=g8(q,ready,floor)))
            frames.append(st)
    summary=pd.concat(frames,ignore_index=True)
    summary.to_csv(out/'summary.csv',index=False)
    pc=pd.DataFrame(paired)
    main=pc.scenario.isin(P['primary'])&(pc.active==4)&(pc.left<=12)&(pc.metric=='no_shortage')
    pc.loc[main,'holm_p']=holm(pc.loc[main,'p'])
    pc.to_csv(out/'paired_comparisons.csv',index=False)
    sel=pd.DataFrame(stats)
    sel.to_csv(out/'sizing.csv',index=False)
    for name,rows in [('distribution',diag),('sensitivity',vary),('first_sufficient',observations),('monotonicity',nonmono)]:
        pd.DataFrame(rows).to_csv(out/(name+'.csv'),index=False)
    errors=[]
    for (method,target),data in sel.groupby(['model','target']):
        for goal in ('smallest_observed','smallest_certified','peak_quantile'):
            e=(data.predicted-data[goal]).dropna()
            errors.append(dict(method=method,target=target,reference=goal,n=len(e),unresolved=len(data)-len(e),mae=e.abs().mean(),
                rmse=np.sqrt((e**2).mean()),bias=e.mean(),under=(e<0).mean(),over=(e>0).mean(),equal=(e==0).mean()))
    pd.DataFrame(errors).to_csv(out/'errors.csv',index=False)
    figures(out,summary,sel)
    print('verified',summary.n.sum(),'cases')


def figures(out,summary,sel):
    folder=out/'figures'
    z=summary[(summary.active==4)&(summary.reserve<=12)&summary.scenario.isin(P['primary'])]
    names=['Default','Strong heterogeneity']
    for metric,name,label,k in [('full','01_completion','Complete missions (%)',100),
            ('mean_wait_s','02_wait','Restricted waiting time (min)',1/60),
            ('any_shortage','04_shortage','Missions with a shortage (%)',100)]:
        fig,ax=panel(h=2.65)
        for j,s in enumerate(P['primary']):
            g=z[z.scenario==s].sort_values('reserve')
            line(ax,g.reserve,g[metric]*k,names[j],j)
            ax.vlines(g.reserve,g[metric+'_lo']*k,g[metric+'_hi']*k,color=colors[j],lw=.9)
        ax.set(xlabel='Initial reserve aircraft',ylabel=label,xticks=range(0,13,2))
        ax.legend(loc='upper center',bbox_to_anchor=(.5,1.18),ncol=2,columnspacing=.85)
        save(fig,folder,name,z[['scenario','active','reserve','n',metric,metric+'_lo',metric+'_hi']])
    g=sel[(sel.model=='prediction')&(sel.target==.95)&(sel.active==4)].copy()
    fig,ax=panel(h=2.45)
    line(ax,[0,12],[0,12],'Equal counts',2)
    for j,m in enumerate(['peak_quantile','smallest_observed']):
        ax.scatter(g[m],g.predicted,s=22,marker=markers[j],edgecolors=colors[j],facecolors='none',
                   label=['Peak quantile','No-shortage target'][j])
    ax.set(xlabel='Empirical count at 95%',ylabel='G8 reserve count',xlim=(-.5,17))
    ax.legend(loc='upper left')
    save(fig,folder,'03_prediction',g)
    g=sel[(sel.model=='prediction')&(sel.active==4)&sel.scenario.isin(P['primary'])]
    fig,ax=panel(h=2.8)
    for j,s in enumerate(P['primary']):
        b=g[g.scenario==s].sort_values('target')
        for i,m in enumerate(['predicted','smallest_certified']):
            line(ax,np.arange(3),b[m],['Default','Strong'][j]+[' G8',' verified'][i],2*j+i)
    ax.set(xticks=[0,1,2],xticklabels=['90','95','99'],xlabel='Reliability target (%)',ylabel='Initial reserve aircraft')
    ax.legend(loc='upper center',bbox_to_anchor=(.5,1.36),ncol=2,columnspacing=.75)
    save(fig,folder,'05_reliability',g)

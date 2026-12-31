from pathlib import Path
from inference import *
from art import *
import json,sys,hashlib
root=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
figs=root/'figures'
raw=pd.read_csv(root/'raw_results.csv',dtype={'arm':str})
trials=pd.read_csv(root/'sortie_outcomes.csv',dtype={'arm':str})
assert len(raw)==5200 and not raw.duplicated(['seed','case','arm']).any()
assert len(trials)==raw.sorties.sum() and raw.violations.sum()==trials.violation.sum()
assert (raw.ack+raw.failed+raw.skipped==raw.retirements).all()
arms=['20','25','30','Dynamic']
labels=['Fixed 20%','Fixed 25%','Fixed 30%','Dynamic']
binaries=['full','any_violation','safe_full']
metrics=list(raw.columns)[3:list(raw.columns).index('events')]
summary=describe(raw,['case','arm'],metrics,binaries,1100600)
summary.to_csv(root/'summary.csv',index=False)
pairs=[]
for case,g in raw.groupby('case',sort=False):
    for fixed in arms[:3]:
        pairs+=contrast(g[g.arm=='Dynamic'],g[g.arm==fixed],metrics,binaries,1100600,
            dict(case=case,left='Dynamic',right=fixed))
paired=pd.DataFrame(pairs)
sel=(paired.case=='nominal')&(paired.metric=='work_pct')
paired.loc[sel,'holm_p']=holm(paired.loc[sel,'p'])
paired.to_csv(root/'paired_comparisons.csv',index=False)
a=raw.pivot(index=['seed','case'],columns='arm',values='trace_hash')
a['fixed20_dynamic_match']=a['20']==a['Dynamic']
a.to_csv(root/'trajectory_comparison.csv')
r=summary[summary.case=='nominal'].set_index('arm').loc[arms].reset_index()
t=pd.read_csv(root/'thresholds.csv')
light=t[t.payload=='light']
fig,ax=panel(True,2.55,2)
for i,(rate,g) in enumerate(light.groupby('rate_mbps')):
    line(ax[0],g.distance_m,g.percentage,f'{rate:g} Mbps',i,8)
    line(ax[1],g.distance_m,g.percentage-20-g.return_j/2700,f'{rate:g} Mbps',i,8)
for i,val in enumerate([20,25,30]):
    ax[0].axhline(val,color='#565656',ls=['--','-.',':'][i],lw=.85)
    ax[0].text(600 if val==30 else 1980,val+.12,f'Nominal {val}%',ha='right',va='bottom',fontsize=7.3)
ax[0].set(xlabel='Distance to base (m)',ylabel='Retirement threshold (%)',ylim=(19.5,34.5),xlim=(-20,2050))
ax[1].set(xlabel='Distance to base (m)',ylabel='Upload and serialization (pp)',ylim=(-.006,.183))
ax[1].legend(ncol=2,loc='upper center',columnspacing=.65)
save(fig,figs,'01_distance',light)
fig,ax=panel(h=2.35)
for i,y in enumerate(r.work_pct):
    ax.errorbar(i,y,yerr=[[max(0,y-r.work_pct_lo[i])],[max(0,r.work_pct_hi[i]-y)]],
        color=colors[i if i<3 else 0],fmt=markers[i],ms=5,capsize=3,lw=1.2)
ax.set(xticks=range(4),xticklabels=labels,ylabel='Deadline workload completed (%)',xlim=(-.4,3.4))
save(fig,figs,'02_policy',r)
fig,ax=panel(True,2.45,2)
for i,name in enumerate(['light','full']):
    for j,d in enumerate([0,1000,2000]):
        g=t[(t.payload==name)&(t.distance_m==d)]
        line(ax[i],g.rate_mbps,g.percentage,f'{d:,} m',j)
    ax[i].set(xscale='log',xticks=[.5,1,5,10,20],xticklabels=['0.5','1','5','10','20'],
        xlabel='Effective bandwidth (Mbps)',ylabel=('Lightweight' if i==0 else 'Full state')+' threshold (%)')
    ax[i].legend(loc='center right',facecolor='white',framealpha=.9,frameon=True,edgecolor='none')
save(fig,figs,'03_bandwidth',t[t.distance_m.isin([0,1000,2000])])
fig,ax=panel(True,2.55,2)
sub=summary[summary.case.str.startswith('return_')|(summary.case=='nominal')].copy()
sub['factor']=[1 if c=='nominal' else int(c.split('_')[1])/100 for c in sub.case]
for i,arm in enumerate(arms):
    g=sub[sub.arm==arm].sort_values('factor')
    for j,(metric,scale) in enumerate([('violations',1),('any_violation',100)]):
        x=g.factor.to_numpy()+(i-1.5)*.003
        line(ax[j],x,g[metric]*scale,labels[i],i)
        ax[j].vlines(x,g[metric+'_lo']*scale,g[metric+'_hi']*scale,color=colors[i],lw=.9)
        ax[j].set(xticks=[1,1.05,1.10,1.15,1.20],xlabel='Actual / nominal return energy',
                  ylabel=['Violating sorties per mission','Missions with a violation (%)'][j])
ax[0].legend(loc='upper left',ncol=2,columnspacing=.65)
save(fig,figs,'04_surprise',sub)
print(r[['arm','work_pct','full','productive_s','retired_excess_j','violations','return_pct','retirements','preserve_pct','reserve_deployments']].to_string(index=False))
print(paired.loc[sel,['right','difference','ci_low','ci_high','holm_p']])
print(summary[summary.arm=='Dynamic'][['case','violations','any_violation','lost','ack','failed','skipped']].to_string(index=False))
print('trace matches',a.fixed20_dynamic_match.sum())

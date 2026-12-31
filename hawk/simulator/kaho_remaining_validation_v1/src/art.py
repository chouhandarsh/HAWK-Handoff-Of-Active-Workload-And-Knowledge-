"""IEEE size in inches. Every display has the original numerical series beside it."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from pathlib import Path

font='Times New Roman' if any(f.name=='Times New Roman' for f in font_manager.fontManager.ttflist) else 'DejaVu Serif'
colors=['#005588','#bd5100','#203041','#4184a3','#85451d','#686868','#143661','#df8929','#475264','#156093','#97450b','#303030']
markers=['o','s','^','D','v','P','X','<','>','d','p','h']
styles=['-','--','-.',':','-','--','-.',':','-','--','-.',':']
plt.rcParams.update({'font.family':'serif','font.serif':[font],'font.size':8.5,'axes.labelsize':9,
    'legend.fontsize':7.5,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,
    'ps.fonttype':42,'mathtext.fontset':'stix','axes.linewidth':.65,'xtick.major.width':.65,
    'ytick.major.width':.65,'lines.linewidth':1.2,'lines.markersize':4.,'legend.frameon':False,
    'axes.axisbelow':True,'grid.linewidth':.4,'grid.color':'#d3d9df','legend.handlelength':2.4})
def panel(wide=False,h=2.45,n=1):
    fig,ax=plt.subplots(1,n,figsize=(7.16 if wide else 3.5,h),layout='constrained')
    for a in np.atleast_1d(ax): a.grid(axis='y')
    return fig,ax
def line(ax,x,y,label,i,step=1):
    return ax.plot(x,y,color=colors[i],marker=markers[i],ls=styles[i],markevery=step,
        mec=colors[i],mew=.85,mfc='white',label=label)[0]
def save(fig,folder,name,data):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    data.to_csv(folder/(name+'.csv'),index=False)
    fig.savefig(folder/(name+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
    fig.savefig(folder/(name+'.png'),dpi=600)
    plt.close(fig)

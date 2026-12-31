from outputs import *
# Keep initial renders. Regenerate publication copies with categorical axes.
for k in [4,5,6]:
    folder=path(k).parent/'figures'/f'phase{k}'
    draw=plotter(folder)
    specs={4:[('04_error','method','mae','Estimator','Mean absolute error (aircraft)',None)],
    5:[('0_policy','arm','work_pct','Policy','Work completed (%)',None),('1_policy','arm','jain','Policy','Jain fairness index',None),('03_extras','extras','work_pct','Additional aircraft','Work completed (%)','arm'),('04_grid','grid','value','Grid','Mean additional aircraft','arm')],
    6:[(f'{i}_{m}','arm',m,'Policy',l,None) for i,(m,l) in enumerate([('work_pct','Work completed (%)'),('full','Completion probability'),('energy_j','Energy (J)'),('interruption_s','Interruption (s)'),('bytes','Communication (bytes)')])]+[('06_ablation','right','difference','Comparator','G minus comparator (pp)',None)]}
    for name,x,y,xlabel,ylabel,s in specs[k]:
        draw(name,pd.read_csv(path(k)/'figures'/(name+'.csv')),x,y,xlabel,ylabel,s)

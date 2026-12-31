from campaign import *
from collections import defaultdict
import math
def check(k):
    p=path(k);g=defaultdict(list)
    keys={4:['offset'],5:['extras'],6:[],7:['physical']}[k]
    measures=['work_pct','full','energy_j','violations','shortage_episodes','sorties','jain','interruption_s']
    if k==7:measures.remove('sorties')
    def key(r):return tuple(r[m] for m in ['scenario','arm',*keys])
    n=0;cases=0
    with (p/'raw_results.csv').open() as f:
        for row in csv.DictReader(f):
            cases+=1
            if k==4 and (row['arm']=='G5' or abs(int(row['offset']))>2):continue
            g[key(row)].append(tuple(float(row[m]) for m in measures))
    assert cases==read(p/'evaluation/complete.json')['cases']
    for row in csv.DictReader((p/'summary.csv').open()):
        vals=g.pop(key(row));n+=1
        assert len(vals)==int(row['n'])
        for col,x in zip(measures,zip(*vals)):
            assert math.isclose(float(row[col]),math.fsum(x)/len(vals),abs_tol=1e-9)
    assert not g
    from PIL import Image
    figs=list((p/'figures').glob('*.pdf'))
    for pdf in figs:
        assert pdf.read_bytes().startswith(b'%PDF') and pdf.with_suffix('.csv').is_file()
        with Image.open(pdf.with_suffix('.png')) as image:
            assert abs(image.info['dpi'][0]-600)<1
            image.verify()
    print(k,cases,n,len(figs))
    write(p/'verification.json',dict(groups=n,fields=measures,raw=cases,figures=len(figs),sha256=sha(p/'raw_results.csv')))
for k in sys.argv[1:]:check(int(k))

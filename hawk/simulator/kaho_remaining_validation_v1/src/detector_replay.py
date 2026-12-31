from pathlib import Path
import importlib,os,sys
root=Path(__file__).resolve().parents[1]
os.chdir(root.parents[2])
sys.path.insert(0,str(Path.cwd()/'scripts'))
for fn in ['07_transfer','08_stream']:
    m=importlib.import_module(fn)
    m.out=Path(os.environ.get('KAHO_OUTPUT',root))/'phase6_integrated/detector'/fn
    if not (m.out/'summary.json').exists():m.main()

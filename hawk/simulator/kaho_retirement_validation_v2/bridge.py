"""Pin all imported components. Execute with py -3.11 -B."""
from pathlib import Path
import sys, json, hashlib, csv
ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT.parent/'kaho_retirement_v1'
sys.path.insert(1,str(ARCHIVE/'src'))
import versioned
from versioned import PAYLOADS, PHASE0
from config import load,configuration
from integration import RetirementMission
from preservation import Link
from policies import POLICIES
BASE = load(PHASE0/'configs/default.yaml')
CFG = configuration(BASE)
LINK = Link(**load(ARCHIVE/'configs/protocol.yaml')['link'])
ARMS = {p:POLICIES['Fixed-'+p+'-KAHO' if p!='Dynamic' else 'Dynamic-KAHO'] for p in ('20','25','30','Dynamic')}
def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def savecsv(path,rows,fields=None):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def savejson(path,data):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,allow_nan=False,sort_keys=True),encoding='utf8')

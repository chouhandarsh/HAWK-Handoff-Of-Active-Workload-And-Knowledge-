# Phase 7 reproduction

From the validation root use Python 3.11 and requirements.txt. Choose a new KAHO_OUTPUT for a new campaign. Keep the same directory through all stages. The input configuration is ../configs/p7.json. See [the full commands](../../../REPRODUCE.md).

```powershell
$env:KAHO_OUTPUT = Join-Path (Get-Location) 'independent_replay'
foreach ($stage in 'development','freeze','evaluation') {
  py -3.11 -B src/stages.py 7 $stage --workers 9
  if ($LASTEXITCODE) { throw $stage }
}
py -3.11 -B src/replay_json.py 7
py -3.11 -B src/stages.py 7 report
py -3.11 -B src/check_summary.py 7
```

The evaluation and development folders contain seed manifests, compressed per-map logs and reconstructed scores. Each indexed SHA-256 covers the saved event bundle. Wall times can vary. Replays compare events and totals after JSON conversion. The original Phase 4 replay assertion compared lists with in-memory tuples and failed. The separate comparison preserves the locked driver and every original record. See verification.json for the independent raw CSV check and figures/ for plot data.

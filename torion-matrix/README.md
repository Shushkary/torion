# TORION MATRIX I1 offline CLI

The prototype uses synthetic data only. It does not diagnose, prescribe doses,
recommend products, or merge incompatible measurements.

## Run

$env:PYTHONPATH = "E:\Matrix Liver\src"
C:\Temp\Python312-embed\python.exe -m torion --help

## Manual staging

CSV required columns:
analyte,matrix,form,unit,value,reference_lo,reference_hi,reference_policy,comparator,observed_at

Import creates only UNVERIFIED records:
C:\Temp\Python312-embed\python.exe -m torion --store data\synthetic.json import-csv --csv fixtures\synthetic\panel.csv
C:\Temp\Python312-embed\python.exe -m torion --store data\synthetic.json staging

Promotion requires a human confirmation:
C:\Temp\Python312-embed\python.exe -m torion --store data\synthetic.json verify --staging-id csv-... --verified-by reviewer-1 --confirm

Offline visit summary (facts only, PDF):
C:\Temp\Python312-embed\python.exe -m torion --store data\synthetic.json report --format pdf --output output\pdf\visit-summary.pdf

Replay requires a manifest with `schema_version`, `scope=SYNTHETIC_DEV_ONLY`,
`snapshot`, and `snapshot_sha256`:
C:\Temp\Python312-embed\python.exe -m torion replay --manifest data\synthetic-manifest.json

Generate the manifest from a local synthetic store:
C:\Temp\Python312-embed\python.exe -m torion manifest --snapshot data\synthetic.json --output data\synthetic-manifest.json

The store is marked SYNTHETIC_DEV_ONLY. Do not use real health data.

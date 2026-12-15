# Data source declaration

**Team:** BELMO  
**Project:** PHARMA GUARDIAN  
**Category:** Team-generated synthetic data  
**Date:** December 15, 2026 — submission edition 2.0.0

All operational records used by this prototype are synthetic. No real patients, customers, pharmacy staff, prescriptions, transactions, pharmacy inventories or identifiable health information are included. No consent-bearing third-party private dataset is used. Fictional reviewer alias: `demo-pharmacist`.

The generator is `guardian/seed.py`, using Python's seeded `random.Random(20261202)`. The default first-run simulation anchor is the UTC system date; the checked-in CSV export and measured evidence use the explicit anchor 2026-12-02. Reproducibility requires both the seed and anchor date. Changing the anchor shifts dates; it does not imply collection on those dates.

| Table | Scale | Fields |
|---|---:|---|
| branches | 2 | ID A/B, fictional display label |
| medicines | 200 | SKU PG-001…PG-200, fictional label, cold-chain/regulated flags, synthetic lead days |
| batches | 800 | Batch ID, SKU, branch, physical quantity, reserved quantity, expiry |
| daily demand | 72,000 | SKU, branch, date, simulated units sold; 180 days per branch/SKU |
| missions/proposals/orders/audit/inbox | Created at runtime | IDs, decisions, timestamps, evidence and synthetic administrative effects |

Demand is sampled from nonnegative rounded Gaussian daily quantities with a modest weekday effect. Three deliberate fixture families represent branch imbalance, shortage and expiry conditions. These create reproducible input conditions; **planner outputs are not stored as canned results**. Other SKUs vary with the seed. Catalog names are not real medicine strength, dose or substitution information. Cold-chain/regulated flags are synthetic safety categories, not claims about named products.

`data/synthetic/*.csv` contains the full pristine export. Runtime initialization regenerates data rather than requiring a shipped database. The generated `runtime/demand_sample.csv` is a small import fixture; the full 72,000-row export exceeds the per-request import limit and should not be uploaded as one import.

The benchmark uses held-out synthetic historical observations. It cannot establish real pharmacy prevalence, clinical validity, patient outcomes, financial savings or achieved waste reduction. Imported files must also be synthetic; the application validates structure and values but cannot prove that an uploaded file was synthetically generated. The operator is responsible for this boundary.

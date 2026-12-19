# Automated Cloud Cost & Resource Auditing Pipeline

Daily audit of unattached EBS volumes, unassociated Elastic IPs and cost spikes, written as partitioned Parquet for Athena and QuickSight.

![Architecture](docs/architecture.svg)

## Problem

Finance teams need automatic detection of cloud waste across accounts, with costs attributed and spikes flagged.

## Architecture

- A Glue Python Shell job (or any scheduled runner) calls EC2 describe APIs per account/region, builds findings and writes them to `s3://.../audit/date=YYYY-MM-DD/`.
- A Glue crawler updates the catalog; Athena views aggregate monthly waste; QuickSight shows the dashboard.
- Pure functions classify waste, estimate monthly cost from size/price tables and detect spend spikes against a trailing baseline.

| Component | Role |
|---|---|
| `audit/waste.py` | Findings for unattached volumes and unassociated EIPs with monthly cost estimate |
| `audit/spikes.py` | Daily spend spike detection |
| `terraform/` | Audit bucket, Glue database/crawler role, Athena workgroup |

## Operational challenges and how this design handles them

| Challenge | Approach |
|---|---|
| Multi-account scale | Findings include account and region columns so one table covers the organization |
| False alarms | Volumes younger than a grace period are ignored |
| Cost estimation | Price table is data, not code, and tests pin the arithmetic |

## Getting started

```bash
pip install -r requirements-dev.txt && python -m pytest
cd terraform && terraform init -backend=false && terraform validate
```

## How to prove it works

- `pytest` covers classification, grace periods, cost maths and spike detection.
- `terraform validate`.

## Layout

```
src dirs   audit
terraform/  infrastructure
tests/      unit tests
```

## License

MIT

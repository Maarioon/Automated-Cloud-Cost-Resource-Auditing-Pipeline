# Automated Cloud Cost & Resource Auditing Pipeline

> **New here? Start with the [step-by-step guide](docs/STEP-BY-STEP.md)** and the **[hands-on walkthrough](docs/WALKTHROUGH.md).** The guide walks through prerequisites, setup, building each component, deploying, verifying, troubleshooting and adapting the project to your own.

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

Full detail, with Windows and macOS/Linux commands, expected output and troubleshooting, is in the [step-by-step guide](docs/STEP-BY-STEP.md). The short version:

1. Install Git and Python 3.11+ (add Docker Desktop and Terraform if the guide's prerequisites list them).
2. Clone and enter the repo: `git clone https://github.com/Maarioon/Automated-Cloud-Cost-Resource-Auditing-Pipeline.git` then `cd` into it.
3. Create and activate a virtual environment: `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate` (macOS/Linux).
4. Install and test:

```bash
pip install -r requirements-dev.txt && python -m pytest
cd terraform && terraform init -backend=false && terraform validate
```

5. Continue with *Build and understand it, step by step* in the guide to run the stack, deploy and adapt it.

## How to prove it works

- `pytest` covers classification, grace periods, cost maths and spike detection.
- `terraform validate`.

## Layout

Every tracked file and what it is for (the step-by-step guide explains each one in depth):

| Path | What it is |
|---|---|
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `README.md` | Project overview |
| `audit/spikes.py` | Detect daily cost spikes against a trailing median. |
| `audit/waste.py` | Classify wasteful resources from EC2 describe output. |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `requirements-dev.txt` | Python dependencies |
| `terraform/main.tf` | Terraform configuration (6 resources) |
| `terraform/versions.tf` | Terraform and provider version pins |
| `tests/test_core.py` | Unit tests (3 test functions) |

## License

MIT

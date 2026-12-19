# Hands-on walkthrough: find wasted cloud spend automatically

Cloud bills creep up because of leftovers nobody remembers: a 500 GB disk from a deleted server, an Elastic IP attached to nothing, a sudden doubling of daily cost. This project finds those with small tested Python functions (`audit/waste.py`, `audit/spikes.py`) and gives you the AWS plumbing (S3 for reports, a Glue catalog, a crawler and an Athena workgroup) to query the findings with SQL.

Time: about 60 minutes. Python 3.11+ for the logic. Terraform 1.6+ and a lab AWS account for the cloud part. The audit functions take plain dictionaries, so you can test with sample data or feed them real `boto3` output.

---

## Step 1. Tests

```powershell
git clone https://github.com/Maarioon/Automated-Cloud-Cost-Resource-Auditing-Pipeline.git
cd Automated-Cloud-Cost-Resource-Auditing-Pipeline
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q
```

## Step 2. Unattached disks and idle IPs (`audit/waste.py`)

`unattached_volumes(volumes, now, grace_days=3, account, region)` looks at EC2 `describe_volumes` records and reports volumes in state `available` (not attached to anything) that are **older than the grace period**, with an estimated monthly cost: size in GB times a per-GB price by type (`gp3` 0.08, `gp2` 0.10, `io1` 0.125, `st1` 0.045, otherwise 0.10 dollars). `unassociated_eips(addresses, ...)` reports Elastic IPs with no `AssociationId` at a flat 3.65 dollars a month (the current charge for an idle public IPv4 address). Real run with three volumes on 10 December 2026:

```text
v1  available, 39 days old, 500 GB gp2  -> reported: monthly_cost 50.0
v2  available, created yesterday        -> skipped (inside the 3 day grace)
v3  in-use                              -> skipped
EIPs: e1 (no association), e2 (associated) -> reported e1 only, monthly_cost 3.65
```

The **grace period** matters: a volume that exists for an hour between "detached" and "re-attached" during a migration is not waste. The prices are hard-coded examples; check current regional prices (or use the Pricing API) before quoting savings to anyone.

To run against a real account:

```python
import boto3, datetime as dt
from audit.waste import unattached_volumes
ec2 = boto3.client("ec2", region_name="us-east-1")
vols = ec2.describe_volumes()["Volumes"]          # add pagination for big accounts
for f in unattached_volumes(vols, dt.datetime.now(dt.timezone.utc).replace(tzinfo=None), account="<id>", region="us-east-1"):
    print(f)
```

(`CreateTime` from boto3 is timezone-aware; the example strips the zone so it subtracts cleanly from the naive `now` the function expects. Use a naive-UTC `now`, or adapt the function.) This is read-only: it only lists. Deleting a volume is a separate, human-approved step; **snapshot first**.

## Step 3. Cost spikes (`audit/spikes.py`)

`spikes(daily, window=7, factor=1.5, min_abs=50.0)` flags day `i` when its cost is both more than 1.5x the **median of the previous 7 days** and at least 50 dollars above it. The median resists earlier outliers; the absolute floor stops alerts on tiny absolute changes. Real runs:

```text
[100]*10 + [160, 100, 100, 400, 100]  -> [10, 13]      day 10 (160 vs median 100) and day 13 (400)
[10]*8 + [20]                          -> []            doubled, but only 10 dollars: below the floor
[10]*8 + [80]                          -> [8]           70 dollars above baseline
```

Tune `factor` and `min_abs` to your bill; a 5-figure bill needs a larger floor. Feed it daily totals from the Cost Explorer API (`ce.get_cost_and_usage`, granularity DAILY).

## Step 4. The reporting infrastructure (`terraform/main.tf`)

| Resource | Purpose |
|---|---|
| `aws_s3_bucket.audit` (`audit-reports-<account id>`) | Where findings are written (public access blocked) |
| `aws_glue_catalog_database.audit` (`cost_audit`) | Catalog database for the findings tables |
| `aws_iam_role.crawler` (`cost-audit-crawler`) | Role the Glue crawler assumes (trust policy only in this file; attach `AWSGlueServiceRole` and S3 read on the bucket for it to work) |
| `aws_glue_crawler.audit` | Scans `s3://<bucket>/audit/` and creates tables |
| `aws_athena_workgroup.audit` (`cost-audit`) | Athena workgroup with enforced settings, results to `s3://<bucket>/athena/` |

Write findings as JSON lines or Parquet under `audit/`, run the crawler, then query:

```sql
SELECT type, count(*) AS items, sum(monthly_cost) AS wasted_per_month
FROM cost_audit.audit
GROUP BY type ORDER BY wasted_per_month DESC;
```

Deploy:

```powershell
aws sso login
cd terraform
terraform init
terraform validate
terraform plan -out tfplan
terraform apply tfplan
```

## Step 5. Make it a habit

Run the audit weekly (EventBridge schedule to a Lambda or a CI job), post the top 10 items to the owning teams, and track the total over time. Use an assume-role per member account to audit a whole organization, passing `account` and `region` so findings are attributable.

## Exercises

1. Add idle load balancers (zero requests for 7 days) and old snapshots.
2. Add a `tags` field and report owners from the `Owner` tag.
3. Add Savings Plans coverage as a new check.
4. Add rightsizing hints from CloudWatch CPU (max CPU under 10 % for 14 days).
5. Write the findings to S3 as Parquet partitioned by date.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `can't subtract offset-naive and offset-aware datetimes` | boto3 returns aware datetimes | Pass `now` with the same awareness, or strip tzinfo |
| Crawler fails with access denied | Role has no permissions | Attach the Glue service policy and S3 read |
| No tables created | No files under `audit/` yet | Write a findings file first |

## Clean up

Empty the audit bucket, `terraform destroy`.

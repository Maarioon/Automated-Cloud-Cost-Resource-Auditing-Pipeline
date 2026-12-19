"""Classify wasteful resources from EC2 describe output."""
from __future__ import annotations

import datetime as dt

GB_MONTH = {"gp3": 0.08, "gp2": 0.10, "io1": 0.125, "st1": 0.045}
EIP_MONTH = 3.65


def unattached_volumes(volumes: list[dict], now: dt.datetime, grace_days: int = 3, account: str = "", region: str = "") -> list[dict]:
    out = []
    for v in volumes:
        if v["State"] != "available":
            continue
        age = (now - v["CreateTime"]).days
        if age < grace_days:
            continue
        out.append({"account": account, "region": region, "type": "ebs", "id": v["VolumeId"], "age_days": age,
                    "monthly_cost": round(v["Size"] * GB_MONTH.get(v.get("VolumeType", "gp3"), 0.10), 2)})
    return out


def unassociated_eips(addresses: list[dict], account: str = "", region: str = "") -> list[dict]:
    return [{"account": account, "region": region, "type": "eip", "id": a["AllocationId"], "age_days": None, "monthly_cost": EIP_MONTH}
            for a in addresses if "AssociationId" not in a]

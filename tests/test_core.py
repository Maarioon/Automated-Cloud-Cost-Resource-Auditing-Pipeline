import datetime as dt

from audit.spikes import spikes
from audit.waste import unassociated_eips, unattached_volumes

NOW = dt.datetime(2026, 12, 10)


def test_volume_findings_respect_grace_and_state():
    vols = [{"VolumeId": "v1", "State": "available", "Size": 100, "VolumeType": "gp3", "CreateTime": dt.datetime(2026, 11, 1)},
            {"VolumeId": "v2", "State": "in-use", "Size": 100, "CreateTime": dt.datetime(2026, 11, 1)},
            {"VolumeId": "v3", "State": "available", "Size": 100, "CreateTime": dt.datetime(2026, 12, 9)}]
    f = unattached_volumes(vols, NOW, account="111", region="us-east-1")
    assert [(x["id"], x["monthly_cost"], x["age_days"]) for x in f] == [("v1", 8.0, 39)]


def test_eips():
    f = unassociated_eips([{"AllocationId": "a1"}, {"AllocationId": "a2", "AssociationId": "x"}])
    assert [x["id"] for x in f] == ["a1"] and f[0]["monthly_cost"] == 3.65


def test_spike_detection_ignores_noise_and_small_absolute_changes():
    base = [100.0] * 10
    assert spikes(base + [400.0]) == [10]
    assert spikes(base + [120.0]) == []                # below the 1.5x factor
    assert spikes([1.0] * 10 + [5.0]) == []            # 5x but only $4 absolute

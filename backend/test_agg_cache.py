from agg_cache import cache_get, cache_key, cache_set, cache_status


def test_cache_noops_without_redis():
    st = cache_status()
    assert st["ttl_sec"] >= 1
    key = cache_key("REV-06", {"role": "IGR-HQ", "fy": "2025-26"})
    cache_set(key, {"metric_id": "REV-06"})
    hit = cache_get(key)
    if st["enabled"]:
        assert hit["metric_id"] == "REV-06"
    else:
        assert hit is None

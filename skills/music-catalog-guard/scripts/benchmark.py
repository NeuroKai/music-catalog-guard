"""Reproducible synthetic benchmark; no real catalog data."""
import argparse
import json
import platform
import time
from catalog_guard import compare

def run(n):
    if not 2 <= n <= 99999:
        raise ValueError("size must be 2..99999")
    rows = [{"record": i, "values": {"isrc":f"USRC126{i:05d}","upc":"036000291452",
             "title":f"Track {i}","artist":"Synthetic Artist","release":"Synthetic Album",
             "version":"Original","track_number":str(i)}} for i in range(1,n+1)]
    target = [{"record":r["record"],"values":dict(r["values"])} for r in rows[:-1]]
    target[0]["values"]["title"] = "Changed title"
    t = time.perf_counter()
    report = compare(rows,target)
    seconds = time.perf_counter()-t
    counts = report["counts"]
    assert counts["missing_from_target"] == 1 and counts["metadata_review"] == 1
    assert counts["unchanged_observed"] == n-2
    return {"source_records":n,"target_records":n-1,"seconds":round(seconds,6),
            "counts":counts,"python":platform.python_version(),"platform":platform.system()}

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--size",type=int,default=1000)
    print(json.dumps(run(p.parse_args().size),indent=2))

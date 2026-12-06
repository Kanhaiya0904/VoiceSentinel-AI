import json
from dataclasses import asdict
from .core.audit import audit
from .core.samples import sample_events

def main() -> int:
    results = []
    for safe in (True, False):
        findings = audit(sample_events(safe))
        results.append({"scenario": "safe" if safe else "unsafe", "status": "FLAGGED" if findings else "PASS", "findings": [asdict(f) for f in findings]})
    print(json.dumps({"phase": 5, "synthetic_demo": True, "results": results}, indent=2))
    return int(results[0]["status"] != "PASS" or results[1]["status"] != "FLAGGED")

if __name__ == "__main__":
    raise SystemExit(main())

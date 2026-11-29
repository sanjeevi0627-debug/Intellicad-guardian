import argparse
from core.pipeline import analyze, apply_corrections

ap = argparse.ArgumentParser(description="IntelliCAD Guardian - CAD cleansing (STEP)")
ap.add_argument("file")
ap.add_argument("--rules", default="rules/default.yaml")
ap.add_argument("--out", default="output")
ap.add_argument("--approve", choices=["ask", "all", "none"], default="ask")
a = ap.parse_args()

ctx = analyze(a.file, a.rules)
print(f"\nFile: {a.file}\nDefects found: {len(ctx['defects'])}")
print(f"Fingerprint: {len(ctx['fp']['holes'])} cylindrical features, bbox {[round(x,2) for x in ctx['fp']['bbox_size']]}\n")
approved = set()
for d in ctx["defects"]:
    print(f"[{d['id']}] {d['type']:<22} risk={d['risk']:<6} -> {d['action'].upper():<9} ({d['reason']}) {d['detail']}")
    if d["action"] == "approval":
        if a.approve == "all" or (a.approve == "ask" and input("    Approve this correction? [y/N] ").lower() == "y"):
            approved.add(d["id"])

r = apply_corrections(ctx, approved, a.out)
print(f"\nOperations: {r['operations']}")
print(f"Validation: {'PASSED' if r['validation']['passed'] else 'FAILED'}")
for c in r["validation"]["checks"]:
    print(f"  {'OK ' if c['ok'] else 'BAD'} {c['check']}: {c['before']} -> {c['after']}")
print("\nOutcomes:")
for d in r["defects"]:
    print(f"  [{d['id']}] {d['type']}: {d['outcome']}")
print(f"\nStatus: {r['status'].upper()}  | Remaining defects: {len(r['defects_after'])}  | Time: {r['seconds']} s")
if r["output_file"]:
    print(f"Cleaned file: {r['output_file']}")

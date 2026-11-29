"""Evaluation: detection precision/recall, correction success, constraint preservation, time."""
import csv, json, os, time
from core.pipeline import analyze, apply_corrections

# Ground truth = defect TYPES deliberately seeded into each sample (see make_test_models.py)
GROUND_TRUTH = {
    "clean_plate":                      {"missing_product_name"},
    "defect_unsewn_faces":              {"open_shell", "missing_product_name"},
    "defect_missing_face":              {"open_shell", "missing_product_name"},
    "defect_tiny_pocket":               {"small_edge", "small_face", "missing_product_name"},
    "defect_tiny_pocket_near_hole":     {"small_edge", "small_face", "missing_product_name"},
}

rows, TP, FP, FN = [], 0, 0, 0
attempted = resolved = preserved = 0
times = []
os.makedirs("output/eval", exist_ok=True)

for name, truth in GROUND_TRUTH.items():
    path = f"samples/{name}.step"
    t0 = time.time()
    ctx = analyze(path, "rules/default.yaml")
    found = {d["type"] for d in ctx["defects"]}
    tp, fp, fn = len(found & truth), len(found - truth), len(truth - found)
    TP, FP, FN = TP + tp, FP + fp, FN + fn

    approve = {d["id"] for d in ctx["defects"] if d["action"] == "approval"}   # engineer approves all
    rep = apply_corrections(ctx, approve, "output/eval", "evaluation-script")
    times.append(time.time() - t0)

    tried = [d for d in rep["defects"] if d["outcome"] not in ("manual fix required", "awaiting/declined approval")]
    ok = [d for d in tried if d["outcome"] == "resolved"]
    attempted += len(tried)
    resolved += len(ok)
    preserved += rep["validation"]["passed"]
    rows.append({"model": name, "detected": sorted(found), "expected": sorted(truth),
                 "fixes_attempted": len(tried), "fixes_resolved": len(ok),
                 "constraints_preserved": rep["validation"]["passed"], "status": rep["status"]})

n = len(GROUND_TRUTH)
summary = {
    "models_tested": n,
    "detection_precision_%": round(100 * TP / max(TP + FP, 1), 1),
    "detection_recall_%": round(100 * TP / max(TP + FN, 1), 1),
    "correction_success_rate_%": round(100 * resolved / max(attempted, 1), 1),
    "constraint_preservation_%": round(100 * preserved / n, 1),
    "avg_processing_time_s": round(sum(times) / n, 2),
}

print("\n=== PER MODEL ===")
for r in rows:
    print(f"{r['model']:<32} detected={r['detected']}  fixed {r['fixes_resolved']}/{r['fixes_attempted']}  "
          f"constraints_ok={r['constraints_preserved']}  status={r['status']}")
print("\n=== SUMMARY (use these numbers in your report) ===")
for k, v in summary.items():
    print(f"{k:<30} {v}")

with open("output/evaluation_results.json", "w") as f:
    json.dump({"summary": summary, "models": rows}, f, indent=2)
with open("output/evaluation_results.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
print("\nSaved: output/evaluation_results.csv and .json")

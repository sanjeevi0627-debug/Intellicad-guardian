import os, time, json, yaml
from collections import Counter
from .loader import load_step, save_step, set_product_name
from .detector import detect
from .fingerprint import extract_fingerprint
from .classifier import classify
from .corrector import correct
from .validator import validate
from . import trace

BLOCKING = ("invalid_solid", "open_shell")


def load_rules(path):
    with open(path) as f:
        return yaml.safe_load(f)


def analyze(path, rules_path):
    rules = load_rules(rules_path)
    shape = load_step(path)
    defects = detect(shape, path, rules)
    reliable = not any(d["type"] in BLOCKING for d in defects)
    fp = extract_fingerprint(shape, reliable)
    return {"path": path, "rules_path": rules_path, "rules": rules, "shape": shape,
            "defects": classify(defects, fp, rules), "fp": fp, "vol_ok": reliable}


def apply_corrections(ctx, approved_ids, out_dir="output", approver="engineer"):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    rules, base = ctx["rules"], os.path.splitext(os.path.basename(ctx["path"]))[0]
    out_path = os.path.join(out_dir, f"{base}_cleaned.step")

    selected = [d for d in ctx["defects"]
                if d["action"] == "auto" or (d["action"] == "approval" and d["id"] in approved_ids)]
    types = {d["type"] for d in selected}
    geo = types - {"missing_product_name"}

    new_shape, ops = (correct(ctx["shape"], geo, rules) if geo else (ctx["shape"], []))
    save_step(new_shape, out_path)
    if "missing_product_name" in types:
        name = rules["metadata"].get("default_product_name") or base
        set_product_name(out_path, name)
        ops.append(f"Product name set to '{name}'")

    shape2 = load_step(out_path)
    after_defects = detect(shape2, out_path, rules)
    vol_ok2 = not any(d["type"] in BLOCKING for d in after_defects)
    fp2 = extract_fingerprint(shape2, vol_ok2)
    validation = validate(ctx["fp"], fp2, rules, ctx["vol_ok"] and vol_ok2)

    before_c = Counter(d["type"] for d in ctx["defects"])
    after_c = Counter(d["type"] for d in after_defects)
    status = "accepted" if validation["passed"] else "rolled_back"
    if not validation["passed"]:
        os.remove(out_path)

    sel_ids = {d["id"] for d in selected}
    for d in ctx["defects"]:
        if d["id"] in sel_ids:
            d["approved_by"] = "auto-rule" if d["action"] == "auto" else approver
            if not validation["passed"]:
                d["outcome"] = "rolled back (design intent violated)"
            elif after_c[d["type"]] == 0:
                d["outcome"] = "resolved"
            elif after_c[d["type"]] < before_c[d["type"]]:
                d["outcome"] = "partially resolved"
            else:
                d["outcome"] = "not resolved by available fixes"
        elif d["action"] == "manual":
            d["outcome"] = "manual fix required"
        else:
            d["outcome"] = "awaiting/declined approval"

    report = {"file": ctx["path"], "rules_file": ctx["rules_path"], "status": status,
              "output_file": out_path if status == "accepted" else None,
              "operations": ops, "defects": ctx["defects"], "defects_after": after_defects,
              "fingerprint_before": ctx["fp"], "fingerprint_after": fp2, "validation": validation,
              "seconds": round(time.time() - t0, 3)}
    report["trace_run_id"] = trace.log_run(report)
    with open(os.path.join(out_dir, f"{base}_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    return report

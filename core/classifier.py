import math


def _near_critical(loc, holes, zone):
    if loc is None:
        return False
    for h in holes:
        v = [loc[i] - h["center"][i] for i in range(3)]
        dot = sum(v[i] * h["dir"][i] for i in range(3))
        perp = math.sqrt(max(sum(x * x for x in v) - dot * dot, 0))
        if perp <= h["diameter"] / 2 + zone:
            return True
    return False


def classify(defects, fp, rules):
    rk = rules["risk"]
    for d in defects:
        sev = rules["severity"].get(d["type"], 0.5)
        conf = rules["confidence"].get(d["type"], 0.5)
        near = _near_critical(d["location"], fp["holes"], rk["critical_zone_mm"])
        risk = sev * (1 - 0.5 * conf) * (1.5 if near else 1.0)
        if d["type"] in rk["manual_only"]:
            action, why = "manual", "cannot be fixed automatically"
        elif d["type"] in rk["always_require_approval"]:
            action, why = "approval", "type always needs engineer approval"
        elif near:
            action, why = "approval", "near critical geometry (design-sensitive)"
        elif risk > rk["auto_fix_risk_max"]:
            action, why = "approval", "risk score above auto-fix limit"
        else:
            action, why = "auto", "low risk, high confidence"
        d.update({"severity": sev, "confidence": conf, "near_critical": near,
                  "risk": round(risk, 3), "action": action, "reason": why})
    return defects

def _close(a, b, tol):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def validate(before, after, rules, vol_ok):
    t, checks = rules["fingerprint_tolerance"], []

    def chk(name, ok, b, a):
        checks.append({"check": name, "ok": bool(ok), "before": b, "after": a})

    if vol_ok and before["volume"] is not None and after["volume"] is not None:
        dv = abs(after["volume"] - before["volume"]) / max(before["volume"], 1e-9) * 100
        chk("volume change %", dv <= t["volume_pct"], round(before["volume"], 3), round(after["volume"], 3))
    da = abs(after["area"] - before["area"]) / max(before["area"], 1e-9) * 100
    chk("surface area change %", da <= t["area_pct"], round(before["area"], 3), round(after["area"], 3))
    chk("bounding box size", _close(before["bbox_size"], after["bbox_size"], t["bbox"]),
        [round(x, 3) for x in before["bbox_size"]], [round(x, 3) for x in after["bbox_size"]])
    chk("bounding box position", _close(before["bbox_min"], after["bbox_min"], t["bbox"]),
        [round(x, 3) for x in before["bbox_min"]], [round(x, 3) for x in after["bbox_min"]])

    chk("hole/cylinder count", len(before["holes"]) == len(after["holes"]),
        len(before["holes"]), len(after["holes"]))
    unmatched = 0
    for h in before["holes"]:
        ok = any(abs(sum(x * y for x, y in zip(h["dir"], g["dir"]))) > 0.9999
                 and _close(h["center"], g["center"], t["hole_position"])
                 and abs(h["diameter"] - g["diameter"]) <= t["hole_diameter"]
                 for g in after["holes"])
        unmatched += (not ok)
    chk("hole positions & diameters preserved", unmatched == 0, f"{len(before['holes'])} holes",
        f"{unmatched} changed/missing")
    bd, ad = before["hole_distances"], after["hole_distances"]
    chk("mounting distances preserved", len(bd) == len(ad) and _close(bd, ad, t["distance"]), bd, ad)

    return {"passed": all(c["ok"] for c in checks), "checks": checks}

"""Verify the Lab 06 analyzer against hand calculations and export graphs.

Usage:
    python src/verify_lab06.py            # print the verification table
    python src/verify_lab06.py --export   # also write outputs/lab06/*.png

Checks
    * EE01-EE09 Q-points against independent hand calculations (I_DQ, V_GSQ, V_DSQ)
    * model-limit warning (EE02 with V_DD = 6 V)
    * cutoff (EE07 with V_G = 1 V < V_T = 2 V)
    * invalid JFET forward-gate request (EE01 with V_G = +1 V)
"""

from __future__ import annotations

import base64
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fet_analyzer import (  # noqa: E402
    BIAS_LABELS,
    CASES,
    CASE_CODE,
    DEVICE_LABELS,
    device_point,
    make_plots,
    solve,
)

# Independent hand calculations at the EE01-EE09 reference inputs (tolerance 0.002).
EXPECTED = {
    "EE01": (2.0, -2.0, 11.0),
    "EE02": (2.0, -2.0, 9.0),
    "EE03": (4.1270, -1.1270, 6.7460),
    "EE04": (12.5, 1.0, 8.75),
    "EE05": (2.0, -2.0, 12.0),
    "EE06": (11.2660, 0.7468, 7.1138),
    "EE07": (4.0, 4.0, 7.0),
    "EE08": (2.0, 4.0, 10.0),
    "EE09": (4.0, 4.0, 4.0),
}

EXTRA_CASES = {
    "WARN_EE02_VDD6": ("jfet", "self", dict(vdd=6, rd=2, rs=1, idss=8, vp=-4)),
    "CUTOFF_EE07_VG1": ("emosfet", "fixed", dict(vdd=15, rd=2, rs=0, vt=2, k=1, vg=1)),
    "INVALID_EE01_VG1": ("jfet", "fixed", dict(vdd=15, rd=2, rs=0, idss=8, vp=-4, vg=1)),
}


def export_plots(name: str, result: dict, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    plots = make_plots(result)
    for kind in ("transfer", "loadline"):
        data = base64.b64decode(plots[kind])
        path = os.path.join(out_dir, "{0}_{1}.png".format(name, kind))
        with open(path, "wb") as fh:
            fh.write(data)


def main() -> int:
    do_export = "--export" in sys.argv[1:]
    out_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "outputs", "lab06",
    )

    header = ("{:<5s} | {:<9s} | {:<22s} | {:>8s} | {:>8s} | {:>8s} | {:>8s} | {:<30s}").format(
        "Case", "Device", "Bias", "I_DQ mA", "V_GSQ V", "V_DSQ V", "V_D V", "Status"
    )
    print(header)
    print("-" * len(header))
    all_ok = True
    for code, preset in CASES.items():
        device = preset["device"]
        bias = preset["bias"]
        params = {k: v for k, v in preset.items() if k not in ("device", "bias")}
        r = solve(device, bias, params)
        if not r["ok"]:
            print("{:<5s} | ERROR {}".format(code, r["errors"]))
            all_ok = False
            continue
        # Re-check the device equation at the reported Q-point ...
        id_check, _ = device_point(device, r["params"], r["vgsq_V"])
        consistent = abs(id_check - r["idq_mA"]) < 1e-6 and r["status"] == "valid"
        # ... and compare against the independent hand calculation.
        exp_id, exp_vgs, exp_vds = EXPECTED[code]
        hand_ok = (
            abs(r["idq_mA"] - exp_id) < 2e-3
            and abs(r["vgsq_V"] - exp_vgs) < 2e-3
            and abs(r["vdsq_V"] - exp_vds) < 2e-3
        )
        ok = consistent and hand_ok
        all_ok = all_ok and ok
        print("{:<5s} | {:<9s} | {:<22s} | {:>8.4f} | {:>8.4f} | {:>8.4f} | {:>8.4f} | {:<30s}".format(
            code, DEVICE_LABELS[device], BIAS_LABELS[bias],
            r["idq_mA"], r["vgsq_V"], r["vdsq_V"], r["vd_V"],
            r["status"] + (" OK" if ok else " CHECK")
        ))
        if do_export and code == CASE_CODE.get((device, bias)):
            export_plots(code, r, out_dir)
    print("-" * len(header))
    print("All 9 cases match the hand calculations:", "PASS" if all_ok else "FAIL")

    print("\nModel-limit / cutoff / invalid checks")
    for name, (device, bias, params) in EXTRA_CASES.items():
        r = solve(device, bias, params)
        label = {
            "WARN_EE02_VDD6": "EE02 with V_DD = 6 V",
            "CUTOFF_EE07_VG1": "EE07 with V_G = 1 V (< V_T)",
            "INVALID_EE01_VG1": "EE01 with V_G = +1 V",
        }[name]
        print("  {:<28s} I_DQ={:.4f} mA, V_GSQ={:.4f} V, V_DSQ={:.4f} V, status={}".format(
            label, r["idq_mA"], r["vgsq_V"], r["vdsq_V"], r["status"]))
        for w in r.get("warnings", []):
            print("      WARNING:", w)
        expected_status = {
            "WARN_EE02_VDD6": "warning",
            "CUTOFF_EE07_VG1": "cutoff",
            "INVALID_EE01_VG1": "invalid",
        }[name]
        ok = r["status"] == expected_status
        all_ok = all_ok and ok
        if not ok:
            print("      CHECK: expected status", expected_status)
        if do_export:
            export_plots(name, r, out_dir)

    # Invalid input must be rejected, not silently calculated.
    r = solve("jfet", "fixed", dict(vdd=15, vp=2))
    rejected = (not r["ok"]) and any("V_P" in e for e in r.get("errors", []))
    print("  Invalid input V_P = +2 V rejected:      ", "PASS" if rejected else "FAIL")
    all_ok = all_ok and rejected

    if do_export:
        print("\nGraphs exported to:", out_dir)
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

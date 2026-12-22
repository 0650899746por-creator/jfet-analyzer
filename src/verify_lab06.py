"""Verify the Lab 06 analyzer against hand calculations and export graphs.

Usage:
    python src/verify_lab06.py            # print the verification table
    python src/verify_lab06.py --export   # also write outputs/lab06/*.png

Checks
    * EE01-EE09 Q-points and node voltages against independent hand calculations
    * model-limit warnings: EE02 with V_DD = 6 V (V_DS = 0) and V_DD = 7 V (ohmic)
    * cutoff: EE07 with V_G = 1 V < V_T = 2 V
    * invalid model limit: EE01 with V_G = +1 V (JFET forward gate)
    * input validation: invalid V_P / R_S / V_DD / K and unsupported device-bias pair
    * canonical Fixed Bias: Source grounded (R_S forced to 0, V_GS = V_G)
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

# Independent hand calculations at the EE01-EE09 reference inputs (tolerance 0.002):
# (I_DQ mA, V_GSQ V, V_DSQ V, V_G V, V_S V, V_D V)
EXPECTED = {
    "EE01": (2.0, -2.0, 11.0, -2.0, 0.0, 11.0),
    "EE02": (2.0, -2.0, 9.0, 0.0, 2.0, 11.0),
    "EE03": (4.1270, -1.1270, 6.7460, 3.0, 4.1270, 10.8730),
    "EE04": (12.5, 1.0, 8.75, 1.0, 0.0, 8.75),
    "EE05": (2.0, -2.0, 12.0, 0.0, 2.0, 14.0),
    "EE06": (11.2660, 0.7468, 7.1138, 3.0, 2.2532, 9.3670),
    "EE07": (4.0, 4.0, 7.0, 4.0, 0.0, 7.0),
    "EE08": (2.0, 4.0, 10.0, 5.0, 1.0, 11.0),
    "EE09": (4.0, 4.0, 4.0, 4.0, 0.0, 4.0),
}

EXTRA_CASES = {
    # name: (device, bias, params, label, expected_status, required warning text)
    "WARN_EE02_VDD6": (
        "jfet", "self", dict(vdd=6, rd=2, rs=1, idss=8, vp=-4),
        "EE02 with V_DD = 6 V (V_DS = 0)", "warning", "<= 0 V",
    ),
    "OHMIC_EE02_VDD7": (
        "jfet", "self", dict(vdd=7, rd=2, rs=1, idss=8, vp=-4),
        "EE02 with V_DD = 7 V (ohmic)", "warning", "ohmic/triode",
    ),
    "CUTOFF_EE07_VG1": (
        "emosfet", "fixed", dict(vdd=15, rd=2, rs=0, vt=2, k=1, vg=1),
        "EE07 with V_G = 1 V (< V_T)", "cutoff", "",
    ),
    "INVALID_EE01_VG1": (
        "jfet", "fixed", dict(vdd=15, rd=2, rs=0, idss=8, vp=-4, vg=1),
        "EE01 with V_G = +1 V", "invalid", "reverse-biased gate model",
    ),
}

INVALID_INPUTS = [
    ("V_P = +2 V", "jfet", "fixed", dict(vdd=15, vp=2), "V_P"),
    ("R_S = -1 kOhm", "jfet", "self", dict(vdd=15, rd=2, rs=-1), "R_S"),
    ("V_DD = 0 V", "jfet", "self", dict(vdd=0), "V_DD"),
    ("K = 0 mA/V^2", "emosfet", "fixed", dict(vdd=15, vt=2, k=0), "K"),
    (
        "JFET + Feedback", "jfet", "feedback",
        dict(vdd=15, rd=2, rs=0, idss=8, vp=-4), "Feedback Bias",
    ),
]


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
        # ... check node-voltage identities ...
        nodes_ok = (
            abs((r["vd_V"] - r["vs_V"]) - r["vdsq_V"]) < 1e-9
            and abs((r["vg_V"] - r["vs_V"]) - r["vgsq_V"]) < 1e-9
            and abs(r["vd_V"] - (r["params"]["vdd"] - r["idq_mA"] * r["params"]["rd"])) < 1e-9
        )
        # ... and compare against the independent hand calculation.
        exp_id, exp_vgs, exp_vds, exp_vg, exp_vs, exp_vd = EXPECTED[code]
        hand_ok = (
            abs(r["idq_mA"] - exp_id) < 2e-3
            and abs(r["vgsq_V"] - exp_vgs) < 2e-3
            and abs(r["vdsq_V"] - exp_vds) < 2e-3
            and abs(r["vg_V"] - exp_vg) < 2e-3
            and abs(r["vs_V"] - exp_vs) < 2e-3
            and abs(r["vd_V"] - exp_vd) < 2e-3
        )
        ok = consistent and nodes_ok and hand_ok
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
    for name, (device, bias, params, label, expected, warn_text) in EXTRA_CASES.items():
        r = solve(device, bias, params)
        print("  {:<34s} I_DQ={:.4f} mA, V_GSQ={:.4f} V, V_DSQ={:.4f} V, status={}".format(
            label, r["idq_mA"], r["vgsq_V"], r["vdsq_V"], r["status"]))
        for w in r.get("warnings", []):
            print("      WARNING:", w)
        text = " ".join(r.get("warnings", []))
        ok = r.get("ok") and r["status"] == expected and (warn_text in text)
        all_ok = all_ok and ok
        if not ok:
            print("      CHECK: expected status {!r} and warning containing {!r}".format(
                expected, warn_text))
        if do_export:
            export_plots(name, r, out_dir)

    print("\nInput validation / Fixed Bias model checks")
    for label, device, bias, params, needle in INVALID_INPUTS:
        r = solve(device, bias, params)
        text = " ".join(r.get("errors", []))
        ok = (r.get("ok") is False) and (needle in text)
        all_ok = all_ok and ok
        print("  reject {:<20s}: {:<48s} {}".format(
            label, r.get("errors", [""])[0][:48], "PASS" if ok else "FAIL"))

    # Fixed Bias is Source-grounded: an external R_S must not change the result.
    r = solve("jfet", "fixed", dict(vdd=15, rd=2, rs=2, idss=8, vp=-4, vg=-2))
    fixed_ok = (
        r.get("ok") is True
        and abs(r["params"]["rs"]) < 1e-12
        and abs(r["vs_V"]) < 1e-12
        and abs(r["vgsq_V"] - (-2.0)) < 1e-9
        and abs(r["vdsq_V"] - 11.0) < 1e-9
        and r["status"] == "valid"
    )
    all_ok = all_ok and fixed_ok
    print("  Fixed Bias Source grounded (R_S -> 0, V_GS = V_G):",
          "PASS" if fixed_ok else "FAIL")

    if do_export:
        print("\nGraphs exported to:", out_dir)
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

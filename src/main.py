"""Command-line interface for the JFET Analyzer (Lab 05).

Usage:
    python src/main.py transfer --idss 8 --vp -4
    python src/main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
    python src/main.py verify

Units: I_D in mA, voltages in V, resistances in kOhm (V = mA * kOhm).
"""

from __future__ import annotations

import argparse
import os
import sys

# Make imports work when the script is run as `python src/main.py ...`.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from jfet_model import drain_current, transfer_curve, validate_transfer_params
from self_bias import solve_self_bias

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _fail(message: str) -> int:
    print("ERROR: " + message)
    return 1


def cmd_transfer(args: argparse.Namespace) -> int:
    errors = validate_transfer_params(args.idss, args.vp)
    if errors:
        return _fail("; ".join(errors))

    points = transfer_curve(args.idss, args.vp, args.n)
    print("=== N-channel JFET Transfer Characteristic (Shockley) ===")
    print("I_DSS = {0:g} mA, V_P = {1:g} V".format(args.idss, args.vp))
    print("{:>10s} | {:>12s} | {:>10s}".format("V_GS (V)", "I_D (mA)", "region"))
    print("-" * 38)
    for p in points:
        print("{:>10.3f} | {:>12.4f} | {:>10s}".format(
            p["vgs_V"], p["id_mA"], p["region"]
        ))

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return _fail("matplotlib is required for the plot.")

    vgs = [p["vgs_V"] for p in points]
    ids = [p["id_mA"] for p in points]
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.plot(vgs, ids, marker="o", color="#07766e", linewidth=2)
    ax.set_xlabel("V_GS (V)")
    ax.set_ylabel("I_D (mA)")
    ax.set_title("N-channel JFET Transfer Characteristic (Shockley)")
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.axhline(0, color="grey", linewidth=0.8)
    fig.tight_layout()

    out = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("\nPlot saved to: " + out)
    print("At V_GS = 0 V, I_D = {0:.4f} mA (should equal I_DSS).".format(
        drain_current(args.idss, args.vp, 0.0)["id_mA"]
    ))
    return 0


def cmd_bias(args: argparse.Namespace) -> int:
    try:
        result = solve_self_bias(
            args.vdd, args.rd, args.rs, args.idss, args.vp
        )
    except ValueError as exc:
        return _fail(str(exc))

    print("=== N-channel JFET DC Self-Bias Q-point ===")
    print("Inputs: V_DD={0:g} V, R_D={1:g} kOhm, R_S={2:g} kOhm, "
          "I_DSS={3:g} mA, V_P={4:g} V".format(
              args.vdd, args.rd, args.rs, args.idss, args.vp
          ))
    if result["status"] == "no_valid_root":
        return _fail(result["warnings"][0])

    print("I_DQ  = {0:.4f} mA".format(result["idq_mA"]))
    print("V_GSQ = {0:.4f} V".format(result["vgsq_V"]))
    print("V_DSQ = {0:.4f} V".format(result["vdsq_V"]))
    print("V_DQ  = {0:.4f} V, V_SQ = {1:.4f} V".format(
        result["vdq_V"], result["vsq_V"]
    ))
    print("Saturation check: V_DS >= V_GS - V_P -> {0:.4f} >= {1:.4f} : {2}".format(
        result["vdsq_V"], result["vds_sat_min_V"],
        "PASS" if result["saturation_ok"] else "FAIL"
    ))
    if result["status"] == "valid":
        print("STATUS: VALID (saturation region)")
    else:
        print("STATUS: WARNING - model not applicable")
        for warning in result["warnings"]:
            print("  WARNING: " + warning)
    return 0


def _save_transfer_plot(idss: float, vp: float, out_path: str,
                        qpoint: dict | None = None,
                        title: str | None = None) -> None:
    """Plot I_D (mA) vs V_GS (V) with optional Q-point marker."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    points = transfer_curve(idss, vp, 201)
    vgs = [p["vgs_V"] for p in points]
    ids = [p["id_mA"] for p in points]

    fig, ax = plt.subplots(figsize=(7.4, 4.8))
    ax.plot(vgs, ids, color="#07766e", linewidth=2.2,
            label="Transfer curve I_D(V_GS)")
    if qpoint is not None:
        vq, iq = qpoint["vgsq_V"], qpoint["idq_mA"]
        ax.axvline(vq, color="#a7c6c3", linestyle="--", linewidth=1.1)
        ax.axhline(iq, color="#a7c6c3", linestyle="--", linewidth=1.1)
        ax.plot([vq], [iq], "o", color="#a65a2c", markersize=9,
                markeredgecolor="white", zorder=5,
                label="Q-point (V_GSQ={:.2f} V, I_DQ={:.2f} mA)".format(vq, iq))
        ax.annotate("Q", (vq, iq), textcoords="offset points", xytext=(8, 8),
                    color="#815025", fontsize=13, fontweight="bold")

    ax.set_xlabel("V_GS (V)")
    ax.set_ylabel("I_D (mA)")
    ax.set_title(title or "N-channel JFET Transfer Characteristic (Shockley)")
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.axhline(0, color="grey", linewidth=0.8)
    ax.set_xlim(min(vgs) - 0.2, 0.2)
    ax.set_ylim(-0.5, max(ids) * 1.15)
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _save_loadline_plot(idss: float, vp: float, rs: float, result: dict,
                        out_path: str) -> None:
    """Plot the self-bias graphical solution (transfer curve + bias line)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    points = transfer_curve(idss, vp, 201)
    vgs = [p["vgs_V"] for p in points]
    ids = [p["id_mA"] for p in points]
    # Self-bias line: I_D = -V_GS / R_S (through the origin, slope -1/R_S).
    line_vgs = [vp, 0.0]
    line_id = [-v / rs for v in line_vgs]

    fig, ax = plt.subplots(figsize=(7.4, 4.8))
    ax.plot(vgs, ids, color="#07766e", linewidth=2.2,
            label="Transfer curve I_D(V_GS)")
    ax.plot(line_vgs, line_id, color="#a65a2c", linewidth=2,
            label="Self-bias line I_D = -V_GS/R_S")
    vq, iq = result["vgsq_V"], result["idq_mA"]
    ax.plot([vq], [iq], "o", color="#a65a2c", markersize=9,
            markeredgecolor="white", zorder=5,
            label="Q-point (V_GSQ={:.2f} V, I_DQ={:.2f} mA)".format(vq, iq))
    ax.annotate("Q", (vq, iq), textcoords="offset points", xytext=(8, 8),
                color="#815025", fontsize=13, fontweight="bold")

    status = ("VALID (saturation)"
              if result["saturation_ok"] else "WARNING: model not applicable")
    ax.set_title("Self-Bias Graphical Solution - " + status)
    ax.set_xlabel("V_GS (V)")
    ax.set_ylabel("I_D (mA)")
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.axhline(0, color="grey", linewidth=0.8)
    ax.set_xlim(min(vgs) - 0.2, 0.2)
    ax.set_ylim(-0.5, max(max(ids), max(line_id)) * 1.15)
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def cmd_plot(args: argparse.Namespace) -> int:
    """Generate both required graphs: transfer+Q-point and self-bias load-line."""
    errors = validate_transfer_params(args.idss, args.vp)
    if errors:
        return _fail("; ".join(errors))
    try:
        result = solve_self_bias(args.vdd, args.rd, args.rs, args.idss, args.vp)
    except ValueError as exc:
        return _fail(str(exc))
    if result["status"] == "no_valid_root":
        return _fail(result["warnings"][0])

    transfer_out = os.path.abspath(args.transfer_out)
    loadline_out = os.path.abspath(args.loadline_out)
    _save_transfer_plot(
        args.idss, args.vp, transfer_out, qpoint=result,
        title="N-channel JFET Transfer Characteristic with Q-point "
              "(I_DSS={:g} mA, V_P={:g} V)".format(args.idss, args.vp),
    )
    _save_loadline_plot(args.idss, args.vp, args.rs, result, loadline_out)
    print("Transfer curve + Q-point saved to: " + transfer_out)
    print("Self-bias load-line saved to: " + loadline_out)
    print("Q-point: I_DQ={:.4f} mA, V_GSQ={:.4f} V, V_DSQ={:.4f} V, status={}".format(
        result["idq_mA"], result["vgsq_V"], result["vdsq_V"], result["status"]))
    return 0


def _record(results: list, case: str, expected: str, observed: str, passed: bool) -> None:
    results.append((case, expected, observed, "PASS" if passed else "FAIL"))


def cmd_verify(args: argparse.Namespace) -> int:
    """Reproduce the J1-J6 verification cases from docs/validation.md."""
    results: list[tuple[str, str, str, str]] = []

    # J1: V_GS = 0 -> I_D = I_DSS
    r = drain_current(8.0, -4.0, 0.0)
    _record(results, "J1", "I_D = 8 mA", "I_D = {0:.4f} mA".format(r["id_mA"]),
            abs(r["id_mA"] - 8.0) < 1e-9)

    # J2: V_GS = V_P -> cutoff
    r = drain_current(8.0, -4.0, -4.0)
    _record(results, "J2", "I_D ~ 0 (cutoff)",
            "I_D = {0:.4f} mA, region={1}".format(r["id_mA"], r["region"]),
            r["id_mA"] == 0.0 and r["region"] == "cutoff")

    # J3: V_GS = -2 -> Shockley = 2 mA
    r = drain_current(8.0, -4.0, -2.0)
    _record(results, "J3", "I_D = 2 mA",
            "I_D = {0:.4f} mA".format(r["id_mA"]),
            abs(r["id_mA"] - 2.0) < 1e-9)

    # J4: normal self-bias
    b = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
    j4_ok = (abs(b["idq_mA"] - 2.0) < 1e-6
             and abs(b["vgsq_V"] + 2.0) < 1e-6
             and abs(b["vdsq_V"] - 9.0) < 1e-6
             and b["status"] == "valid")
    _record(results, "J4", "IDQ=2mA, VGSQ=-2V, VDSQ=9V, valid",
            "IDQ={0:.4f}mA, VGSQ={1:.4f}V, VDSQ={2:.4f}V, {3}".format(
                b["idq_mA"], b["vgsq_V"], b["vdsq_V"], b["status"]), j4_ok)

    # J5: V_DD = 6 -> warning (V_DS < V_GS - V_P)
    b = solve_self_bias(6.0, 2.0, 1.0, 8.0, -4.0)
    _record(results, "J5", "WARNING (model not applicable)",
            "VDSQ={0:.4f}V, min={1:.4f}V, {2}".format(
                b["vdsq_V"], b["vds_sat_min_V"], b["status"]),
            b["status"] == "warning" and not b["saturation_ok"])

    # J6: invalid parameters are rejected
    j6_ok = True
    try:
        drain_current(8.0, 4.0, -1.0)  # V_P >= 0
        j6_ok = False
    except ValueError:
        pass
    try:
        drain_current(8.0, -4.0, 1.0)  # V_GS > 0
        j6_ok = False
    except ValueError:
        pass
    _record(results, "J6", "ValueError for V_P>=0 and V_GS>0",
            "both raised ValueError", j6_ok)

    print("=== Verification cases (J1-J6) ===")
    print("{:<5s} | {:<38s} | {:<52s} | {:>4s}".format(
        "Case", "Expected", "Observed", "Result"))
    print("-" * 108)
    for case, expected, observed, verdict in results:
        print("{:<5s} | {:<38s} | {:<52s} | {:>4s}".format(
            case, expected, observed, verdict))
    all_ok = all(v == "PASS" for _, _, _, v in results)
    print("-" * 108)
    print("TOTAL: {0}/{1} PASS".format(
        sum(1 for *_, v in results if v == "PASS"), len(results)))
    return 0 if all_ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="N-channel JFET DC analyzer")
    sub = parser.add_subparsers(dest="command", required=True)

    p_transfer = sub.add_parser("transfer", help="print transfer data and save plot")
    p_transfer.add_argument("--idss", type=float, default=8.0, help="I_DSS in mA")
    p_transfer.add_argument("--vp", type=float, default=-4.0, help="V_P (negative) in V")
    p_transfer.add_argument("--n", type=int, default=11, help="number of sample points")
    p_transfer.add_argument("--output", default=os.path.join(ROOT, "outputs", "transfer_curve.png"),
                            help="path of the PNG plot")
    p_transfer.set_defaults(func=cmd_transfer)

    p_bias = sub.add_parser("bias", help="solve the DC self-bias Q-point")
    p_bias.add_argument("--vdd", type=float, default=15.0)
    p_bias.add_argument("--rd", type=float, default=2.0, help="R_D in kOhm")
    p_bias.add_argument("--rs", type=float, default=1.0, help="R_S in kOhm")
    p_bias.add_argument("--idss", type=float, default=8.0)
    p_bias.add_argument("--vp", type=float, default=-4.0)
    p_bias.set_defaults(func=cmd_bias)

    p_plot = sub.add_parser(
        "plot", help="save transfer+Q-point and self-bias load-line graphs")
    p_plot.add_argument("--idss", type=float, default=8.0)
    p_plot.add_argument("--vp", type=float, default=-4.0)
    p_plot.add_argument("--vdd", type=float, default=15.0)
    p_plot.add_argument("--rd", type=float, default=2.0, help="R_D in kOhm")
    p_plot.add_argument("--rs", type=float, default=1.0, help="R_S in kOhm")
    p_plot.add_argument("--transfer-out",
                        default=os.path.join(ROOT, "outputs", "transfer_curve.png"))
    p_plot.add_argument("--loadline-out",
                        default=os.path.join(ROOT, "outputs", "self_bias_loadline.png"))
    p_plot.set_defaults(func=cmd_plot)

    p_verify = sub.add_parser("verify", help="run verification cases J1-J6")
    p_verify.set_defaults(func=cmd_verify)

    return parser


def main() -> int:
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

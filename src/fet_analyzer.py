"""Generalized N-channel FET DC bias & Q-point analyzer (Lab 06).

Device families:
    'jfet'     N-channel JFET              -> Shockley, V_GS <= 0 only
    'dmosfet'  N-channel depletion MOSFET  -> Shockley, V_GS may be +/0/-
    'emosfet'  N-channel enhancement MOSFET-> I_D = K (V_GS - V_T)^2

Bias methods:
    'fixed'    V_GS = V_G - I_D R_S   (V_G from a gate supply)
    'self'     V_G = 0                -> V_GS = -I_D R_S
    'divider'  V_G = V_DD R2/(R1+R2)  -> V_GS = V_G - I_D R_S
    'feedback' Gate tied to Drain     -> V_GS = V_DD - I_D (R_D + R_S)

Units: voltage V, resistance kOhm, current mA, K in mA/V^2.
"""

from __future__ import annotations

import base64
import io
import math
import threading

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

_PLOT_LOCK = threading.Lock()

DEVICES = ("jfet", "dmosfet", "emosfet")
DEVICE_LABELS = {"jfet": "JFET", "dmosfet": "d-MOSFET", "emosfet": "e-MOSFET"}
BIASES = ("fixed", "self", "divider", "feedback")
BIAS_LABELS = {
    "fixed": "Fixed Bias",
    "self": "Self-Bias",
    "divider": "Voltage-Divider Bias",
    "feedback": "Feedback Bias",
}

# Device-bias combinations required by EE01-EE09.
SUPPORTED = (
    ("jfet", "fixed"),
    ("jfet", "self"),
    ("jfet", "divider"),
    ("dmosfet", "fixed"),
    ("dmosfet", "self"),
    ("dmosfet", "divider"),
    ("emosfet", "fixed"),
    ("emosfet", "divider"),
    ("emosfet", "feedback"),
)
CASE_CODE = {combo: "EE%02d" % (i + 1) for i, combo in enumerate(SUPPORTED)}

DEFAULTS = dict(
    vdd=15.0, rd=2.0, rs=1.0, r1=400.0, r2=100.0,
    vg=0.0, idss=8.0, vp=-4.0, vt=2.0, k=1.0,
)

# Reference parameter sets (V, kOhm, mA, mA/V^2).
CASES = {
    "EE01": dict(device="jfet", bias="fixed", vdd=15, rd=2, rs=0, idss=8, vp=-4, vg=-2),
    "EE02": dict(device="jfet", bias="self", vdd=15, rd=2, rs=1, idss=8, vp=-4),
    "EE03": dict(device="jfet", bias="divider", vdd=15, rd=1, rs=1, idss=8, vp=-4, r1=400, r2=100),
    "EE04": dict(device="dmosfet", bias="fixed", vdd=15, rd=0.5, rs=0, idss=8, vp=-4, vg=1),
    "EE05": dict(device="dmosfet", bias="self", vdd=15, rd=0.5, rs=1, idss=8, vp=-4),
    "EE06": dict(device="dmosfet", bias="divider", vdd=15, rd=0.5, rs=0.2, idss=8, vp=-4, r1=400, r2=100),
    "EE07": dict(device="emosfet", bias="fixed", vdd=15, rd=2, rs=0, vt=2, k=1, vg=4),
    "EE08": dict(device="emosfet", bias="divider", vdd=15, rd=2, rs=0.5, vt=2, k=0.5, r1=200, r2=100),
    "EE09": dict(device="emosfet", bias="feedback", vdd=12, rd=2, rs=0, vt=2, k=1),
}


def normalize(params: dict) -> dict:
    """Fill defaults and coerce all known parameters to float."""
    out = dict(DEFAULTS)
    for key in DEFAULTS:
        value = params.get(key)
        if value is None or value == "":
            continue
        try:
            out[key] = float(value)
        except (TypeError, ValueError):
            pass
    return out


def validate(device: str, bias: str, p: dict) -> list[str]:
    errors: list[str] = []
    if device not in DEVICES:
        errors.append("Unknown device family: {0}".format(device))
    if bias not in BIASES:
        errors.append("Unknown bias method: {0}".format(bias))
    if device in DEVICES and bias in BIASES and (device, bias) not in SUPPORTED:
        errors.append(
            "{0} is not a standard {1} circuit in EE01-EE09.".format(
                BIAS_LABELS[bias], DEVICE_LABELS[device]
            )
        )
    if p["vdd"] <= 0:
        errors.append("V_DD must be > 0 V.")
    if p["rd"] < 0:
        errors.append("R_D must be >= 0 kOhm.")
    if p["rs"] < 0:
        errors.append("R_S must be >= 0 kOhm.")
    if device in ("jfet", "dmosfet"):
        if p["idss"] <= 0:
            errors.append("I_DSS must be > 0 mA.")
        if p["vp"] >= 0:
            errors.append("V_P must be < 0 V for an N-channel device.")
    else:
        if p["vt"] <= 0:
            errors.append("V_T must be > 0 V for an N-channel e-MOSFET.")
        if p["k"] <= 0:
            errors.append("K must be > 0 mA/V^2.")
    if bias == "divider" and (p["r1"] <= 0 or p["r2"] <= 0):
        errors.append("R1 and R2 must be > 0 kOhm for voltage-divider bias.")
    if bias == "feedback" and (p["rd"] + p["rs"]) <= 0:
        errors.append("Feedback bias needs R_D + R_S > 0 kOhm.")
    return errors


def device_point(device: str, p: dict, vgs: float) -> tuple[float, str]:
    """Return (I_D in mA, region) for a given V_GS."""
    if device in ("jfet", "dmosfet"):
        vp = p["vp"]
        if vgs <= vp:
            return 0.0, "cutoff"
        id_ma = p["idss"] * (1.0 - vgs / vp) ** 2
        if device == "jfet" and vgs > 0:
            return id_ma, "out_of_range"
        return id_ma, "active"
    vt = p["vt"]
    if vgs <= vt:
        return 0.0, "cutoff"
    return p["k"] * (vgs - vt) ** 2, "active"


def gate_voltage_at_zero(bias: str, p: dict) -> float:
    """V_GS at I_D = 0 for the bias network (the intercept of the bias line)."""
    if bias == "fixed":
        return p["vg"]
    if bias == "self":
        return 0.0
    if bias == "divider":
        return p["vdd"] * p["r2"] / (p["r1"] + p["r2"])
    return p["vdd"]  # feedback: gate sits at the drain node


def effective_resistance(bias: str, p: dict) -> float:
    """Slope term R_eff so that V_GS = V_G0 - I_D * R_eff."""
    if bias == "fixed":
        return 0.0  # Fixed bias in EE01/04/07: Source grounded, V_GS = V_G
    if bias == "feedback":
        return p["rd"] + p["rs"]
    return p["rs"]


def solve(device: str, bias: str, params: dict) -> dict:
    """Solve the DC operating point. Returns a structured result dict."""
    p = normalize(params)
    errors = validate(device, bias, p)
    if errors:
        return {
            "ok": False,
            "device": device,
            "bias": bias,
            "params": p,
            "errors": errors,
        }
    if bias == "fixed":
        # Canonical Fixed Bias (EE01/04/07): Source grounded -> V_GS = V_G, V_S = 0.
        p["rs"] = 0.0

    vg0 = gate_voltage_at_zero(bias, p)
    reff = effective_resistance(bias, p)
    vlo = p["vp"] if device in ("jfet", "dmosfet") else p["vt"]

    if reff == 0:
        vgsq = vg0
        idq, region = device_point(device, p, vgsq)
    else:
        vhi = vg0
        if vhi <= vlo:
            vgsq = vhi
            idq, region = device_point(device, p, vgsq)
        else:
            flo = device_point(device, p, vlo)[0] - (vg0 - vlo) / reff
            fhi = device_point(device, p, vhi)[0] - (vg0 - vhi) / reff
            if flo > 0 or fhi < 0:
                return {
                    "ok": False, "device": device, "bias": bias, "params": p,
                    "errors": ["No physical root: the bias line does not cross the "
                               "device transfer curve in the valid region."],
                }
            for _ in range(300):
                vmid = 0.5 * (vlo + vhi)
                fmid = device_point(device, p, vmid)[0] - (vg0 - vmid) / reff
                if abs(fmid) < 1e-12 or (vhi - vlo) < 1e-12:
                    vlo = vhi = vmid
                    break
                if (flo < 0) == (fmid < 0):
                    vlo, flo = vmid, fmid
                else:
                    vhi = vmid
            vgsq = 0.5 * (vlo + vhi)
            idq, region = device_point(device, p, vgsq)

    if region == "cutoff":
        idq = 0.0
        vgsq = vg0

    vs = idq * p["rs"]
    vd = p["vdd"] - idq * p["rd"]
    vds = p["vdd"] - idq * (p["rd"] + p["rs"])

    if bias == "feedback":
        vg = vd
    elif bias == "divider":
        vg = p["vdd"] * p["r2"] / (p["r1"] + p["r2"])
    elif bias == "self":
        vg = 0.0
    else:
        vg = p["vg"]

    if device in ("jfet", "dmosfet"):
        vds_min = vgsq - p["vp"]
    else:
        vds_min = vgsq - p["vt"]

    warnings: list[str] = []
    if region == "cutoff":
        status = "cutoff"
    elif region == "out_of_range":
        status = "invalid"
        warnings.append(
            "V_GS = {0:.3f} V > 0 V is outside the reverse-biased gate model "
            "of a JFET; this is not a valid Q-point.".format(vgsq)
        )
        if vds <= 0:
            warnings.append(
                "V_DS = {0:.3f} V <= 0 V: the supply/resistors cannot support "
                "this operating point.".format(vds)
            )
    elif vds <= 0:
        status = "warning"
        warnings.append(
            "V_DS = {0:.3f} V <= 0 V: the supply/resistors cannot support this "
            "operating point.".format(vds)
        )
    elif vds < vds_min - 1e-9:
        status = "warning"
        vth_name = "V_P" if device in ("jfet", "dmosfet") else "V_T"
        warnings.append(
            "V_DS = {0:.3f} V < V_GS - {2} = {1:.3f} V: device is in the "
            "ohmic/triode region; the saturation model is not applicable.".format(
                vds, vds_min, vth_name
            )
        )
    else:
        status = "valid"

    labels = {
        "valid": "MODEL VALID (saturation)",
        "warning": "WARNING: model not applicable",
        "cutoff": "CUTOFF (I_D approx 0)",
        "invalid": "INVALID (model/region)",
    }

    return {
        "ok": True,
        "device": device,
        "bias": bias,
        "case": CASE_CODE.get((device, bias), ""),
        "params": p,
        "idq_mA": idq,
        "vgsq_V": vgsq,
        "vdsq_V": vds,
        "vg_V": vg,
        "vs_V": vs,
        "vd_V": vd,
        "vds_min_V": vds_min,
        "region": region,
        "status": status,
        "status_label": labels[status],
        "warnings": warnings,
        "vg0_V": vg0,
        "reff_kohm": reff,
    }


def device_curve(device: str, p: dict, vgs_values: list[float]) -> list[float]:
    return [device_point(device, p, v)[0] for v in vgs_values]


def _fig_to_base64(fig) -> str:
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=120, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def _transfer_window(device: str, p: dict, vgsq: float, idq: float) -> tuple[float, float, float]:
    """Choose a V_GS / I_D window that keeps the Q-point clearly readable."""
    knee = p["vp"] if device in ("jfet", "dmosfet") else p["vt"]
    y_max = max(idq * 1.7, idq + 0.5)

    if device in ("jfet", "dmosfet"):
        # V_GS at which the Shockley curve reaches y_max
        v_at_top = p["vp"] * (1.0 - math.sqrt(y_max / p["idss"]))
    else:
        v_at_top = p["vt"] + math.sqrt(y_max / p["k"])

    x_min = min(knee - 0.4, vgsq - 0.35)
    x_max = max(v_at_top, vgsq) + 0.35
    if device == "jfet" and vgsq <= 0.15:
        # Never show the forward-biased gate region as a normal operating area.
        x_max = min(x_max, 0.5)
        x_max = max(x_max, vgsq + 0.1)
    return x_min, x_max, y_max


def make_plots(result: dict) -> dict:
    """Render the two required engineering graphs and return base64 PNGs."""
    if not result.get("ok"):
        return {"transfer": "", "loadline": ""}

    device = result["device"]
    bias = result["bias"]
    p = result["params"]
    idq = result["idq_mA"]
    vgsq = result["vgsq_V"]
    vdsq = result["vdsq_V"]
    vg0 = result["vg0_V"]
    reff = result["reff_kohm"]
    status = result["status"]
    case = result.get("case") or ""
    tag = (" ({0})".format(case) if case else "")

    x_min, x_max, y_max = _transfer_window(device, p, vgsq, idq)
    y_top = y_max * 1.10

    n = 240
    xs = [x_min + (x_max - x_min) * i / (n - 1) for i in range(n)]
    ys = device_curve(device, p, xs)

    with _PLOT_LOCK:
        # ---- Graph A: Transfer characteristic x bias line ----
        fig_a, ax = plt.subplots(figsize=(5.8, 3.8))
        if device == "jfet" and x_max > 0:
            ax.axvspan(0, x_max, color="#f6c9c9", alpha=0.45, zorder=0,
                       label="V_GS > 0: outside JFET gate model")
        ax.plot(xs, ys, color="#087d87", linewidth=2.6,
                label="Device transfer")
        if reff > 0:
            line_x = [x for x in xs if (vg0 - x) / reff >= -1e-9]
            line_y = [(vg0 - x) / reff for x in line_x]
            ax.plot(line_x, line_y, color="#bd7332", linewidth=2.4,
                    label="Bias line")
        else:
            ax.axvline(vg0, color="#bd7332", linewidth=2.4, label="Bias line")
        ax.axvline(vgsq, color="#8095a2", linestyle="--", linewidth=1.0)
        ax.axhline(idq, color="#8095a2", linestyle="--", linewidth=1.0)
        ax.plot([vgsq], [idq], "o", color="#103658", markersize=8,
                markeredgecolor="white", markeredgewidth=2, zorder=5,
                label="Q (V_GSQ={:.2f} V, I_DQ={:.2f} mA)".format(vgsq, idq))
        ax.annotate("Q", xy=(vgsq, idq), xytext=(8, 8), textcoords="offset points",
                    fontsize=9, fontweight="bold", color="#103658")
        ax.set_xlabel("V_GS (V)")
        ax.set_ylabel("I_D (mA)")
        ax.set_title("A · Transfer Curve × Bias Line" + tag)
        ax.set_xlim(x_min, x_max)
        ax.set_ylim(-0.05 * y_top, y_top)
        ax.grid(True, linestyle="--", alpha=0.45)
        ax.axhline(0, color="grey", linewidth=0.8)
        ax.legend(fontsize=7.0, loc="best")
        fig_a.tight_layout()
        transfer_png = _fig_to_base64(fig_a)

        # ---- Graph B: DC drain load line ----
        fig_b, bx = plt.subplots(figsize=(5.8, 3.8))
        rsum = p["rd"] + p["rs"]
        y_b = max(idq * 1.7, idq + 1.0)
        if rsum > 0:
            intercept = p["vdd"] / rsum
            if intercept <= max(idq * 5.0, idq + 1.0):
                y_b = max(y_b, intercept)
        y_b_top = y_b * 1.08
        x_b_top = max(p["vdd"], vdsq, 1.0) * 1.05
        x_b_lo = 0.0
        if status in ("warning", "invalid") and vdsq < 0:
            # Keep an out-of-range Q-point visible so the warning is self-evident.
            x_b_lo = vdsq * 1.2

        threshold = result["vds_min_V"]
        if result["region"] != "cutoff" and 0 < threshold < x_b_top:
            bx.axvspan(0, threshold, color="#f8e3cf", alpha=0.55, zorder=0,
                       label="Ohmic / triode region")
            bx.axvline(threshold, color="#bd7332", linestyle=":", linewidth=1.3)

        if rsum > 0:
            bx.plot([0, p["vdd"]], [p["vdd"] / rsum, 0.0],
                    color="#4a6c9f", linewidth=2.6, label="DC load line")
        else:
            bx.axvline(p["vdd"], color="#4a6c9f", linewidth=2.6,
                       label="DC load line")
        bx.axvline(vdsq, color="#8095a2", linestyle="--", linewidth=1.0)
        bx.axhline(idq, color="#8095a2", linestyle="--", linewidth=1.0)
        bx.plot([vdsq], [idq], "o", color="#103658", markersize=8,
                markeredgecolor="white", markeredgewidth=2, zorder=5,
                label="Q (V_DSQ={:.2f} V, I_DQ={:.2f} mA)".format(vdsq, idq))
        bx.annotate("Q", xy=(vdsq, idq), xytext=(8, 8), textcoords="offset points",
                    fontsize=9, fontweight="bold", color="#103658")
        bx.set_xlabel("V_DS (V)")
        bx.set_ylabel("I_D (mA)")
        bx.set_title("B · DC Drain Load Line + Q" + tag)
        bx.set_xlim(x_b_lo, x_b_top)
        bx.set_ylim(-0.05 * y_b_top, y_b_top)
        bx.grid(True, linestyle="--", alpha=0.45)
        bx.axhline(0, color="grey", linewidth=0.8)
        bx.legend(fontsize=7.0, loc="best")
        fig_b.tight_layout()
        loadline_png = _fig_to_base64(fig_b)

    return {"transfer": transfer_png, "loadline": loadline_png}


def describe(result: dict) -> dict:
    """Human-readable equation strings and operating-region check for the UI."""
    if not result.get("ok"):
        return {"device": "", "bias": "", "nodes": "", "region": ""}
    device = result["device"]
    bias = result["bias"]
    p = result["params"]
    status = result["status"]
    idq = result["idq_mA"]
    vgsq = result["vgsq_V"]
    vdsq = result["vdsq_V"]

    if device in ("jfet", "dmosfet"):
        device_eq = "I_D (mA) = I_DSS (mA) · (1 − V_GS (V)/V_P (V))²  =  {0:g} · (1 − V_GS/({1:g}))²".format(
            p["idss"], p["vp"])
        vth_symbol = "V_P"
        vth = p["vp"]
        overdrive = vgsq - p["vp"]
        overdrive_txt = "V_GSQ − V_P = {0:.3f} − ({1:g}) = {2:.3f} V".format(
            vgsq, p["vp"], overdrive)
    else:
        device_eq = "I_D (mA) = K (mA/V²) · (V_GS (V) − V_T (V))²  =  {0:g} · (V_GS − {1:g})²".format(
            p["k"], p["vt"])
        vth_symbol = "V_T"
        vth = p["vt"]
        overdrive = vgsq - p["vt"]
        overdrive_txt = "V_GSQ − V_T = {0:.3f} − {1:g} = {2:.3f} V".format(
            vgsq, p["vt"], overdrive)

    if bias == "fixed":
        bias_eq = "V_GS (V) = V_G (V) = {0:g} V  (Fixed Bias: Source grounded, R_S = 0)".format(p["vg"])
    elif bias == "self":
        bias_eq = ("V_G = 0 V (gate referenced to ground through R_G, I_G = 0) ; "
                   "V_GS (V) = −I_D (mA)·R_S (kΩ) = −I_D·{0:g}".format(p["rs"]))
    elif bias == "divider":
        vg = p["vdd"] * p["r2"] / (p["r1"] + p["r2"])
        bias_eq = ("V_G (V) = V_DD (V)·R2 (kΩ)/(R1+R2) (kΩ) = {0:g}·{1:g}/({2:g}+{1:g}) = {3:.3f} V ; "
                   "V_GS (V) = V_G (V) − I_D (mA)·R_S (kΩ) = {3:.3f} − I_D·{4:g}".format(
                       p["vdd"], p["r2"], p["r1"], vg, p["rs"]))
    else:
        bias_eq = ("V_G (V) = V_D (V) (gate tied to drain through R_G, I_G = 0) ; "
                   "V_GS (V) = V_DD (V) − I_D (mA)·[R_D+R_S] (kΩ) = {0:g} − I_D·{1:g}".format(
                       p["vdd"], p["rd"] + p["rs"]))

    nodes = ("V_G = {0:.3f} V, V_S = {1:.3f} V, V_D = {2:.3f} V, "
             "V_GS = {3:.3f} V, V_DS = {4:.3f} V".format(
                 result["vg_V"], result["vs_V"], result["vd_V"], vgsq, vdsq))

    if status == "cutoff":
        region = ("{0} = {1:.3f} V ≤ {2} = {3:g} V → CUTOFF: device is off, "
                  "I_DQ ≈ 0 mA (saturation equation not used).".format(
                      "V_GSQ", vgsq, vth_symbol, vth))
    elif status == "invalid":
        region = ("V_GSQ = {0:.3f} V > 0 V → outside the reverse-biased N-JFET "
                  "gate model (INVALID result).".format(vgsq))
    elif status == "valid":
        region = ("Saturation: V_DS = {0:.3f} V ≥ {1} → model VALID.".format(
            vdsq, overdrive_txt))
    else:
        if vdsq <= 0:
            region = ("V_DS = {0:.3f} V ≤ 0 V: the supply and resistors cannot "
                      "support this Q-point → WARNING, result not certified.".format(vdsq))
        else:
            region = ("V_DS = {0:.3f} V < {1} → ohmic/triode region: the "
                      "saturation model is not applicable (WARNING, result not certified).".format(
                          vdsq, overdrive_txt))

    return {"device": device_eq, "bias": bias_eq, "nodes": nodes, "region": region}

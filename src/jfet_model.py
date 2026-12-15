"""N-channel JFET DC transfer model (Shockley equation).

Unit convention used consistently across this project:
    current     -> mA
    voltage     -> V
    resistance  -> kOhm
Therefore  V = mA * kOhm  and no conversion factor is needed.
"""

from __future__ import annotations


def validate_transfer_params(idss: float, vp: float) -> list[str]:
    """Return a list of validation errors for transfer-model inputs."""
    errors: list[str] = []
    if idss <= 0:
        errors.append("I_DSS must be > 0 mA (got {0}).".format(idss))
    if vp >= 0:
        errors.append(
            "V_P must be < 0 V for an N-channel JFET (got {0}). "
            "Use the signed V_GS(off), not its magnitude.".format(vp)
        )
    return errors


def classify_region(vgs: float, vp: float) -> str:
    """Classify V_GS relative to V_P.

    Returns one of: 'cutoff', 'active', 'out_of_range'.
    """
    if vgs > 0:
        return "out_of_range"
    if vgs <= vp:
        return "cutoff"
    return "active"


def drain_current(idss: float, vp: float, vgs: float) -> dict:
    """Compute I_D at a single V_GS using the Shockley model.

    Raises ValueError for invalid parameters or out-of-range V_GS.
    Returns a dict with current (mA), V_GS (V), region and a note.
    """
    errors = validate_transfer_params(idss, vp)
    if errors:
        raise ValueError("; ".join(errors))
    if vgs > 0:
        raise ValueError(
            "V_GS = {0} V > 0 V is outside Lab 5 scope "
            "(the gate-channel junction would forward bias).".format(vgs)
        )

    region = classify_region(vgs, vp)
    if region == "cutoff":
        id_ma = 0.0
    else:
        id_ma = idss * (1.0 - vgs / vp) ** 2

    notes = {
        "active": "Shockley model, V_P <= V_GS <= 0",
        "cutoff": "V_GS <= V_P, I_D ~ 0 (cutoff)",
        "out_of_range": "V_GS > 0 not supported",
    }
    return {
        "vgs_V": vgs,
        "id_mA": id_ma,
        "region": region,
        "note": notes[region],
    }


def transfer_curve(idss: float, vp: float, n: int = 11) -> list[dict]:
    """Sample n points evenly from V_GS = V_P (inclusive) to 0 V (inclusive)."""
    if n < 2:
        raise ValueError("n must be >= 2")
    errors = validate_transfer_params(idss, vp)
    if errors:
        raise ValueError("; ".join(errors))

    step = (0.0 - vp) / (n - 1)
    points = []
    for i in range(n):
        vgs = 0.0 if i == n - 1 else vp + i * step
        points.append(drain_current(idss, vp, vgs))
    return points

"""N-channel JFET DC self-bias Q-point solver.

Unit convention: mA, kOhm, V  (so V = mA * kOhm).
Gate is grounded (V_G ~ 0) and I_G ~ 0, hence V_GS = -I_D * R_S.
"""

from __future__ import annotations

from jfet_model import validate_transfer_params


def _shockley_id(idss: float, vp: float, vgs: float) -> float:
    """I_D (mA) from Shockley, valid for V_P <= V_GS <= 0."""
    return idss * (1.0 - vgs / vp) ** 2


def _bias_residual(vgs: float, idss: float, vp: float, rs: float) -> float:
    """Residual to zero: I_D(Shockley) - I_D(self-bias) = I_D + vgs/rs.

    At vgs = V_P   -> residual = 0 + V_P/R_S < 0
    At vgs = 0     -> residual = I_DSS > 0
    The function is strictly increasing on [V_P, 0], so the root is unique
    and is the physical root (V_P <= V_GS <= 0).
    """
    return _shockley_id(idss, vp, vgs) + vgs / rs


def _validate_bias_inputs(vdd: float, rd: float, rs: float,
                          idss: float, vp: float) -> list[str]:
    errors = validate_transfer_params(idss, vp)
    if vdd <= 0:
        errors.append("V_DD must be > 0 V (got {0}).".format(vdd))
    if rd <= 0:
        errors.append("R_D must be > 0 kOhm (got {0}).".format(rd))
    if rs <= 0:
        errors.append("R_S must be > 0 kOhm (got {0}).".format(rs))
    return errors


def solve_self_bias(vdd: float, rd: float, rs: float, idss: float, vp: float,
                    tol: float = 1e-10, max_iter: int = 200) -> dict:
    """Solve the DC self-bias Q-point by bisection on V_GS in [V_P, 0]."""
    errors = _validate_bias_inputs(vdd, rd, rs, idss, vp)
    if errors:
        raise ValueError("; ".join(errors))

    lo, hi = vp, 0.0
    flo = _bias_residual(lo, idss, vp, rs)
    fhi = _bias_residual(hi, idss, vp, rs)
    if flo > 0 or fhi < 0:
        return {
            "status": "no_valid_root",
            "warnings": ["No root of I_D(Shockley) = -V_GS/R_S in [V_P, 0]."],
        }

    for _ in range(max_iter):
        mid = (lo + hi) / 2.0
        fmid = _bias_residual(mid, idss, vp, rs)
        if abs(fmid) < tol or (hi - lo) / 2.0 < tol:
            lo = hi = mid
            break
        if (flo <= 0) == (fmid <= 0):
            lo, flo = mid, fmid
        else:
            hi = mid

    vgsq = (lo + hi) / 2.0
    idq = -vgsq / rs                       # self-bias relation V_GS = -I_D R_S
    vsq = idq * rs
    vdq = vdd - idq * rd
    vdsq = vdd - idq * (rd + rs)
    vds_sat_min = vgsq - vp               # saturation: V_DS >= V_GS - V_P
    saturation_ok = vdsq >= vds_sat_min

    warnings: list[str] = []
    if not saturation_ok:
        warnings.append(
            "Model not applicable: V_DS = {:.3f} V < V_GS - V_P = {:.3f} V "
            "(device is in the ohmic/triode region, not saturation).".format(
                vdsq, vds_sat_min
            )
        )
    if vdsq <= 0:
        warnings.append(
            "V_DS <= 0 V: the supply/resistors cannot support this operating point."
        )

    return {
        "idq_mA": idq,
        "vgsq_V": vgsq,
        "vdsq_V": vdsq,
        "vdq_V": vdq,
        "vsq_V": vsq,
        "vds_sat_min_V": vds_sat_min,
        "saturation_ok": saturation_ok,
        "status": "valid" if saturation_ok else "warning",
        "warnings": warnings,
    }

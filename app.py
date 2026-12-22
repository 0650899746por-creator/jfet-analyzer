"""FET Bias & Q-Point Analyzer - Flask web application (Lab 06).

Run:
    python app.py
Then open http://127.0.0.1:5000
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from flask import Flask, jsonify, render_template, request  # noqa: E402

from fet_analyzer import (  # noqa: E402
    BIAS_LABELS,
    BIASES,
    CASES,
    CASE_CODE,
    DEFAULTS,
    DEVICE_LABELS,
    DEVICES,
    SUPPORTED,
    describe,
    make_plots,
    solve,
)

app = Flask(__name__)


@app.route("/")
def index() -> str:
    combos = [
        {
            "device": device,
            "bias": bias,
            "case": CASE_CODE[(device, bias)],
            "device_label": DEVICE_LABELS[device],
            "bias_label": BIAS_LABELS[bias],
        }
        for (device, bias) in SUPPORTED
    ]
    bootstrap = {
        "devices": [
            {"value": d, "label": DEVICE_LABELS[d]} for d in DEVICES
        ],
        "biases": [
            {"value": b, "label": BIAS_LABELS[b]} for b in BIASES
        ],
        "supported": combos,
        "cases": CASES,
    }
    return render_template("index.html", bootstrap=bootstrap)


@app.route("/api/solve", methods=["POST"])
def api_solve():
    data = request.get_json(force=True, silent=True) or {}
    device = data.get("device", "jfet")
    bias = data.get("bias", "self")
    params = data.get("params", {}) or {}

    if not isinstance(params, dict):
        return jsonify({
            "ok": False, "device": device, "bias": bias,
            "errors": ["'params' must be a JSON object of numeric values."],
        })
    bad = []
    for key, value in params.items():
        if key not in DEFAULTS or value is None or value == "":
            continue
        try:
            float(value)
        except (TypeError, ValueError):
            bad.append("Parameter '{0}' must be a number (got {1!r}).".format(key, value))
    if bad:
        return jsonify({"ok": False, "device": device, "bias": bias, "errors": bad})

    result = solve(device, bias, params)
    if result.get("ok"):
        result["equations"] = describe(result)
        result["plots"] = make_plots(result)
    return jsonify(result)


@app.route("/api/cases")
def api_cases():
    return jsonify(CASES)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False)

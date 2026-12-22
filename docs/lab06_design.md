# Lab 06 — Software Design: FET Bias & Q-Point Analyzer

> เอกสารออกแบบสำหรับส่วนต่อยอดจาก Lab 05 (`src/jfet_model.py`, `src/self_bias.py`, `src/main.py` คงเดิม)

## 1. Problem Statement

นักศึกษาต้องการระบบWeb ที่ช่วยหาจุดทำงาน DC (Q-point) ของ N-channel FET ทั้ง 3 ตระกูล (`JFET`, `d-MOSFET`, `e-MOSFET`) กับวงจรไบอัส 4 แบบ (`Fixed`, `Self`, `Voltage-Divider`, `Drain-to-Gate Feedback`) ตามชุดกรณี EE01–EE09 โดย:

- แสดง `I_DQ, V_GSQ, V_DSQ` และ `V_G, V_S, V_D` พร้อมหน่วย V / kΩ / mA และ `K` เป็น mA/V²
- อธิบายสมการอุปกรณ์ สมการไบอัส และการตรวจ Operating Region
- แสดงกราฟ Transfer + Bias Line (จุดตัด = Q) และ DC Drain Load Line + Q
- ปรับพารามิเตอร์แล้ว Q-point กราฟ และ schematic เปลี่ยนตามทันที
- ไม่รายงาน `MODEL VALID` เมื่อแบบจำลองไม่ครอบคลุม (Cutoff / Ohmic / Invalid / No physical root)

## 2. Functional Requirements (FR)

- **FR-01 — Device & Bias coverage:** รองรับ 9 คู่ `(device, bias)` = EE01 JFET-Fixed, EE02 JFET-Self, EE03 JFET-Divider, EE04 d-MOSFET-Fixed, EE05 d-MOSFET-Self, EE06 d-MOSFET-Divider, EE07 e-MOSFET-Fixed, EE08 e-MOSFET-Divider, EE09 e-MOSFET-Feedback; ปฏิเสธคู่นอกเหนือจากนี้
- **FR-02 — Device model:** JFET/d-MOSFET ใช้ Shockley `I_D = I_DSS(1 − V_GS/V_P)²` (ใช้ได้เมื่อ `V_GS > V_P`; JFET ต้อง `V_GS ≤ 0`; d-MOSFET ใช้ `V_GS` บวกได้), e-MOSFET ใช้ `I_D = K(V_GS − V_T)²` เมื่อ `V_GS > V_T` และ `I_D = 0` เมื่อ `V_GS ≤ V_T` (Cutoff)
- **FR-03 — Bias relations:**
  - Fixed: `V_GS = V_G` เมื่อ Source grounded (`R_S = 0`; EE01/EE04/EE07) — ระบบบังคับ Source grounded และไม่แสดงช่อง `R_S` สำหรับ Fixed Bias
  - Self: `V_G = 0`, `V_GS = −I_D R_S`
  - Voltage-Divider: `V_G = V_DD R2/(R1+R2)`, `V_GS = V_G − I_D R_S`
  - Feedback: Gate ต่อ Drain ผ่าน `R_G` (`I_G ≈ 0` → `V_G = V_D`), `V_GS = V_DD − I_D(R_D+R_S)`; `V_S = I_D R_S`, `V_D = V_DD − I_D R_D`, `V_DS = V_DD − I_D(R_D+R_S)`
- **FR-04 — Q-point solver:** แก้สมการอุปกรณ์กับสมการไบอัสพร้อมกันด้วย bisection บนช่วง `[V_kn, V_G0]` (`V_kn = V_P` หรือ `V_T`, `V_G0` = ค่า `V_GS` เมื่อ `I_D = 0` ตามวงจร) โดยพิจารณา cutoff ก่อนและเลือก physical root ในช่วงนำกระแสเท่านั้น; รองรับกรณี `R_eff = 0` (Fixed Bias, Source grounded) แบบตรงตัว
- **FR-05 — Node voltages & region check:** คำนวณ `V_G, V_S, V_D, V_GS, V_DS` โดยทุกแรงดันอ้างอิงกราวด์วงจร (0 V) และแสดงนิยาม `V_GS = V_G − V_S`, `V_DS = V_D − V_S = V_DD − I_D(R_D+R_S)`; ตรวจ `V_DS ≥ V_GS − V_P` (JFET/d-MOSFET) หรือ `V_DS ≥ V_GS − V_T` (e-MOSFET) และตรวจ `V_DS > 0`; รายงานสถานะ `valid / warning / cutoff / invalid` พร้อมข้อความเตือนภาษาไทย/อังกฤษที่อ่านเข้าใจ
- **FR-06 — Transfer + Bias graph:** กราฟ A แกน `V_GS (V)` – `I_D (mA)` วาดเส้น Transfer ของอุปกรณ์กับ Bias line ในระบบแกนเดียวกัน แสดงจุด `Q(V_GSQ, I_DQ)` และเส้นไกด์; กรณี JFET ระบายสีช่วง `V_GS > 0` ว่าไม่อยู่ในแบบจำลองเกต reverse-biased
- **FR-07 — DC Load Line graph:** กราฟ B แกน `V_DS (V)` – `I_D (mA)` วาด DC load line จาก `(0, V_DD/(R_D+R_S))` ถึง `(V_DD, 0)` แสดง `Q(V_DSQ, I_DQ)` และระบายสี Ohmic/triode region (`0 < V_DS < V_DS(sat)`)
- **FR-08 — Web UI:** เลือก Case preset EE01–EE09, เลือก Device/Bias ที่รองรับ (เปลี่ยน Device/Bias แล้วโหลด Case อ้างอิงของคู่นั้น เพื่อให้รหัส Case ตรงกับพารามิเตอร์และผลลัพธ์), กรอก/แก้พารามิเตอร์ที่มีผลต่อวงจร (แสดงเฉพาะช่องที่เกี่ยวข้อง; Fixed Bias แสดงเฉพาะ `V_G` และซ่อน `R_S`), มีปุ่มคำนวณและปุ่ม Reset เป็น Case, แสดง error อย่างชัดเจนเมื่อ input ผิด; ปรับค่าแล้วคำนวณใหม่ให้อัตโนมัติ; สมการและค่าที่แสดงระบุหน่วยและนิยามการอ้างอิงแรงดัน
- **FR-09 — Schematic:** แสดงวงจร SVG ที่เปลี่ยนตาม Device (สัญลักษณ์ JFET / d-MOSFET / e-MOSFET ต่างกันถูกต้อง) และ Bias (ตำแหน่ง R1/R2/R_S/R_G/แหล่ง V_G/ขั้วแบตเตอรี่) พร้อมค่าตาม input ปัจจุบัน; กรณี `R_S = 0` (Fixed Bias และ EE09) วาดเป็นสายตรง Source ลงกราวด์พร้อมป้าย `R_S = 0 (source grounded)` และคำอธิบายความสัมพันธ์
- **FR-10 — Verification tooling:** มีสคริปต์ตรวจ EE01–EE09 เทียบกับการคำนวณมือ (รวม node voltages), ตรวจ Warning (รวม Ohmic ที่ `V_DS > 0`)/Cutoff/Invalid/input ผิด/Fixed Bias Source grounded และ export กราฟหลักฐานได้ (`python src/verify_lab06.py --export`)

## 3. Non-functional Requirements (NFR)

- **NFR-01 — หน่วยชัดเจน:** ใช้ `V / kΩ / mA / mA/V²` ทั้งระบบ (`V = mA × kΩ`), แสดงหน่วยทุกช่องกรอก ผลลัพธ์ กราฟ และ schematic
- **NFR-02 — Fail fast, no false success:** input ผิด/ unroutable ต้องคืน `ok = false` หรือสถานะ `warning/cutoff/invalid` และ UI เคลียร์ผลเดิม ไม่แสดงตัวเลขเดิมเป็นผลใหม่
- **NFR-03 — Physical root & region first:** ห้ามคืนรากที่อยู่นอกช่วงนำกระแส และห้ามประกาศ `MODEL VALID` ก่อนผ่านเงื่อนไข saturation
- **NFR-04 — Reproducible & minimal stack:** Python 3.12 + Flask 3 + matplotlib; ไม่ใช้ฐานข้อมูล/ngspice/บริการภายนอก; รันได้ด้วย `python app.py`
- **NFR-05 — UI responsiveness & consistency:** ค่าใน input ตรงกับ state ที่ใช้คำนวณเสมอ; คำขอที่ซ้อนกันต้องไม่ทำให้ผลเก่าทับผลใหม่; schematic อัปเดตทันทีที่แก้ค่า

## 4. Acceptance Criteria (AC)

| รหัส | Input → Expected Behavior |
|---|---|
| AC-01 | EE01: `V_DD=15, R_D=2, R_S=0, I_DSS=8, V_P=−4, V_G=−2` → `I_DQ=2.000 mA, V_GSQ=−2.000 V, V_DSQ=11.000 V`, status `valid` |
| AC-02 | EE02: `V_DD=15, R_D=2, R_S=1, I_DSS=8, V_P=−4` → `I_DQ=2.000 mA, V_GSQ=−2.000 V, V_DSQ=9.000 V`, status `valid` (กราฟ A: เส้น Shockley ตัด Self-Bias line ที่ Q; กราฟ B: Q อยู่บน load line) |
| AC-03 | EE03: `V_DD=15, R_D=1, R_S=1, I_DSS=8, V_P=−4, R1=400, R2=100` → `V_G=3.000 V`, เลือกราก `V_GSQ=−1.127 V` (ไม่ใช่ราก −8.873 V นอกช่วง), `I_DQ=4.127 mA, V_DSQ=6.746 V`, `valid` |
| AC-04 | EE04: `V_DD=15, R_D=0.5, R_S=0, I_DSS=8, V_P=−4, V_G=+1` → `I_DQ=12.500 mA, V_GSQ=1.000 V, V_DSQ=8.750 V`, `valid` (ยืนยัน d-MOSFET ทำงานที่ V_GS บวกได้) |
| AC-05 | EE05: `V_DD=15, R_D=0.5, R_S=1, I_DSS=8, V_P=−4` → `I_DQ=2.000 mA, V_GSQ=−2.000 V, V_DSQ=12.000 V`, `valid` |
| AC-06 | EE06: `V_DD=15, R_D=0.5, R_S=0.2, I_DSS=8, V_P=−4, R1=400, R2=100` → `V_G=3.000 V`, `I_DQ=11.266 mA, V_GSQ=0.7468 V, V_DSQ=7.1138 V`, `valid` |
| AC-07 | EE07: `V_DD=15, R_D=2, R_S=0, V_T=2, K=1, V_G=+4` → `I_DQ=4.000 mA, V_GSQ=4.000 V, V_DSQ=7.000 V`, `valid`; ลด `V_G=1` → `cutoff`, `I_DQ=0.000 mA, V_DSQ=15.000 V` |
| AC-08 | EE08: `V_DD=15, R_D=2, R_S=0.5, V_T=2, K=0.5, R1=200, R2=100` → `V_G=5.000 V`, `I_DQ=2.000 mA, V_GSQ=4.000 V, V_DSQ=10.000 V`, `valid` |
| AC-09 | EE09: `V_DD=12, R_D=2, R_S=0, V_T=2, K=1` → `I_DQ=4.000 mA, V_GSQ=4.000 V, V_DSQ=4.000 V`, `V_G=V_D=4.000 V`, `valid` |
| AC-10 | EE02 เปลี่ยน `R_S: 1 → 2 kΩ` → `I_DQ=1.219 mA, V_GSQ=−2.438 V, V_DSQ=10.123 V`; `V_DD: 15 → 12 V` → `I_DQ=2.000 mA, V_GSQ=−2.000 V, V_DSQ=6.000 V` (กราฟและ schematic เปลี่ยนตาม) |
| AC-11 | EE07 เปลี่ยน `V_T: 2 → 3 V` → `I_DQ=1.000 mA, V_GSQ=4.000 V, V_DSQ=13.000 V` |
| AC-12 | EE02 ที่ `V_DD=6 V` → `V_DSQ=0.000 V ≤ 0 V` → badge WARNING + ข้อความ 이유 (ไม่ใช่ MODEL VALID) |
| AC-13 | EE01 ที่ `V_G=+1 V` → badge INVALID + เตือน `V_GS > 0 V` นอกแบบจำลอง JFET และ `V_DS=−10 V` ไม่สามารถสร้างได้ |
| AC-14 | `V_P=+2 V`, `V_DD≤0`, `R_S<0`, `I_DSS≤0`, `K≤0`, `R1/R2≤0`, หรือค่าที่ไม่ใช่ตัวเลข → error ชัดเจนและไม่มีผลคำนวณ |
| AC-15 | UI ใช้งานผ่าน browser ได้ครบทั้ง 9 Case, เปลี่ยนค่าแล้ว Q/กราฟ/schematic อัปเดต, ไม่มี console error |
| AC-16 | Fixed Bias: ส่ง/ค้าง `R_S` เป็นค่าอื่น (เช่น 2 kΩ) → ระบบบังคับ `R_S = 0`, `V_S = 0`, `V_GS = V_G` และ UI ซ่อนช่อง `R_S` |
| AC-17 | EE02 ที่ `V_DD=7 V` → `V_DSQ=1.000 V > 0` แต่ `< V_GS−V_P=2.000 V` → badge WARNING ระบุ Ohmic/triode และกราฟ B แสดงแถบ Ohmic คร่อม Q |

## 5. Equations & Validity Summary

| กลุ่ม | สมการ | เงื่อนไขใช้ |
|---|---|---|
| JFET / d-MOSFET | `I_D = I_DSS (1 − V_GS/V_P)²`, `I_DSS > 0`, `V_P < 0` | `V_GS > V_P` (นำกระแส); `V_GS ≤ V_P` → `I_D = 0` (cutoff); JFET ต้อง `V_GS ≤ 0` |
| e-MOSFET | `I_D = K (V_GS − V_T)²`, `K > 0`, `V_T > 0` | `V_GS > V_T`; `V_GS ≤ V_T` → `I_D = 0` (cutoff) |
| Fixed | `V_GS = V_G` (Source grounded, `R_S = 0`; `V_S = 0`) | `V_DD > 0`, `R_D ≥ 0`; ระบบบังคับ `R_S = 0` |
| Self | `V_G = 0`, `V_GS = −I_D R_S` | `R_S ≥ 0`; `R_S = 0` ให้ `V_GS = 0` |
| Divider | `V_G = V_DD R2/(R1+R2)`, `V_GS = V_G − I_D R_S` | `R1 > 0`, `R2 > 0`, `R_S ≥ 0` |
| Feedback | `V_G = V_D = V_DD − I_D R_D`, `V_GS = V_DD − I_D(R_D+R_S)` | `R_D + R_S > 0` |
| Saturation | `V_DS = V_DD − I_D(R_D+R_S) ≥ V_GS − V_P` (Shockley) หรือ `≥ V_GS − V_T` (e-MOSFET) และ `V_DS > 0` | ไม่ผ่าน → `warning` (Ohmic) หรือ `invalid` |

**Solver:** เขียนสมการรวมเป็น `F(V_GS) = I_device(V_GS) − (V_G0 − V_GS)/R_eff = 0` ในช่วง `[V_kn, V_G0]` โดย `V_G0 = V_G` (fixed/divider), `0` (self), `V_DD` (feedback); `R_eff = 0` (fixed, Source grounded → แก้ตรงตัว `V_GS = V_G`), `R_S` (self/divider), `R_D+R_S` (feedback) → ใช้ bisection สูงสุด 300 รอบจนคลาดเคลื่อน `< 1e-12`; ตรวจ `F(V_kn) ≤ 0 ≤ F(V_G0)` ก่อน ถ้าไม่ตัดกันให้ error "No physical root"; ถ้า `V_G0 ≤ V_kn` (หรือ `V_G0 ≤ V_T` ของ e-MOSFET) ถือเป็น Cutoff

## 6. Input / Output Contract

### 6.1 Web UI

| Input | ชนิด | หน่วย | ใช้กับ |
|---|---|---|---|
| `V_DD` | number | V | ทุกกรณี (`> 0`) |
| `R_D` | number | kΩ | ทุกกรณี (`≥ 0`) |
| `R_S` | number | kΩ | Self, Divider, Feedback (`≥ 0`); ไม่ใช้กับ Fixed Bias (Source grounded, ระบบบังคับ `R_S = 0`) |
| `V_G` | number | V | Fixed (gate supply; `V_GS = V_G`) |
| `I_DSS`, `V_P` | number | mA, V | JFET, d-MOSFET (`I_DSS > 0`, `V_P < 0`) |
| `V_T`, `K` | number | V, mA/V² | e-MOSFET (`V_T > 0`, `K > 0`) |
| `R1`, `R2` | number | kΩ | Voltage-Divider (`> 0`) |

### 6.2 `POST /api/solve`

Request:

```json
{"device": "jfet", "bias": "divider",
 "params": {"vdd": 15, "rd": 1, "rs": 1, "r1": 400, "r2": 100, "idss": 8, "vp": -4}}
```

Response (สำเร็จ `ok=true`):

| Field | หน่วย/ค่า | ความหมาย |
|---|---|---|
| `case` | `EE01`…`EE09` | รหัสกรณี |
| `idq_mA`, `vgsq_V`, `vdsq_V` | mA, V, V | Q-point |
| `vg_V`, `vs_V`, `vd_V` | V | Node voltages อ้างอิงกราวด์ (`V_GS = V_G − V_S`, `V_DS = V_D − V_S`) |
| `status` | `valid / warning / cutoff / invalid` | สถานะแบบจำลอง |
| `status_label` | string | ข้อความสำหรับ badge |
| `warnings` | string[] | เหตุผลเมื่อไม่ใช่ `valid` |
| `vds_min_V`, `vdsq_V` | V | ตรวจ saturation (`V_DS ≥ vds_min_V`) |
| `equations.device / .bias / .nodes / .region` | string | สมการที่แทนค่าแล้วและผลตรวจ region |
| `plots.transfer / .loadline` | base64 PNG | กราฟ A และ B |
| `params` | object | ค่าที่ใช้จริงหลัง normalize |

Response (ไม่สำเร็จ `ok=false`): `{"ok": false, "errors": ["..."]}` → UI แสดงกล่อง error และเคลียร์ผลเดิม

`GET /api/cases` → ค่าพารามิเตอร์ตั้งต้นของ EE01–EE09

## 7. Architecture Diagram

```
Browser (templates/index.html + static/app.js + static/style.css)
  │  เลือก Case/Device/Bias, แก้ parameter
  │  renderSchematic()  ← SVG ตาม device/bias/ค่า input (ทันที)
  │  fetch POST /api/solve (serialize 1 คำขอ + coalesce, กันผลเก่าทับใหม่)
  ▼
Flask app.py
  ├─ GET  /                → index.html + bootstrap (devices, biases, cases, supported)
  ├─ POST /api/solve       → ตรวจชนิด/รูปแบบ params → fet_analyzer.solve()
  │                            ├─ describe()  → สมการ + region check text
  │                            └─ make_plots()→ กราฟ A/B เป็น PNG base64
  └─ GET  /api/cases       → CASES
        │
        ▼
src/fet_analyzer.py  (Lab 06 engine)
  ├─ normalize() / validate()
  ├─ device_point(device, params, vgs)
  ├─ gate_voltage_at_zero() / effective_resistance()
  ├─ solve(device, bias, params)  → Q-point, node voltages, status, warnings
  ├─ describe(result)             → equations + region text
  └─ make_plots(result)           → transfer + loadline PNG (matplotlib Agg)
```

CLI ตรวจสอบ (ไม่ต้องเปิดเว็บ): `src/verify_lab06.py` เรียก `solve()` + `make_plots()` โดยตรง ตรวจ EE01–EE09 กับการคำนวณมือและ export กราฟไว้ใน `outputs/lab06/`

## 8. UI / Visual Design

- **Controls panel:** Case preset (EE01–EE09), Device, Bias (เฉพาะคู่ที่รองรับ), parameter grid แสดงเฉพาะช่องที่เกี่ยวกับวงจรนั้น ๆ, ปุ่ม "คำนวณ Q-point" และ "รีเซ็ตเป็น Case"
- **Results panel:** 6 การ์ด (`I_DQ mA`, `V_GSQ V`, `V_DSQ V`, `V_G V`, `V_S V`, `V_D V`), ข้อความนิยามแรงดันอ้างอิงกราวด์ 0 V และหน่วย, badge สถานะ, กล่อง WARNING, สมการ Device/Bias/Nodes/Region check (หน่วยกำกับในวงเล็บ), กราฟ A/B
- **Schematic panel:** inline SVG 460×350 เปลี่ยนสัญลักษณ์อุปกรณ์และ topology ตาม device/bias; label ค่า R_D, R_S, R1, R2, V_DD, V_G และขั้วแบตเตอรี่ (`+` ด้านบนเมื่อ `V_G ≥ 0`, สลับเมื่อติดลบ); เมื่อ `R_S = 0` วาดสาย Source ลงกราวด์ตรง ๆ (ไม่วาดตัวต้านทาน) พร้อมป้าย `R_S = 0 (source grounded)`; ระบุ `I_G = 0` บน R_G และข้อความสรุปใต้วงจร
- **Graph A (Transfer × Bias):** แกน `V_GS (V)` – `I_D (mA)`; ช่วงแกนคำนวณจากตำแหน่ง Q และจุดที่เส้น Transfer ไปถึง `1.7×I_DQ` เพื่อให้ Q อ่านง่ายทุกกรณี (แก้ปัญหาแกน y บวมใน EE09); bias line วาดเฉพาะช่วง `V_GS` ที่แสดง; จุด Q พร้อมพิกัดใน legend
- **Graph B (DC Load Line):** แกน `V_DS (V)` – `I_D (mA)`; load line เต็มเมื่อจุดตัดแกนกระแสไม่ไกลจาก Q เกินไป มิฉะนั้นซูมรอบ Q; ถ้า `V_DSQ < 0` ในกรณี warning/invalid จะขยายแกนลบให้เห็น Q นอกช่วง; แถบสีส้ม = Ohmic/triode (`V_DS < V_DS(sat)`)
- **Responsive:** จอ ≤ 900px ยุบเป็นคอลัมน์เดียว กราฟเรียงแนวตั้ง

## 9. Reference Case Parameters (ค่าตั้งต้นในระบบ)

| Case | Device | Bias | V_DD | R_D | R_S | R1 | R2 | V_G | I_DSS | V_P | V_T | K |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EE01 | JFET | Fixed | 15 | 2 | 0 | – | – | −2 | 8 | −4 | – | – |
| EE02 | JFET | Self | 15 | 2 | 1 | – | – | – | 8 | −4 | – | – |
| EE03 | JFET | Divider | 15 | 1 | 1 | 400 | 100 | – | 8 | −4 | – | – |
| EE04 | d-MOSFET | Fixed | 15 | 0.5 | 0 | – | – | +1 | 8 | −4 | – | – |
| EE05 | d-MOSFET | Self | 15 | 0.5 | 1 | – | – | – | 8 | −4 | – | – |
| EE06 | d-MOSFET | Divider | 15 | 0.5 | 0.2 | 400 | 100 | – | 8 | −4 | – | – |
| EE07 | e-MOSFET | Fixed | 15 | 2 | 0 | – | – | +4 | – | – | 2 | 1 |
| EE08 | e-MOSFET | Divider | 15 | 2 | 0.5 | 200 | 100 | – | – | – | 2 | 0.5 |
| EE09 | e-MOSFET | Feedback | 12 | 2 | 0 | – | – | – | – | – | 2 | 1 |

- **EE01:** เลือกจาก EE02 โดยตั้ง `R_S = 0` และ `V_G = V_GSQ(EE02) = −2 V` เพื่อให้ได้ Q เดียวกันและยืนยัน Fixed bias ที่ Source grounded
- **EE05:** ใช้ `I_DSS, V_P, R_S` ชุดเดียวกับ EE02 และ `R_D = 0.5 kΩ` เท่ากับ EE04 เพื่อแสดงว่า d-MOSFET ใช้ Shockley เดียวกัน และ self-bias ตรึง `V_GS, I_D` โดยไม่ขึ้นกับ `R_D` ขณะยังอิ่มตัว
- **EE09:** ไม่มี `V_G` เป็น input เพราะเกตต่อกับเดรนผ่าน `R_G` (`V_G = V_D`)

## 10. File Structure (ส่วนที่เพิ่มใน Lab 06)

```
jfet-analyzer/
├── app.py                     # Flask web app: /, /api/solve, /api/cases
├── templates/index.html       # หน้า Web UI
├── static/app.js              # interaction + schematic SVG + request handling
├── static/style.css           # styling
├── src/fet_analyzer.py        # generalized FET engine + graphs + equations
├── src/verify_lab06.py        # ตรวจ EE01–EE09 + model limits + export graphs
├── outputs/lab06/             # กราฟ EE01–EE09, WARN/OHMIC/CUTOFF/INVALID, UI screenshots
├── docs/lab06_ideas.md
├── docs/lab06_design.md
└── docs/lab06_validation.md
```

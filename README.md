# jfet-analyzer

โปรเจกต์ส่วนบุคคลรายวิชา ENG29 2121 — เริ่มจาก **Lab 05** (วิเคราะห์ N-channel JFET ด้วย Shockley + self-bias แบบ CLI) และต่อยอดเป็น **Lab 06** เป็น Web-based FET Bias & Q-Point Analyzer ที่รองรับ FET 3 ตระกูลกับวิธีไบอัส 4 แบบ ครบชุดกรณี EE01–EE09

- **Lab 06 (Web):** N-channel **JFET / d-MOSFET / e-MOSFET** × **Fixed / Self / Voltage-Divider / Feedback Bias** — เลือก Case หรือแก้ค่า parameter แล้วเห็น `I_DQ, V_GSQ, V_DSQ`, `V_G/V_S/V_D`, สถานะ/คำเตือน, สมการ+region check, กราฟ Transfer+Bias line และ Drain Load Line และ schematic เปลี่ยนตามทันที
- **Lab 05 (CLI เดิม):** คงไฟล์และคำสั่งเดิมทั้งหมด (`src/jfet_model.py`, `src/self_bias.py`, `src/main.py`) ยังรันและผ่านชุดตรวจ J1–J6 เหมือนเดิม

**Repository:** https://github.com/0650899746por-creator/jfet-analyzer

**ข้อตกลงหน่วย:** `V / kΩ / mA / mA/V²` (ดังนั้น `V = mA × kΩ`) · `V_P < 0` สำหรับ JFET/d-MOSFET · `K` หน่วย `mA/V²` สำหรับ e-MOSFET

---

# Lab 06 — Web-based FET Bias & Q-Point Analyzer

## ติดตั้ง (Lab 06)

ต้องการ Python 3.8+ (ทดสอบด้วย 3.12.7), Flask 3.x และ matplotlib:

```powershell
python -m pip install -r requirements.txt
```

`requirements.txt` ระบุ `flask>=3.0` และ `matplotlib>=3.5` (ไม่ใช้ ngspice/ฐานข้อมูล/บริการภายนอก)

## วิธีรัน Web App

รันจากโฟลเดอร์ `jfet-analyzer`:

```powershell
python app.py
```

แล้วเปิด browser ที่ **http://127.0.0.1:5000/** (เปลี่ยนพอร์ตได้ด้วย `$env:PORT=5001`)

หน้าจอมี:
- **แถบควบคุม:** เลือก Case preset `EE01`–`EE09`, เลือก Device (`JFET / d-MOSFET / e-MOSFET`) และ Bias (`Fixed / Self / Voltage-Divider / Feedback` เฉพาะคู่ที่รองรับ), ช่องกรอกพารามิเตอร์เฉพาะที่วงจรนั้นใช้ (หน่วยกำกับทุกช่อง), ปุ่มคำนวณและปุ่ม Reset เป็น Case — แก้ค่าแล้วคำนวณและอัปเดตกราฟ/schematic อัตโนมัติ
- **ผลลัพธ์:** การ์ด `I_DQ (mA)`, `V_GSQ (V)`, `V_DSQ (V)`, `V_G (V)`, `V_S (V)`, `V_D (V)` + badge สถานะ (`MODEL VALID` / `WARNING` / `CUTOFF` / `INVALID`) + กล่องคำเตือน + สมการอุปกรณ์ สมการไบอัส และข้อความตรวจ Operating Region
- **กราฟ 2 รูป:** (A) Transfer Characteristic + Bias Line ตัดกันที่ Q — JFET ระบายสีช่วง `V_GS > 0` ว่าไม่อยู่ในแบบจำลอง; (B) DC Drain Load Line + Q — ระบายสีบริเวณ Ohmic/triode (`V_DS < V_GS − V_*`)
- **Schematic (SVG):** เปลี่ยนสัญลักษณ์และ topology ตาม Device/Bias (R_D, R_S, R1/R2, R_G, แหล่ง V_DD/V_G พร้อมขั้วแบตเตอรี่) และแสดงค่าตาม input ล่าสุด; เมื่อ `R_S = 0` วาด Source เป็นสายตรงลงกราวด์พร้อมป้าย `R_S = 0 (source grounded)`

## กรณีอ้างอิง EE01–EE09 (ค่าเริ่มต้นในระบบ)

| Case | Device | Bias | V_DD (V) | R_D (kΩ) | R_S (kΩ) | ค่าอื่น | I_DQ (mA) | V_GSQ (V) | V_DSQ (V) | สถานะ |
|---|---|---|---|---|---|---|---|---|---|---|
| EE01 | JFET | Fixed | 15 | 2 | 0 | V_G=−2, I_DSS=8, V_P=−4 | 2.0000 | −2.0000 | 11.0000 | valid |
| EE02 | JFET | Self | 15 | 2 | 1 | I_DSS=8, V_P=−4 | 2.0000 | −2.0000 | 9.0000 | valid |
| EE03 | JFET | Voltage-Divider | 15 | 1 | 1 | I_DSS=8, V_P=−4, R1=400, R2=100 | 4.1270 | −1.1270 | 6.7460 | valid |
| EE04 | d-MOSFET | Fixed | 15 | 0.5 | 0 | V_G=+1, I_DSS=8, V_P=−4 | 12.5000 | 1.0000 | 8.7500 | valid |
| EE05 | d-MOSFET | Self | 15 | 0.5 | 1 | I_DSS=8, V_P=−4 | 2.0000 | −2.0000 | 12.0000 | valid |
| EE06 | d-MOSFET | Voltage-Divider | 15 | 0.5 | 0.2 | I_DSS=8, V_P=−4, R1=400, R2=100 | 11.2660 | 0.7468 | 7.1138 | valid |
| EE07 | e-MOSFET | Fixed | 15 | 2 | 0 | V_G=+4, V_T=2, K=1 | 4.0000 | 4.0000 | 7.0000 | valid |
| EE08 | e-MOSFET | Voltage-Divider | 15 | 2 | 0.5 | V_T=2, K=0.5, R1=200, R2=100 | 2.0000 | 4.0000 | 10.0000 | valid |
| EE09 | e-MOSFET | Feedback | 12 | 2 | 0 | V_T=2, K=1 | 4.0000 | 4.0000 | 4.0000 | valid |

*(EE01 และ EE05 เลือกค่าพารามิเตอร์เองโดยคงหลักการจากใบงาน — เหตุผลอยู่ใน `docs/lab06_validation.md`)*

## แบบจำลองและเงื่อนไข

| กลุ่ม | สมการ | เงื่อนไข |
|---|---|---|
| JFET / d-MOSFET | `I_D = I_DSS(1 − V_GS/V_P)²` | `V_P < 0`; JFET ต้อง `V_GS ≤ 0` (ถ้า `V_GS > 0` → INVALID); `V_GS ≤ V_P` → cutoff |
| e-MOSFET | `I_D = K(V_GS − V_T)²` | `K > 0, V_T > 0`; `V_GS ≤ V_T` → cutoff (`I_D = 0`) |
| Fixed | `V_GS = V_G` (Source grounded, `R_S = 0`) | ระบบบังคับ `R_S = 0` และ UI ซ่อนช่อง `R_S`; EE01/EE04/EE07 ใช้ Source grounded |
| Self | `V_GS = −I_D·R_S` | `V_G = 0` |
| Voltage-Divider | `V_G = V_DD·R2/(R1+R2)`, `V_GS = V_G − I_D·R_S` | `R1,R2 > 0` |
| Feedback | `V_G = V_D = V_DD − I_D·R_D`, `V_GS = V_DD − I_D(R_D+R_S)` | เกตต่อ Drain ผ่าน R_G (`I_G = 0`) |
| Saturation check | `V_DS ≥ V_GS − V_P` (หรือ `V_GS − V_T` สำหรับ e-MOSFET) และ `V_DS > 0` | ไม่ผ่าน → WARNING / CUTOFF / INVALID (ไม่รายงาน MODEL VALID) |

## ตรวจสอบและหลักฐาน

```powershell
# ตรวจ EE01-EE09 เทียบการคำนวณมือ + model limits (warning/cutoff/invalid) + export กราฟลง outputs/lab06/
python src/verify_lab06.py --export

# ตรวจเฉพาะตาราง (ไม่ export)
python src/verify_lab06.py

# ตรวจชุด Lab 05 เดิม (J1-J6)
python src/main.py verify
```

ตัวอย่างผลที่คาดหวัง: `All 9 cases match the hand calculations: PASS`; EE02 ที่ `V_DD = 6 V` → `warning` (`V_DS = 0 V`), EE07 ที่ `V_G = 1 V` → `cutoff`, EE01 ที่ `V_G = +1 V` → `invalid`

## API

- `POST /api/solve` — body `{"device": "jfet|dmosfet|emosfet", "bias": "fixed|self|divider|feedback", "params": {...}}` → JSON ผล Q-point, node voltages, status/warnings, equations, plots (base64 PNG) หรือ `{"ok": false, "errors": [...]}` เมื่อ input ผิด
- `GET /api/cases` — ค่าพารามิเตอร์ตั้งต้นของ EE01–EE09

## เอกสาร Lab 06

- `docs/lab06_ideas.md` — ไอเดียก่อนใช้ AI + AI Review
- `docs/lab06_design.md` — Problem, FR/NFR, Acceptance Criteria, สมการ, I/O Contract, Architecture
- `docs/lab06_validation.md` — Coverage EE01–EE09, ตรวจสมการ 7 ตัวอย่าง, กราฟ, Sensitivity, Warning/Cutoff/Invalid, UI evidence และคำตอบคำถาม 5 ข้อ
- `outputs/lab06/` — กราฟ `EE01`–`EE09` (transfer/loadline), `WARN_*`, `OHMIC_*`, `CUTOFF_*`, `INVALID_*` และ screenshot UI `ui_*.png` (รวม `ui_EE02_rs2.png` แสดงการเปลี่ยน `R_S` 1 → 2 kΩ)

## โครงสร้างไฟล์ (Lab 06 เพิ่มจาก Lab 05)

```
jfet-analyzer/
├── app.py                     # Flask web app: /, /api/solve, /api/cases
├── requirements.txt           # flask + matplotlib
├── templates/index.html       # หน้า Web UI
├── static/app.js              # การโต้ตอบ + schematic SVG + request handling
├── static/style.css
├── src/
│   ├── fet_analyzer.py        # generalized FET engine (solver, equations, plots)
│   ├── verify_lab06.py        # ตรวจ EE01-EE09 + model limits + export graphs
│   └── ... (ไฟล์ Lab 05 เดิม)
├── docs/lab06_ideas.md
├── docs/lab06_design.md
├── docs/lab06_validation.md
└── outputs/lab06/
```

---

# Lab 05 — JFET Transfer & Self-Bias (CLI เดิม)

โปรเจกต์ส่วนบุคคล Lab 05 (ENG29 2121) — วิเคราะห์ **N-channel JFET** ด้วยแบบจำลอง DC Shockley:

- **Transfer characteristic:** `I_D = I_DSS(1 − V_GS/V_P)²` บนช่วง `V_P ≤ V_GS ≤ 0` พร้อมกราฟ `I_D (mA) vs V_GS (V)`
- **DC Self-Bias Q-point:** แก้ `V_GS = −I_D·R_S` ร่วมกับ Shockley ด้วย bisection เลือก root ที่อยู่ในช่วงทางฟิสิกส์ และตรวจ `V_DS ≥ V_GS − V_P`

**ข้อตกลงหน่วย:** `mA / kΩ / V` (ดังนั้น `V = mA × kΩ`) · `V_P` ต้องเป็นค่าติดลบเสมอ

## ติดตั้ง

ต้องการ Python 3.8+ (ทดสอบด้วย 3.12.7) และ `matplotlib` สำหรับกราฟ:

```powershell
python --version
python -c "import matplotlib"
# ถ้ายังไม่มี:
python -m pip install matplotlib
```

## วิธีรัน

รันจากโฟลเดอร์ `jfet-analyzer`:

```powershell
# 1) สร้างกราฟครบทั้งสอง: Transfer+Q-point และ Self-Bias Load-line
python src/main.py plot --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1

# 2) Transfer curve + กราฟ (ค่าเริ่มต้น I_DSS=8 mA, V_P=-4 V)
python src/main.py transfer --idss 8 --vp -4

# 3) Self-bias Q-point กรณีปกติ
python src/main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4

# 4) กรณี V_DD ต่ำ → ควรแสดง WARNING (โมเดลไม่ครอบคลุม)
python src/main.py bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4

# 5) รันชุดตรวจสอบ J1–J6
python src/main.py verify
```

ตัวเลือกเพิ่มเติม: `transfer --n 21 --output outputs/my_curve.png` (จำนวนจุดและตำแหน่งไฟล์กราฟ), `plot --transfer-out ... --loadline-out ...` (กำหนดตำแหน่งไฟล์กราฟเอง)

## กราฟที่ได้

| ไฟล์ | เนื้อหา |
|---|---|
| `outputs/transfer_curve.png` | Transfer characteristic `I_D (mA)` vs `V_GS (V)` พร้อมจุด Q (V_GSQ, I_DQ) และเส้นไกด์ |
| `outputs/self_bias_loadline.png` | คำตอบเชิงกราฟของ self-bias: เส้นโอนถ่ายตัดกับเส้นไบแอส `I_D = −V_GS/R_S` ที่จุด Q |

ทั้งสองกราฟมีชื่อแกนและหน่วย (`V_GS (V)`, `I_D (mA)`) ครบถ้วน

## ตัวอย่างผลลัพธ์

```
=== N-channel JFET DC Self-Bias Q-point ===
Inputs: V_DD=15 V, R_D=2 kOhm, R_S=1 kOhm, I_DSS=8 mA, V_P=-4 V
I_DQ  = 2.0000 mA
V_GSQ = -2.0000 V
V_DSQ = 9.0000 V
Saturation check: V_DS >= V_GS - V_P -> 9.0000 >= 2.0000 : PASS
STATUS: VALID (saturation region)
```

เมื่อใช้ `V_DD=6 V` โปรแกรมแจ้ง `STATUS: WARNING - model not applicable` เพราะ `V_DS = 0 V < V_GS − V_P = 2 V` (อุปกรณ์อยู่ในบริเวณ ohmic/triode) — ไม่รายงานว่าเป็น Q-point ที่เชื่อถือได้

ตัวอย่างผลของ `python src/main.py plot`:

```
Transfer curve + Q-point saved to: ...\outputs\transfer_curve.png
Self-bias load-line saved to: ...\outputs\self_bias_loadline.png
Q-point: I_DQ=2.0000 mA, V_GSQ=-2.0000 V, V_DSQ=9.0000 V, status=valid
```

## โครงสร้างไฟล์ (Lab 05)

```
jfet-analyzer/
├── README.md
├── src/
│   ├── main.py            # CLI: plot / transfer / bias / verify + บันทึกกราฟ
│   ├── jfet_model.py      # transfer current + curve samples (Shockley)
│   └── self_bias.py       # Q-point (bisection) + region check
├── docs/
│   ├── ideas.md           # brainstorm ก่อน AI + AI review
│   ├── design.md          # requirements, acceptance, I/O contract, data flow
│   └── validation.md      # 6 cases พร้อมการคำนวณอ้างอิง
└── outputs/
    ├── transfer_curve.png        # Transfer + Q-point (I_DSS=8 mA, V_P=-4 V)
    ├── self_bias_loadline.png    # Self-bias graphical solution (Q intersection)
    └── transfer_curve_idss12.png # ตัวอย่างเปลี่ยน I_DSS=12 mA
```

## เอกสารประกอบ (Lab 05)

- `docs/ideas.md` — ไอเดียและขอบเขตที่เขียนก่อนใช้ AI พร้อมผลการทบทวนจาก AI
- `docs/design.md` — FR (6), NFR (4), Acceptance Criteria (6), I/O Contract และ Architecture Diagram
- `docs/validation.md` — ผลรันจริง J1–J6 พร้อมการแทนค่าสมการอ้างอิง

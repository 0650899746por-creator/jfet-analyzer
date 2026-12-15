# jfet-analyzer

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

ไม่ต้องใช้ Flask, ngspice, Pandas หรือ dependency อื่น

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

## โครงสร้างไฟล์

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

## เอกสารประกอบ

- `docs/ideas.md` — ไอเดียและขอบเขตที่เขียนก่อนใช้ AI พร้อมผลการทบทวนจาก AI
- `docs/design.md` — FR (6), NFR (4), Acceptance Criteria (6), I/O Contract และ Architecture Diagram
- `docs/validation.md` — ผลรันจริง J1–J6 พร้อมการแทนค่าสมการอ้างอิง

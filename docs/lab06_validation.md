# Lab 06 — Engineering Validation: FET Bias & Q-Point Analyzer

หลักฐานการทำงานจริงของระบบ Web (`python app.py` → http://127.0.0.1:5000) และสคริปต์ตรวจสอบ (`python src/verify_lab06.py --export`)

**สภาพแวดล้อมที่ทดสอบ:** Windows, Python 3.12.7, Flask 3.1.3, matplotlib 3.11.2, Chromium (OpenCode in-app browser)
**หน่วย:** V, kΩ, mA, K (mA/V²) · `V = mA × kΩ`

---

## 1. Coverage — EE01–EE09 ทำงานได้ครบทั้ง 9 คู่

ผลจาก `python src/verify_lab06.py --export` (ตรวจทั้งสมการอุปกรณ์ที่ Q-point, ค่าที่คำนวณมือ, และเงื่อนไข saturation):

| Case | Device | Bias | V_DD (V) | R_D (kΩ) | R_S (kΩ) | ค่าอื่น (V, mA, mA/V²) | I_DQ (mA) | V_GSQ (V) | V_DSQ (V) | V_G (V) | V_S (V) | V_D (V) | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EE01 | JFET | Fixed | 15 | 2 | 0 | V_G=−2, I_DSS=8, V_P=−4 | 2.0000 | −2.0000 | 11.0000 | −2.000 | 0.000 | 11.000 | valid |
| EE02 | JFET | Self | 15 | 2 | 1 | I_DSS=8, V_P=−4 | 2.0000 | −2.0000 | 9.0000 | 0.000 | 2.000 | 11.000 | valid |
| EE03 | JFET | Divider | 15 | 1 | 1 | I_DSS=8, V_P=−4, R1=400, R2=100 | 4.1270 | −1.1270 | 6.7460 | 3.000 | 4.127 | 10.873 | valid |
| EE04 | d-MOSFET | Fixed | 15 | 0.5 | 0 | V_G=+1, I_DSS=8, V_P=−4 | 12.5000 | 1.0000 | 8.7500 | 1.000 | 0.000 | 8.750 | valid |
| EE05 | d-MOSFET | Self | 15 | 0.5 | 1 | I_DSS=8, V_P=−4 | 2.0000 | −2.0000 | 12.0000 | 0.000 | 2.000 | 14.000 | valid |
| EE06 | d-MOSFET | Divider | 15 | 0.5 | 0.2 | I_DSS=8, V_P=−4, R1=400, R2=100 | 11.2660 | 0.7468 | 7.1138 | 3.000 | 2.253 | 9.367 | valid |
| EE07 | e-MOSFET | Fixed | 15 | 2 | 0 | V_G=+4, V_T=2, K=1 | 4.0000 | 4.0000 | 7.0000 | 4.000 | 0.000 | 7.000 | valid |
| EE08 | e-MOSFET | Divider | 15 | 2 | 0.5 | V_T=2, K=0.5, R1=200, R2=100 | 2.0000 | 4.0000 | 10.0000 | 5.000 | 1.000 | 11.000 | valid |
| EE09 | e-MOSFET | Feedback | 12 | 2 | 0 | V_T=2, K=1 | 4.0000 | 4.0000 | 4.0000 | 4.000 | 0.000 | 4.000 | valid |

```
Case  | Device    | Bias                   |  I_DQ mA |  V_GSQ V |  V_DSQ V |    V_D V | Status
-----------------------------------------------------------------------------------------------------------------------
EE01  | JFET      | Fixed Bias             |   2.0000 |  -2.0000 |  11.0000 |  11.0000 | valid OK
EE02  | JFET      | Self-Bias              |   2.0000 |  -2.0000 |   9.0000 |  11.0000 | valid OK
EE03  | JFET      | Voltage-Divider Bias   |   4.1270 |  -1.1270 |   6.7460 |  10.8730 | valid OK
EE04  | d-MOSFET  | Fixed Bias             |  12.5000 |   1.0000 |   8.7500 |   8.7500 | valid OK
EE05  | d-MOSFET  | Self-Bias              |   2.0000 |  -2.0000 |  12.0000 |  14.0000 | valid OK
EE06  | d-MOSFET  | Voltage-Divider Bias   |  11.2660 |   0.7468 |   7.1138 |   9.3670 | valid OK
EE07  | e-MOSFET  | Fixed Bias             |   4.0000 |   4.0000 |   7.0000 |   7.0000 | valid OK
EE08  | e-MOSFET  | Voltage-Divider Bias   |   2.0000 |   4.0000 |  10.0000 |  11.0000 | valid OK
EE09  | e-MOSFET  | Feedback Bias          |   4.0000 |   4.0000 |   4.0000 |   4.0000 | valid OK
-----------------------------------------------------------------------------------------------------------------------
All 9 cases match the hand calculations: PASS
```

**การเลือกค่าของ EE01 และ EE05 (กรณีที่ใบงานให้เลือกเอง):**
- **EE01 (JFET Fixed):** เลือก `V_G = V_GSQ(EE02) = −2 V`, `R_S = 0` (Source grounded), `R_D = 2 kΩ`, `V_DD = 15 V` → ได้ Q เดียวกับ EE02 (`I_DQ=2 mA, V_GSQ=−2 V`) แต่ `V_DS=15−2·2=11 V` (ไม่รวม R_S) ทำให้เปรียบเทียบ Fixed กับ Self ได้ชัดเจน
- **EE05 (d-MOSFET Self):** ใช้ `I_DSS=8 mA, V_P=−4 V, R_S=1 kΩ` ชุดเดียวกับ EE02 และ `R_D=0.5 kΩ` เท่ากับ EE04 → สมการ self-bias ให้ `V_GS=−2 V, I_D=2 mA` เท่ากันทั้ง JFET และ d-MOSFET; `V_DS=15−2(0.5+1)=12 V ≥ 2 V` ผ่าน saturation

**หลักฐานจาก Web UI จริง:** ทุก Case ถูกเลือกผ่าน dropdown ใน browser แล้วอ่านค่าจาก `.metric` / badge โดยตรง ได้ค่าตรงกับตารางข้างบนทั้ง 9 Case และไม่มี console error

![UI EE02 Self-Bias](../outputs/lab06/ui_EE02_self_bias.png)

---

## 2. Equation Consistency — อย่างน้อย 3 ตัวอย่าง ครอบคลุมทั้ง 3 ตระกูล

### 2.1 EE02 — JFET Self-Bias (Shockley + Self-Bias + Physical Root)

`V_GS = −I_D·R_S = −I_D·1`, `I_D = 8(1 − V_GS/(−4))² = 8(1 + V_GS/4)²`
ให้ `x = V_GS` → `I_D = −x` แทนใน Shockley:

```
−x = 8(1 + x/4)² = 8 + 4x + 0.5x²
0.5x² + 5x + 8 = 0  →  x² + 10x + 16 = 0  →  (x+2)(x+8) = 0
x = −2 V  หรือ  x = −8 V
```

- `x = −8 V < V_P = −4 V` อยู่นอกช่วงนำกระแส → **ไม่ใช่ physical root ตัดทิ้ง**
- `x = −2 V` อยู่ใน `[−4, 0]` → `I_DQ = −(−2) = 2.000 mA`
- `V_S = I_D R_S = 2 V`, `V_D = 15 − 2·2 = 11 V`, `V_DS = 15 − 2(2+1) = 9 V`
- ตรวจ saturation: `V_DS = 9 V ≥ V_GS − V_P = −2 − (−4) = 2 V` ✓ → **MODEL VALID**
- ตรวจกับมือ: `I_D = 8(1 − (−2)/(−4))² = 8(1 − 0.5)² = 2 mA` ✓

### 2.2 EE03 — JFET Voltage-Divider (V_G ≠ V_GS)

`V_G = V_DD·R2/(R1+R2) = 15·100/(400+100) = 3.000 V`
`V_GS = V_G − I_D·R_S = 3 − I_D·1` → `I_D = 8(1 − V_GS/(−4))²` แทน `V_GS = 3 − I_D`:

```
I_D = 8(1 + (3 − I_D)/4)² = 8((7 − I_D)/4)² = 0.5(7 − I_D)²
0.5(49 − 14I_D + I_D²) = I_D
I_D² − 16I_D + 49 = 0  →  I_D = 8 ± √15 = 11.873 mA หรือ 4.127 mA
```

- `I_D = 11.873 mA` → `V_GS = 3 − 11.873 = −8.873 V < V_P = −4 V` → นอกช่วงนำกระแส ตัดทิ้ง
- `I_D = 4.1270 mA` → `V_GSQ = 3 − 4.127 = −1.1270 V` (อยู่ใน `[−4, 0]`) ✓
- `V_S = 4.127 V`, `V_D = 15 − 4.127·1 = 10.873 V`, `V_DSQ = 10.873 − 4.127 = 6.746 V`
- ตรวจ: `V_DS = 6.746 V ≥ V_GS − V_P = −1.127 + 4 = 2.873 V` ✓ · `V_G` (3 V) ≠ `V_GS` (−1.127 V) ตรงตามใบงาน

### 2.3 EE04 — d-MOSFET Fixed (V_GS เป็นบวกได้)

`V_GS = V_G = +1 V` (R_S = 0, Source grounded)
`I_D = 8(1 − 1/(−4))² = 8(1.25)² = 8 × 1.5625 = 12.500 mA`
`V_D = 15 − 12.5·0.5 = 8.750 V`, `V_S = 0`, `V_DSQ = 8.750 V`
ตรวจ: `V_DS = 8.750 V ≥ V_GS − V_P = 1 − (−4) = 5.000 V` ✓ → **MODEL VALID** (d-MOSFET ทำงานที่ V_GS บวกได้)

### 2.4 EE06 — d-MOSFET Voltage-Divider

`V_G = 15·100/500 = 3.000 V`, `V_GS = 3 − 0.2·I_D` → `I_D = 15 − 5V_GS`
`I_D = 8(1 + V_GS/4)² = 0.5(4 + V_GS)²`

```
0.5(16 + 8V_GS + V_GS²) = 15 − 5V_GS
0.5V_GS² + 4V_GS + 8 = 15 − 5V_GS
V_GS² + 18V_GS − 14 = 0  →  V_GS = −9 ± √95
```

- `V_GS = −9 − 9.7468 = −18.7468 V < V_P = −4 V` → นอกช่วงนำกระแส ตัดทิ้ง
- `V_GSQ = −9 + 9.7468 = +0.7468 V` ✓ → `I_DQ = 15 − 5(0.7468) = 11.266 mA`
- ตรวจ Shockley: `8(1 + 0.7468/4)² = 8(1.1867)² = 11.266 mA` ✓
- `V_S = 11.266·0.2 = 2.253 V`, `V_D = 15 − 11.266·0.5 = 9.367 V`, `V_DSQ = 7.1138 V`
- ตรวจ: `7.1138 V ≥ V_GS − V_P = 0.7468 + 4 = 4.7468 V` ✓

### 2.5 EE07 — e-MOSFET Fixed (Square-law + Threshold)

`V_GS = V_G = 4 V > V_T = 2 V` → `I_D = K(V_GS − V_T)² = 1·(4 − 2)² = 4.000 mA`
`V_D = 15 − 4·2 = 7.000 V`, `V_S = 0`, `V_DSQ = 7.000 V`
ตรวจ: `V_DS = 7.000 V ≥ V_GS − V_T = 4 − 2 = 2.000 V` ✓

### 2.6 EE08 — e-MOSFET Voltage-Divider (Cutoff constraint ตอนเลือกราก)

`V_G = 15·100/(200+100) = 5.000 V`, `V_GS = 5 − 0.5I_D` → `I_D = 10 − 2V_GS`
`I_D = 0.5(V_GS − 2)²`

```
0.5(V_GS − 2)² = 10 − 2V_GS
0.5(V_GS² − 4V_GS + 4) = 10 − 2V_GS
0.5V_GS² − 2V_GS + 2 = 10 − 2V_GS  →  0.5V_GS² = 8  →  V_GS = ±4 V
```

- `V_GS = −4 V ≤ V_T = 2 V` → อุปกรณ์อยู่ Cutoff (สมการ square-law ใช้ไม่ได้) ตัดทิ้ง; ที่ cutoff จริง `I_D = 0`, `V_GS = V_G = 5 V`
- `V_GSQ = +4 V > V_T` ✓ → `I_DQ = 10 − 2(4) = 2.000 mA`; ตรวจ `0.5(4−2)² = 2 mA` ✓
- `V_S = 2·0.5 = 1.000 V`, `V_D = 15 − 2·2 = 11.000 V`, `V_DSQ = 10.000 V`
- ตรวจ: `10.000 V ≥ V_GS − V_T = 4 − 2 = 2.000 V` ✓

### 2.7 EE09 — e-MOSFET Drain-to-Gate Feedback

`V_G = V_D` (R_G ต่อ Drain→Gate, `I_G = 0`), `V_S = 0` → `V_GS = V_DS = V_D = 12 − 2I_D`
`I_D = (V_GS − 2)²` แทน `I_D = (12 − V_GS)/2 = 6 − 0.5V_GS`:

```
6 − 0.5V_GS = (V_GS − 2)² = V_GS² − 4V_GS + 4
V_GS² − 3.5V_GS − 2 = 0  →  2V_GS² − 7V_GS − 4 = 0
V_GS = (7 ± √(49 + 32))/4 = (7 ± 9)/4 = +4 V หรือ −0.5 V
```

- `V_GS = −0.5 V ≤ V_T = 2 V` → อยู่ใน Cutoff ตัดทิ้ง
- `V_GSQ = V_D = V_G = +4.000 V` → `I_DQ = (4 − 2)² = 4.000 mA` ✓ ตรงกับ `(12 − 4)/2 = 4 mA`
- `V_DSQ = 4.000 V ≥ V_GS − V_T = 4 − 2 = 2.000 V` ✓
- ตรวจ bias line: `V_DD − I_D(R_D+R_S) = 12 − 4·2 = 4 V = V_GSQ` ✓ (Self-bias ต่างจาก Feedback: ที่นี่ `V_G = V_D = 4 V` ไม่ใช่ 0 V)

**สรุป Equation Consistency:** ทั้ง 9 Case ผ่านการตรวจ `I_D` ที่ได้จาก `device_point(V_GSQ)` เทียบกับ `I_DQ` (ผลต่าง < 1e-6) และตรงกับค่าคำนวณมือทั้ง 9 Case (`All 9 cases match the hand calculations: PASS`)

---

## 3. Graphical Q-point — กราฟตรงกับค่าที่แสดง

- **Graph A (Transfer × Bias Line):** เส้น Transfer ของอุปกรณ์ (`#087d87`) กับ Bias line (`#bd7332`) ตัดกันที่ `(V_GSQ, I_DQ)` และมี marker `Q` พร้อมเส้นไกด์; fixed bias เป็นเส้นตั้ง, self/divider/feedback เป็นเส้นเฉียง
- **Graph B (DC Drain Load Line):** เส้นโหลดจาก `(0, V_DD/(R_D+R_S))` ถึง `(V_DD, 0)` และ marker `Q` อยู่บนเส้นที่ `(V_DSQ, I_DQ)`; บริเวณ Ohmic/triode (`0 < V_DS < V_DS(sat)`) ระบายสีส้ม
- ทั้งสองกราฟมีชื่อแกนและหน่วย (`V_GS (V)`, `V_DS (V)`, `I_D (mA)`) ชัดเจน และสร้างจากผล `solve()` ชุดเดียวกับตัวเลข/สถานะ (ER-04, ER-03)

| หลักฐาน | ไฟล์ |
|---|---|
| EE02 กราฟ A — Shockley ตัด Self-Bias line ที่ (−2 V, 2 mA) | `outputs/lab06/EE02_transfer.png` |
| EE02 กราฟ B — Q (9 V, 2 mA) อยู่บน load line `V_DS = 15 − 3I_D` | `outputs/lab06/EE02_loadline.png` |
| EE09 กราฟ A — Square-law ตัด Feedback line (`V_GS = 12 − 2I_D`) ที่ (4 V, 4 mA) | `outputs/lab06/EE09_transfer.png` |
| EE09 กราฟ B — Q (4 V, 4 mA) อยู่บน load line `V_DS = 12 − 2I_D` | `outputs/lab06/EE09_loadline.png` |
| EE03 กราฟ A — Transfer ตัด Divider line (`V_GS = 3 − I_D`) ที่ (−1.127 V, 4.127 mA) | `outputs/lab06/EE03_transfer.png` |
| EE06 กราฟ A — d-MOSFET Divider Q (0.747 V, 11.266 mA) | `outputs/lab06/EE06_transfer.png` |
| EE08 กราฟ A — e-MOSFET Divider Q (4 V, 2 mA) | `outputs/lab06/EE08_transfer.png` |
| EE04 กราฟ A — Fixed bias เป็นเส้นตั้ง `V_GS = +1 V` ตัดที่ (1 V, 12.5 mA) | `outputs/lab06/EE04_transfer.png` |
| กราฟครบ EE01–EE09 (A+B) | `outputs/lab06/EE01_transfer.png` … `EE09_loadline.png` |

![EE02 Transfer + Q](../outputs/lab06/EE02_transfer.png)
![EE02 Load line + Q](../outputs/lab06/EE02_loadline.png)
![EE09 Transfer + Q](../outputs/lab06/EE09_transfer.png)
![EE09 Load line + Q](../outputs/lab06/EE09_loadline.png)
![EE03 Transfer + Q](../outputs/lab06/EE03_transfer.png)
![EE06 Transfer + Q](../outputs/lab06/EE06_transfer.png)
![EE08 Transfer + Q](../outputs/lab06/EE08_transfer.png)

---

## 4. Sensitivity — เปลี่ยนค่าแล้ว Q/กราฟเปลี่ยนตามหลักการ

ทดสอบจริงใน Web UI (ช่อง input → รอผลอัปเดต) และยืนยันด้วย `solve()`:

| การเปลี่ยนค่า | ก่อน | หลัง | การตีความทางวิศวกรรม |
|---|---|---|---|
| EE02: `R_S` 1 → 2 kΩ | `I_DQ=2.000 mA, V_GSQ=−2.000 V, V_DSQ=9.000 V` | `I_DQ=1.219 mA, V_GSQ=−2.438 V, V_DSQ=10.123 V` | เส้น self-bias `I_D = −V_GS/R_S` ชันขึ้น (1/R_S ลดลง) → จุดตัดเลื่อนไปทาง `V_GS` ลบมากขึ้น (`V_S=I_D R_S` เพิ่มเป็น 2.438 V) → `I_D` ลดลง และ `V_DS = 15 − I_D(R_D+R_S)` เพิ่มขึ้น |
| EE02: `R_S` 1 → 0.5 kΩ | เหมือนข้างบน | `I_DQ=3.056 mA, V_GSQ=−1.528 V, V_DSQ=7.361 V` | ลด `R_S` → feedback น้อยลง → กระแสเพิ่ม, `V_GS` ใกล้ 0 มากขึ้น, `V_DS` ลดลง |
| EE02: `V_DD` 15 → 12 V | `I_DQ=2.000 mA, V_GSQ=−2.000 V, V_DSQ=9.000 V` | `I_DQ=2.000 mA, V_GSQ=−2.000 V, V_DSQ=6.000 V` | จุดตัด Transfer/Bias ไม่ขึ้นกับ `V_DD` จึงไม่ขยับ แต่ DC load line เลื่อนขนานลง → `V_DSQ` ลดลง 3 V; ยังผ่าน `6 ≥ 2 V` |
| EE07: `V_T` 2 → 3 V | `I_DQ=4.000 mA, V_GSQ=4.000 V, V_DSQ=7.000 V` | `I_DQ=1.000 mA, V_GSQ=4.000 V, V_DSQ=13.000 V` | Overdrive `V_GS − V_T` ลดจาก 2 V เหลือ 1 V → `I_D = K·(1)² = 1 mA`; `V_D` เพิ่มเป็น 13 V |
| EE07: `V_G` 4 → 1 V | `I_DQ=4.000 mA, V_GSQ=4.000 V, V_DSQ=7.000 V` | `I_DQ=0.000 mA, V_GSQ=1.000 V, V_DSQ=15.000 V`, badge **CUTOFF** | `V_GS=1 V ≤ V_T=2 V` → อุปกรณ์ไม่นำกระแส ไม่ใช้สมการ square-law; ไม่มีกระแสตกคร่อม `R_D` จึง `V_DS=V_DD` |
| EE08: `K` 0.5 → 1 mA/V² | `I_DQ=2.000 mA, V_GSQ=4.000 V, V_DSQ=10.000 V` | `I_DQ=2.709 mA, V_GSQ=3.646 V, V_DSQ=8.229 V` | K สูงขึ้น → กระแสมากขึ้น → แรงดันตกคร่อม `R_S` มากขึ้น (`V_S=1.354 V`) → `V_GS = V_G − V_S` ลดลงจนสมดุลใหม่ที่กระแสสูงขึ้น |
| EE08: `R_S` 0.5 → 0 kΩ | เหมือนข้างบน | `I_DQ=4.500 mA, V_GSQ=5.000 V, V_DSQ=6.000 V` | ตัด Source feedback → `V_GS = V_G = 5 V` → `I_D = 0.5(3)² = 4.5 mA`; `V_DS` ลดลง |
| EE08: `R2` 100 → 50 kΩ | เหมือนข้างบน | `V_G=3 V → I_DQ=0.343 mA, V_GSQ=2.828 V, V_DSQ=14.142 V` | Divider ให้ `V_G` ต่ำลง (5 → 3 V) ใกล้ `V_T=2 V` → กระแสลดมาก |
| EE03: `R_S` 1 → 2 kΩ | `I_DQ=4.127 mA, V_GSQ=−1.127 V, V_DSQ=6.746 V` | `I_DQ=2.404 mA, V_GSQ=−1.807 V, V_DSQ=7.789 V` | `V_S=I_D R_S` เพิ่มขึ้นมาก → `V_GS = V_G − V_S` ลบมากขึ้น → กระแสลดลง |
| EE03: `R2` 100 → 200 kΩ | เหมือนข้างบน | `V_G=5.000 V → I_DQ=5.641 mA, V_GSQ=−0.641 V, V_DSQ=3.718 V` | `R2` มากขึ้น → `V_G` สูงขึ้น (3 → 5 V) → `V_GS` สูงขึ้น → กระแสเพิ่ม (`V_DS` ลดลง ยังผ่าน `3.718 ≥ 2.641 V`) |
| EE06: `R_S` 0.2 → 0.5 kΩ | `I_DQ=11.266 mA, V_GSQ=0.747 V, V_DSQ=7.114 V` | `I_DQ=6.686 mA, V_GSQ=−0.343 V, V_DSQ=8.314 V` | Source resistor มากขึ้น → `V_S` สูงขึ้น → `V_GS` ลดลงจากบวกเป็นลบ → `I_D` ลดลง |
| EE09: `K` 1 → 2 mA/V² | `I_DQ=4.000 mA, V_GSQ=V_DSQ=4.000 V` | `I_DQ=4.270 mA, V_GSQ=V_DSQ=3.461 V` | Feedback จาก Drain ผ่าน `R_D` ทำให้ `I_D` เปลี่ยนน้อยกว่าแบบ Fixed (negative feedback): กระแสเพิ่มเล็กน้อยและ `V_GS=V_D` ลดลง |
| EE02: `V_DD` 15 → 6 V | `I_DQ=2.000 mA, V_GSQ=−2.000 V, V_DSQ=9.000 V` | `I_DQ=2.000 mA, V_GSQ=−2.000 V, V_DSQ=0.000 V`, badge **WARNING** | Load line เลื่อนจน `V_DS=0 V < V_GS−V_P=2 V` → โมเดล saturation ใช้ไม่ได้ ต้องเตือน (ดูข้อ 5) |

**หลักฐาน UI ของการเปลี่ยนค่า:** `outputs/lab06/ui_EE02_rs2.png` (แสดง `R_S=2` → `I_DQ=1.219 mA, V_GSQ=−2.438 V, V_DSQ=10.123 V`), `outputs/lab06/ui_EE02_warning_vdd6.png` (แสดง `V_DD=6` ในช่อง input, การ์ด `V_DSQ=0.000`, badge WARNING, กราฟ B มี Q ที่ `V_DS=0` และแถบ Ohmic) และ `outputs/lab06/ui_EE07_cutoff.png` (แสดง `V_G=1` → badge CUTOFF)

**Fixed Bias (EE01/EE04/EE07) — Source grounded:** UI ซ่อนช่อง `R_S` (ไม่ใช่พารามิเตอร์ของวงจร) และเมื่อสลับจาก Self/Divider/Feedback มาที่ Fixed ระบบตั้ง `R_S = 0`; API/เอนจินบังคับ `R_S = 0` เช่นกัน แม้ส่ง `R_S = 2 kΩ` มาก็ได้ `V_S = 0, V_GS = V_G = −2 V, V_DSQ = 11 V` (ตรวจใน `verify_lab06.py` → PASS) — สอดคล้องสมการ Fixed Bias `V_GS = V_G`

---

## 5. Model Limits — Warning / Cutoff / Invalid / Input ผิด

### 5.1 Operating region ไม่ครอบคลุม (WARNING) — EE02 ที่ `V_DD = 6 V`

- แก้สมการ Shockley กับ self-bias ได้ `V_GSQ = −2 V, I_DQ = 2 mA` เท่าเดิม (ไม่ขึ้นกับ `V_DD`)
- แต่ `V_DSQ = 6 − 2(2+1) = 0 V` และ `V_DS(sat) = V_GSQ − V_P = 2 V`
- `0 V < 2 V` → Q-point ตกอยู่ใน Ohmic/triode ไม่ใช่ Saturation → ระบบรายงาน **`WARNING: model not applicable`**
- ข้อความเตือน: `V_DS = 0.000 V <= 0 V: the supply/resistors cannot support this operating point.`
- `Region check`: `V_DS = 0.000 V ≤ 0 V: the supply and resistors cannot support this Q-point → WARNING, result not certified.`
- กราฟ B แสดง Q ที่ `V_DS=0` และแถบ Ohmic ชัดเจน — ไม่รายงาน `MODEL VALID`
- (ทดสอบเพิ่ม `V_DD = 5 V` → `V_DSQ = −1 V` → WARNING เช่นกัน)

![UI EE02 WARNING V_DD=6](../outputs/lab06/ui_EE02_warning_vdd6.png)

### 5.2 Cutoff — EE07 (e-MOSFET Fixed) ที่ `V_G = 1 V < V_T = 2 V`

- `V_GSQ = V_G = 1.000 V ≤ V_T = 2 V` → อุปกรณ์ไม่นำกระแส → `I_DQ = 0.000 mA`
- ไม่นำสมการ `I_D = K(V_GS − V_T)²` มาคิดเป็นกระแส (ซึ่งถ้าฝืนแทนจะได้ `1 mA` ที่ผิด)
- `V_D = V_DD − 0·R_D = 15 V`, `V_S = 0`, `V_DSQ = 15.000 V`
- badge: **`CUTOFF (I_D approx 0)`**; `Region check`: `V_GSQ = 1.000 V ≤ V_T = 2 V → CUTOFF: device is off, I_DQ ≈ 0 mA (saturation equation not used).`

![UI EE07 Cutoff](../outputs/lab06/ui_EE07_cutoff.png)

### 5.3 Invalid — EE01 (JFET Fixed) ที่ `V_G = +1 V` (เกต JFET ต้อง reverse-biased)

- `V_GSQ = +1.000 V > 0 V` → อยู่นอกแบบจำลอง reverse-biased gate ของ N-JFET
- badge: **`INVALID (model/region)`**; ไม่รายงาน `MODEL VALID`; เตือน 2 เรื่อง:
  - `V_GS = 1.000 V > 0 V is outside the reverse-biased gate model of a JFET; this is not a valid Q-point.`
  - `V_DS = -10.000 V <= 0 V: the supply/resistors cannot support this operating point.`
- `Region check`: `V_GSQ = 1.000 V > 0 V → outside the reverse-biased N-JFET gate model (INVALID result).`
- ตัวเลข Shockley (`I_DQ=12.500 mA, V_DSQ=−10 V`) แสดงไว้เพื่อวินิจฉัยว่าสูตรจะให้ค่าอะไรถ้าฝืนใช้ แต่กำกับด้วย badge INVALID และคำเตือนชัดเจนว่าไม่ใช่ Q-point ที่ใช้ได้
- กราฟ A ระบายสีช่วง `V_GS > 0` เป็นสีแดงพร้อม legend "V_GS > 0: outside JFET gate model"; กราฟ B ขยายแกนลบให้เห็น Q ที่ `V_DS=−10 V` และแสดงบริเวณ Ohmic — ผู้ใช้เห็นข้อจำกัดชัดเจน ไม่ถูกตีความว่าใช้ได้

![UI EE01 Invalid](../outputs/lab06/ui_EE01_invalid.png)

### 5.4 Input ไม่ถูกต้อง (validation)

| Input ที่ลอง | ผลลัพธ์ |
|---|---|
| EE02 แก้ `R_S = −1 kΩ` ใน UI (Self-Bias แสดงช่อง `R_S`) | กล่อง error: `R_S must be >= 0 kOhm.`; การ์ดผล/กราฟถูกล้างเป็น `—` (ไม่ค้างค่าเดิม) |
| ส่ง `R_S = 2 kΩ` พร้อม Fixed Bias (`verify_lab06.py`) | เอนจินบังคับ `R_S = 0` → `V_S = 0, V_GS = V_G, V_DSQ = 11 V`; UI ซ่อนช่อง `R_S` สำหรับ Fixed Bias → PASS |
| `src/verify_lab06.py` เรียก `V_P = +2 V` | `ok=false`, error `V_P must be < 0 V for an N-channel device.` → `Invalid input V_P = +2 V rejected: PASS` |
| คู่ device–bias นอกขอบเขต เช่น JFET + Feedback | `ok=false`, error `Feedback Bias is not a standard JFET circuit in EE01-EE09.` |
| ค่าที่ไม่ใช่ตัวเลขใน `/api/solve` | `ok=false`, error `Parameter '...' must be a number` |

**กราฟหลักฐาน Warning/Cutoff/Invalid (export โดย `--export`):**

- `outputs/lab06/WARN_EE02_VDD6_transfer.png`, `WARN_EE02_VDD6_loadline.png`
- `outputs/lab06/OHMIC_EE02_VDD7_transfer.png`, `OHMIC_EE02_VDD7_loadline.png` (`V_DS=1 V > 0` แต่ `< 2 V` → Ohmic)
- `outputs/lab06/CUTOFF_EE07_VG1_transfer.png`, `CUTOFF_EE07_VG1_loadline.png`
- `outputs/lab06/INVALID_EE01_VG1_transfer.png`, `INVALID_EE01_VG1_loadline.png`

---

## 6. Web UI Evidence (ทดสอบจริงใน Browser)

ทดสอบด้วย Chromium ผ่าน OpenCode browser tool กับเซิร์ฟเวอร์ `python app.py`:

1. เปิด `http://127.0.0.1:5000/` → โหลดค่าเริ่มต้น EE02, badge `MODEL VALID (saturation)`, กราฟทั้งสองโหลดสำเร็จ (`naturalWidth ~684 px`), schematic SVG แสดง JFET Self-Bias, ไม่มี console error
2. เลือก Case EE01→EE09 ผ่าน `#caseSelect` ครั้งละ Case → อ่าน `.metric`, badge, `#eqRegion` และตรวจว่าตรงกับตาราง coverage ทุก Case
3. แก้ `R_S` ใน EE02: `1 → 2 kΩ` → ผลอัปเดตเป็น `1.219 / −2.438 / 10.123`; กดปุ่ม Reset → กลับเป็น `2.000 / −2.000 / 9.000` (หลักฐาน: `ui_EE02_rs2.png`)
4. แก้ `V_T` ใน EE07: `2 → 3 V` → `I_DQ 4.000 → 1.000 mA`, `V_DSQ 7.000 → 13.000 V`
5. แก้ `V_G` ใน EE07: `4 → 1 V` → badge เปลี่ยนเป็น `CUTOFF (I_D approx 0)`, `I_DQ=0.000`
6. แก้ `V_DD` ใน EE02: `15 → 6 V` → badge `WARNING: model not applicable`, ข้อความเตือนแสดงในกล่อง warning, กราฟ/load line เปลี่ยนตาม
7. แก้ `V_G` ใน EE01: `−2 → 1 V` → badge `INVALID (model/region)`, คำเตือน 2 รายการ
8. ใส่ `R_S = −1` ใน EE02 → กล่อง error แสดง `R_S must be >= 0 kOhm.` และผลเดิมถูกล้าง
9. สลับ Bias ของ EE02 ไปเป็น Fixed Bias → UI โหลด Case อ้างอิง EE01 (`V_G=−2 V`), ซ่อนช่อง `R_S` (`R_S = 0`), schematic วาด Source ลงกราวด์ตรง ๆ, ได้ `I_DQ=2.000 mA, V_GSQ=−2.000 V, V_DSQ=11.000 V`, badge `MODEL VALID` ตรงกับ EE01
10. สลับ Case ต่อเนื่องเร็ว ๆ (stress) → ไม่มี response เก่ามาทับผลใหม่ (request ถูก serialize + coalesce) และค่าในช่อง input ตรงกับ Case/state ปัจจุบัน

**Screenshot หลักฐาน UI:**

| ไฟล์ | แสดงอะไร |
|---|---|
| `outputs/lab06/ui_EE02_self_bias.png` | EE02 JFET Self-Bias: Q (2 mA, −2 V, 9 V), กราฟ A/B, schematic self-bias (R_G, R_S, V_DD) |
| `outputs/lab06/ui_EE03_divider.png` | EE03 JFET Divider: V_G=3 V ≠ V_GSQ=−1.127 V, schematic R1/R2 + R_S |
| `outputs/lab06/ui_EE04_dmosfet_fixed.png` | EE04 d-MOSFET Fixed V_G=+1 V: I_DQ=12.5 mA, schematic d-MOSFET + แบตเตอรี่ขั้ว + |
| `outputs/lab06/ui_EE09_feedback.png` | EE09 e-MOSFET Feedback: V_G=V_D=4 V, schematic R_G จาก Drain→Gate (e-MOSFET channel ขาดช่วง) |
| `outputs/lab06/ui_EE02_rs2.png` | เปลี่ยน `R_S` 1 → 2 kΩ: Q ใหม่ (1.219 mA, −2.438 V, 10.123 V), schematic แสดง `R_S = 2 kΩ` |
| `outputs/lab06/ui_EE02_warning_vdd6.png` | Warning เมื่อ V_DD=6: V_DSQ=0, badge WARNING, กราฟ B แสดง Q ที่ขอบ Ohmic |
| `outputs/lab06/ui_EE07_cutoff.png` | Cutoff เมื่อ V_G=1 < V_T: badge CUTOFF, I_DQ=0, V_DSQ=15 |
| `outputs/lab06/ui_EE01_invalid.png` | Invalid เมื่อ V_G=+1 บน JFET: badge INVALID, เตือน V_GS>0 และ V_DS<0, กราฟ A ระบายสีแดงช่วง V_GS>0 |

![UI EE03 Divider](../outputs/lab06/ui_EE03_divider.png)
![UI EE04 d-MOSFET Fixed](../outputs/lab06/ui_EE04_dmosfet_fixed.png)
![UI EE09 Feedback](../outputs/lab06/ui_EE09_feedback.png)

---

## 7. คำถามสรุปการเรียนรู้ (ตอบจากผลจริงของระบบ)

**1. จุดตัด Transfer Characteristic กับ Bias Line ให้ผลทางวิศวกรรมอะไร?**
ให้จุด `(V_GSQ, I_DQ)` ที่ทำให้สมการอุปกรณ์ (`I_D = f(V_GS)`) และสมการวงจรไบอัส (`V_GS = V_G0 − I_D·R_eff`) เป็นจริงพร้อมกัน — เป็น Q-point ของวงจร DC ในแบบจำลอง; เมื่อนำ `I_DQ` ไปคำนวณ `V_DSQ = V_DD − I_DQ(R_D+R_S)` แล้ววางบน DC Drain Load Line จะได้ตำแหน่ง Q เดียวกัน (เช่น EE02: Transfer ตัด Self-Bias line ที่ `(−2 V, 2 mA)` และ Q อยู่บนโหลดไลน์ที่ `(9 V, 2 mA)`)

**2. เหตุใด e-MOSFET ต้องพิจารณา V_T และวงจร Gate Bias ต่างจาก JFET?**
e-MOSFET เป็นอุปกรณ์ normally-off: ยังไม่นำกระแสจนกว่า `V_GS > V_T > 0` จึงใช้ `I_D = K(V_GS − V_T)²` และเมื่อ `V_GS ≤ V_T` ต้องเป็น Cutoff; เกตเป็นฉนวนจึงไบแอสบวกได้ และวงจร Fixed/Divider/Feedback ต้องออกแบบให้ `V_G` สูงพอจะเปิดอุปกรณ์ (`V_G = 5 V > V_T = 2 V` ใน EE08; EE09 ใช้ `V_GS = V_DD − I_D R_D` ป้อนกลับจาก Drain) ส่วน JFET เป็น normally-on depletion device ใช้ Shockley `I_D = I_DSS(1 − V_GS/V_P)²` และเกตเป็น p-n junction จึงต้อง `V_GS ≤ 0` (ห้ามไบแอสบวก)

**3. การเปลี่ยน R_S ส่งผลต่อเส้น Bias และ Q อย่างไร?**
ใน Self-Bias/Divider: `V_GS = V_G − I_D R_S` หรือเส้น `I_D = (V_G − V_GS)/R_S` — เมื่อ `R_S` เพิ่ม ความชันของเส้น (`1/R_S`) ลดลง (เส้นชันน้อยลงในแกน V_GS–I_D) จุดตัดเลื่อนไปทาง `V_GS` ที่ลบมากขึ้น (หรือบวกน้อยลงสำหรับ d-MOSFET) และ `I_DQ` ลดลง; ส่งผลให้ `V_S = I_DQ R_S` สูงขึ้นและ `V_DSQ = V_DD − I_DQ(R_D+R_S)` เพิ่มขึ้น (ถ้า `V_DD, R_D` คงที่) เช่น EE02 `R_S 1→2` ให้ `I_DQ 2.000 → 1.219 mA`, `V_GSQ −2.000 → −2.438 V`; และ EE03 `R_S 1→2` ให้ `I_DQ 4.127 → 2.404 mA` (แรงขึ้นเพราะไม่มี feedback ตรงจาก Source เท่า self-bias แต่ทิศเดียวกัน)

**4. Feedback Bias และ Self-Bias ต่างกันอย่างไรในการกำหนด V_GS?**
- **Self-Bias:** `V_G = 0` (เกตอ้างกราวด์ผ่าน R_G, `I_G=0`) → `V_GS = −I_D R_S` ขึ้นกับกระแสและ `R_S` เท่านั้น (ไม่ขึ้นกับ `R_D`/`V_DD`)
- **Drain-to-Gate Feedback (EE09):** เกตต่อกับ Drain ผ่าน R_G (`I_G≈0 → V_G = V_D`) → `V_GS = V_D − V_S = V_DS = V_DD − I_D(R_D+R_S)`; มีป้อนกลับจากทั้ง `R_D` และ `R_S` และบังคับ `V_GS = V_DS` (สำหรับ RS=0, `V_GS=V_D=V_DD−I_D R_D`) ทำให้กระแส Q ไวต่อการเปลี่ยน K น้อยกว่าแบบ Fixed (EE09 `K 1→2` ให้ `I_DQ 4.000→4.270 mA` เท่านั้น)

**5. เพราะเหตุใดผล Q จากสมการเดียวอาจไม่ใช่ Q ที่ใช้งานได้จริง?**
เพราะสมการอุปกรณ์ (Shockley / Square-law) เป็นสมการของบริเวณ **Saturation** ภายใต้สมมติฐานอุดมคติ; รากที่แก้ได้อาจ:
- อยู่นอกช่วงนำกระแส → ต้องเป็น **Cutoff** (เช่น EE07 `V_G=1 < V_T`; EE08 ราก `V_GS=−4` ใช้ไม่ได้) หรือ **Invalid** (เช่น JFET `V_GS=+1 > 0`)
- อยู่นอกบริเวณ Saturation → `V_DS < V_GS − V_*` (Ohmic/triode) หรือ `V_DS ≤ 0` เพราะ `V_DD`/`R_D`/`R_S` ไม่สามารถรองรับกระแสนั้นได้ (เช่น EE02 `V_DD=6` → `V_DS=0 < 2 V` ต้อง WARNING; EE06 `R1=100` → `V_DS=−1.337 V`; EE07 `K=2` → `V_DS=−1 V`)
- ไม่มี physical root ที่ตัดกันในช่วงที่แบบจำลองใช้ได้ (เช่น bias line ไม่ตัด Transfer curve ในช่วง `V_GS > V_P`)
ดังนั้นระบบจึงต้องตรวจ Operating Region และข้อจำกัดของวงจรทุกครั้งก่อนประกาศว่า Q-point ใช้ได้ (ER-02)

---

## 8. วิธีรันซ้ำเพื่อตรวจสอบ

```powershell
# 1) ติดตั้ง dependency (Flask + matplotlib)
python -m pip install -r requirements.txt

# 2) ตรวจ EE01–EE09 + model limits และ export กราฟ/หลักฐานลง outputs/lab06/
python src/verify_lab06.py --export

# 3) เปิด Web app
python app.py
# เปิด browser: http://127.0.0.1:5000
```

- ตรวจ API เร็ว ๆ (ไม่เปิด browser) ก็ได้:
  `curl -X POST http://127.0.0.1:5000/api/solve -H "Content-Type: application/json" -d "{\"device\":\"jfet\",\"bias\":\"self\",\"params\":{\"vdd\":15,\"rd\":2,\"rs\":1,\"idss\":8,\"vp\":-4}}"`
- สคริปต์ Lab 05 เดิมยังใช้ได้: `python src/main.py verify` (J1–J6 ผ่าน 6/6)

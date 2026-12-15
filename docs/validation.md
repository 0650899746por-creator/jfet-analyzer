# JFET Analyzer — Engineering Verification (`docs/validation.md`)

> ตรวจผลที่ **รันจริง** เทียบกับสมการอ้างอิงที่คำนวณด้วยมือ หน่วยทั้งหมดเป็น mA / kΩ / V
> คำสั่งรันชุดทดสอบซ้ำได้: `python src/main.py verify` → ผลจริง **6/6 PASS**

## 1. วิธีคำนวณอ้างอิง (แสดงการแทนค่า)

### Transfer — กรณี J3 (`I_DSS = 8 mA, V_P = −4 V, V_GS = −2 V`)

\[
I_D = I_{DSS}\left(1-\frac{V_{GS}}{V_P}\right)^2
    = 8\left(1-\frac{-2}{-4}\right)^2
    = 8(1-0.5)^2
    = 8(0.25) = 2.0\ \text{mA}
\]

โปรแกรมให้ `I_D = 2.0000 mA` → ตรงกัน

### Self-Bias — กรณี J4 (`V_DD=15 V, R_D=2 kΩ, R_S=1 kΩ, I_DSS=8 mA, V_P=−4 V`)

แทน `V_GS = −I_D·R_S` ลงใน Shockley (หน่วย mA·kΩ = V):

\[
I_D = 8\left(1-\frac{-I_D(1)}{-4}\right)^2 = 8\left(1-\frac{I_D}{4}\right)^2
\]

\[
I_D = 8 - 4I_D + \frac{I_D^2}{2}
\quad\Rightarrow\quad I_D^2 - 10I_D + 16 = 0
\quad\Rightarrow\quad I_D = 8\ \text{หรือ}\ 2\ \text{mA}
\]

**การเลือกราก (physical root):**

- `I_D = 8 mA` → `V_GS = −8·1 = −8 V` ซึ่ง **น้อยกว่า** `V_P = −4 V` → อยู่นอกช่วง `V_P ≤ V_GS ≤ 0` → **ปฏิเสธ** (เป็น root จากการ extrapolate สมการกำลังสองเกินช่วง cutoff)
- `I_D = 2 mA` → `V_GS = −2·1 = −2 V` อยู่ในช่วง `[−4, 0]` → **ยอมรับ** ตรวจกลับ: `8(1−(−2)/(−4))² = 2 mA` ✓

\[
V_{DS} = V_{DD} - I_D(R_D+R_S) = 15 - 2(2+1) = 9.0\ \text{V}
\]
\[
V_{GS}-V_P = -2-(-4) = 2.0\ \text{V}
\quad\Rightarrow\quad 9.0 \ge 2.0\ \text{→ Saturation OK}
\]

โปรแกรมให้ `I_DQ=2.0000 mA, V_GSQ=−2.0000 V, V_DSQ=9.0000 V, status=valid` → ตรงกัน

## 2. ตารางผลการรันจริง (Input → Expected → Observed → PASS/FAIL)

| Case | อินพุต / เงื่อนไข | Expected | Observed (จากโปรแกรม) | ผล |
|---|---|---|---|---|
| **J1** | `I_DSS=8 mA, V_P=−4 V, V_GS=0 V` | `I_D = I_DSS = 8 mA` | `I_D = 8.0000 mA` | **PASS** |
| **J2** | `I_DSS=8, V_P=−4, V_GS=V_P=−4 V` | Cutoff, `I_D ≈ 0` | `I_D = 0.0000 mA`, `region=cutoff` | **PASS** |
| **J3** | `I_DSS=8, V_P=−4, V_GS=−2 V` | `I_D = 2 mA` (Shockley) | `I_D = 2.0000 mA` | **PASS** |
| **J4** | `V_DD=15, R_D=2, R_S=1, I_DSS=8, V_P=−4` | `I_DQ=2 mA, V_GSQ=−2 V, V_DSQ=9 V, valid` | `IDQ=2.0000mA, VGSQ=−2.0000V, VDSQ=9.0000V, valid` | **PASS** |
| **J5** | เปลี่ยนเฉพาะ `V_DD=6 V` (ค่าอื่นตาม J4) | `V_DS=0 V < 2 V` → ต้องมี Warning | `VDSQ=0.0000V, min=2.0000V, status=warning` พร้อมข้อความ `Model not applicable...` | **PASS** |
| **J6** | `V_P=+4 V` หรือ `V_GS=+1 V` | Error message ชัดเจน ไม่แสดงผลปลอม | ทั้งสองกรณี raise `ValueError` (exit code 1) | **PASS** |

## 3. ผลลัพธ์เพิ่มเติมที่ตรวจด้วยตนเอง

- **เปลี่ยน `I_DSS`:** รัน `python src/main.py transfer --idss 12 --vp -4 --n 5` → ที่ `V_GS=0` ได้ `I_D = 12 mA` และจุดอื่นเปลี่ยนตาม (เช่น `V_GS=−2` ได้ `3 mA`) → ยืนยันว่ากราฟตอบสนองต่อ Input จริง ไม่ใช่ภาพคงที่
- **กราฟ Transfer:** `outputs/transfer_curve.png` มีแกน `V_GS (V)` และ `I_D (mA)` ครบ ข้อมูลตั้งแต่ `V_P` ถึง `0 V` (จุดแรก `0 mA`, จุดสุดท้าย `8 mA`) พร้อมจุด Q ที่ `(V_GSQ=−2 V, I_DQ=2 mA)`
- **กราฟ Self-Bias (load line):** `outputs/self_bias_loadline.png` แสดงเส้นโอนถ่ายตัดกับเส้นไบแอส `I_D = −V_GS/R_S` ที่จุด Q เดียว — ยืนยันว่า root ที่โปรแกรมเลือก (`−2 V, 2 mA`) เป็นจุดตัดทางฟิสิกส์ ไม่ใช่ root `−8 V/8 mA` ที่อยู่นอกช่วง (`V_GS < V_P`)
- **ข้อจำกัดของแบบจำลอง:** กรณี J5 โปรแกรมแจ้ง **Warning** แทนการอ้าง Q-point ที่เชื่อถือได้ เนื่องจากอุปกรณ์เข้าสู่บริเวณ ohmic/triode (`V_DS < V_GS − V_P`) ซึ่งอยู่นอกสมมติฐาน saturation

## 4. สรุป

ผ่านทั้ง 6 กรณี (อย่างน้อย 4 ตามที่กำหนด) มีการแสดงการแทนค่าสมการอ้างอิงทั้งฝั่ง Transfer (J3) และ Self-Bias (J4) พร้อมเหตุผลการเลือก physical root (`V_GS=−2 V` แทน `−8 V`) และตรวจ Physical Region แล้ว

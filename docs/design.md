# JFET Analyzer — Software Design

> ไฟล์นี้คือข้อกำหนดที่เขียนเองก่อนให้ AI สร้างโค้ด (Step 3–4)

## 1. Problem Statement

นักศึกษาวิศวกรรมไฟฟ้าต้องการโปรแกรม Python ขนาดเล็กสำหรับคำนวณ DC transfer characteristic ของ N-channel JFET (`I_D` เทียบ `V_GS`) และหาจุดทำงาน self-bias เมื่อกำหนดค่าอุปกรณ์และแหล่งจ่าย ประโยชน์ที่ได้คือตรวจคำตอบที่คำนวณด้วยมือได้อย่างรวดเร็ว พร้อมหน่วยที่ชัดเจนและการแจ้งเตือนเมื่อแบบจำลองอุดมคติใช้ไม่ได้

## 2. Functional Requirements (FR)

- **FR-01 — Transfer point:** รับ `I_DSS`, `V_P`, `V_GS` แล้วคืน `I_D` จาก `I_DSS(1 − V_GS/V_P)²` สำหรับ `V_P ≤ V_GS ≤ 0`, คืน 0 เมื่อ `V_GS ≤ V_P` (cutoff) และแจ้ง error เมื่อ `V_GS > 0` หรือ `V_P ≥ 0`
- **FR-02 — Transfer curve:** รับ `I_DSS`, `V_P` และจำนวนจุด `n` แล้วสร้างชุดข้อมูล `n` จุดตั้งแต่ `V_GS = V_P` ถึง `0 V` แบบกระจายสม่ำเสมอ (loop/array) สำหรับนำไปพล็อต
- **FR-03 — Plot:** พล็อตกราฟ `I_D (mA) vs V_GS (V)` แสดงชื่อแกน หน่วย grid พร้อมจุด Q และบันทึกเป็น `outputs/transfer_curve.png`; พล็อตคำตอบเชิงกราฟของ self-bias (transfer ตัดกับเส้น `I_D = −V_GS/R_S`) เป็น `outputs/self_bias_loadline.png`
- **FR-04 — Self-bias Q-point:** รับ `V_DD, R_D, R_S, I_DSS, V_P` แก้สมการ `V_GS = −I_D·R_S` ร่วมกับ Shockley ด้วย bisection บน `[V_P, 0]` แล้วคืน `I_DQ, V_GSQ, V_DSQ`
- **FR-05 — Region check & warning:** ตรวจ `V_DS ≥ V_GS − V_P` และแสดงสถานะ `valid` หรือ `warning (model not applicable)` พร้อมข้อความเตือน; ปฏิเสธพารามิเตอร์ที่ผิดด้วย error แทนการแสดงผลสำเร็จ
- **FR-06 — Verification runner:** รันชุดกรณีทดสอบ J1–J6 แล้วพิมพ์ตาราง `Input → Expected → Observed → PASS/FAIL`

## 3. Non-functional Requirements (NFR)

- **NFR-01 — Units explicit:** ใช้ข้อตกลง mA / kΩ / V ทั่วระบบ (`V = mA × kΩ`) และแสดงหน่วยกำกับทุกค่าที่พิมพ์ออกมา; ห้ามผสมหน่วยโดยไม่แปลง
- **NFR-02 — Fail fast, no false success:** ถ้าพารามิเตอร์ผิด (`I_DSS ≤ 0`, `V_P ≥ 0`, `V_DD/R_D/R_S ≤ 0`, `V_GS > 0`) ต้องแจ้ง error และไม่พิมพ์ผลคำนวณว่า successful
- **NFR-03 — Physical root only:** ต้องเลือก root ที่อยู่ใน `V_P ≤ V_GS ≤ 0` เท่านั้น และตรวจ saturation ก่อนอ้างว่าเป็น Q-point
- **NFR-04 — Reproducible & minimal:** ใช้เฉพาะ Python Standard Library + matplotlib ที่ติดตั้งอยู่; ไม่ใช้ Flask/ngspice/Pandas; รันด้วยคำสั่งสั้น ๆ จาก README ได้ซ้ำ

## 4. Acceptance Criteria (AC)

| รหัส | Input → Expected Behavior |
|---|---|
| AC-01 | `I_DSS=8, V_P=−4, V_GS=0` → `I_D = 8 mA` (เท่ากับ I_DSS) |
| AC-02 | `I_DSS=8, V_P=−4, V_GS=−4` → `I_D = 0 mA` (cutoff) |
| AC-03 | `I_DSS=8, V_P=−4, V_GS=−2` → `I_D = 2 mA` ตาม Shockley |
| AC-04 | `V_DD=15, R_D=2, R_S=1, I_DSS=8, V_P=−4` → `I_DQ≈2 mA, V_GSQ≈−2 V, V_DSQ≈9 V`, status = valid |
| AC-05 | เปลี่ยนเป็น `V_DD=6` → Q-point เดิมแต่ `V_DS=0 V < 2 V` → แสดง WARNING (model not applicable) |
| AC-06 | `V_P ≥ 0` หรือ `V_GS > 0` → error message ที่ชัดเจน และไม่มีผลคำนวณปลอม |

## 5. Input / Output Contract

**ข้อตกลงหน่วยที่เลือก:** `mA, kΩ, V` (ดังนั้น `V = mA × kΩ` โดยไม่ต้องคูณตัวแปลง)

| Input | ความหมาย | หน่วย | ช่วงที่ยอมรับ |
|---|---|---|---|
| `I_DSS` | Drain current ที่ `V_GS = 0` | mA | `> 0` |
| `V_P` | `V_GS(off)` แบบมีเครื่องหมาย (N-channel) | V | `< 0` |
| `V_GS` | Gate–source voltage สำหรับ transfer point | V | `V_P ≤ V_GS ≤ 0` |
| `V_DD` | Supply voltage | V | `> 0` |
| `R_D` | Drain resistance | kΩ | `> 0` |
| `R_S` | Source resistance | kΩ | `> 0` |
| `n` | จุดตัวอย่างกราฟ | – | `≥ 2` |

**Output:**

| Output | ความหมาย | หน่วย |
|---|---|---|
| `id_mA` | I_D ที่ V_GS เดียว / ค่ากราฟ | mA |
| `idq_mA` | Drain current ที่ Q-point | mA |
| `vgsq_V` | Gate–source voltage ที่ Q-point | V |
| `vdsq_V` | Drain–source voltage ที่ Q-point | V |
| `vds_sat_min_V` | ค่าต่ำสุดของ V_DS สำหรับ saturation = `V_GS − V_P` | V |
| `status` | `valid` / `warning` / `out_of_range` / `cutoff` | – |
| `warnings` | รายการข้อความเตือน | – |

**กรณีที่ให้คำตอบไม่ได้อย่างน่าเชื่อถือ:** `V_GS > 0` (gate forward bias), `V_P ≥ 0`, `I_DSS ≤ 0`, หรือ `V_DS < V_GS − V_P` (โปรแกรมแสดง warning แทนการอ้าง Q-point ที่เชื่อถือได้)

## 6. Out-of-Scope

AC analysis, MOSFET, P-channel JFET, ngspice/SPICE, Flask/Web UI, GUI, Pandas, unit-test framework, non-ideal/thermal effects

## 7. Architecture / Data Flow

```mermaid
flowchart LR
    A["User Inputs<br/>CLI args / function call"] --> B["Validate<br/>units &amp; ranges"]
    B -->|invalid| E["Error / Warning<br/>no false result"]
    B -->|valid| C["Transfer Model<br/>jfet_model.py"]
    B -->|valid| D["Self-Bias Solver<br/>self_bias.py"]
    C --> F["Results<br/>table + transfer_curve.png"]
    D --> F
    F --> G["Student Verify<br/>docs/validation.md"]
```

### หน้าที่ของแต่ละโมดูล

| โมดูล | รับอะไร | ทำอะไร | ส่งอะไร |
|---|---|---|---|
| `jfet_model.py` | `idss, vp, vgs` | ตรวจค่า, แยก region, คำนวณ Shockley | `drain_current()` → dict `{id_mA, vgs_V, region, note}`; `transfer_curve()` → list[dict] |
| `self_bias.py` | `vdd, rd, rs, idss, vp` | bisection บน `[V_P, 0]`, คำนวณ Q-point, ตรวจ saturation | `solve_self_bias()` → dict `{idq_mA, vgsq_V, vdsq_V, status, warnings, ...}` |
| `main.py` | CLI subcommands `plot / transfer / bias / verify` | เรียกโมดูล, พิมพ์ตาราง, บันทึกกราฟ | ผลลัพธ์ทางหน้าจอ + `outputs/transfer_curve.png` + `outputs/self_bias_loadline.png` |

## 8. Design Decision / Approval

**Design reviewed and approved by me.** ฉันเลือกโครงสร้างนี้เพราะ (1) แยก Transfer กับ Self-Bias ให้รันและตรวจทีละส่วนได้ตามลำดับ Step 5 → 6, (2) ข้อตกลงหน่วย mA/kΩ/V ทำให้ `V = mA × kΩ` ไม่ต้องแปลงและลดความผิดพลาด, และ (3) การใช้ bisection บนช่วง `[V_P, 0]` การันตีว่าได้ root ที่ถูกต้องทางฟิสิกส์โดยอัตโนมัติ พร้อมตรวจ saturation ก่อนรายงานผล

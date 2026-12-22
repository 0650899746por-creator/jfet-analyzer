# Lab 06 — Ideas (ก่อนใช้ AI) และ AI Review

> ต่อยอดจาก `jfet-analyzer` ของ Lab 05 โดยไม่แก้ของเดิม (`src/jfet_model.py`, `src/self_bias.py`, `src/main.py` ยังใช้งานได้เหมือนเดิม)
> เป้าหมาย Lab 06: วิเคราะห์ DC Q-point ของ FET 3 ตระกูล (JFET, d-MOSFET, e-MOSFET) กับวิธีไบอัส 4 แบบ ผ่าน Web UI ที่เลือก/ปรับค่าแล้วเห็น Q-point และกราฟเปลี่ยนตามจริง

## 1. ก่อนใช้ AI (brainstorm ของนักศึกษา)

### 1.1 ตีความโจทย์จากใบงาน

- ใบงานกำหนด **เฉพาะความต้องการทางวิศวกรรม** ไม่กำหนดภาษา/Framework/หน้าตา จึงเลือกสิ่งที่ต่อยอด repo เดิมได้ง่ายที่สุด
- ต้องรองรับ **9 คู่ Device–Bias (EE01–EE09)**:

| รหัส | Device | Bias | สมการอุปกรณ์ | ความสัมพันธ์ไบอัส |
|---|---|---|---|---|
| EE01 | JFET | Fixed | `I_D = I_DSS(1 − V_GS/V_P)²` | `V_GS = V_G` (R_S = 0) |
| EE02 | JFET | Self | Shockley | `V_GS = −I_D·R_S` |
| EE03 | JFET | Voltage-Divider | Shockley | `V_G = V_DD·R2/(R1+R2)`, `V_GS = V_G − I_D·R_S` |
| EE04 | d-MOSFET | Fixed | Shockley (ใช้ได้ถึง V_GS > 0) | `V_GS = V_G` |
| EE05 | d-MOSFET | Self | Shockley | `V_GS = −I_D·R_S` |
| EE06 | d-MOSFET | Voltage-Divider | Shockley | `V_GS = V_G − I_D·R_S` |
| EE07 | e-MOSFET | Fixed | `I_D = K(V_GS − V_T)²` | `V_GS = V_G` |
| EE08 | e-MOSFET | Voltage-Divider | Square-law | `V_GS = V_G − I_D·R_S` |
| EE09 | e-MOSFET | Feedback | Square-law | `V_GS = V_DD − I_D·(R_D+R_S)` (Gate ต่อ Drain ผ่าน R_G) |

- จุดที่ต้องระวังทางวิศวกรรม:
  1. **Physical root:** สมการเมื่อแทนกันเป็น quadratic อาจมี 2 ราก ต้องเลือกรากที่อยู่ในช่วงนำกระแสจริง (`V_GS > V_P` สำหรับ Shockley, `V_GS > V_T` สำหรับ e-MOSFET, และ JFET ต้อง `V_GS ≤ 0`)
  2. **Cutoff:** ต้องรายงาน `I_DQ ≈ 0` ไม่ใช่แทนสมการแล้วได้ค่าติดลบ/ค่าที่ผิด
  3. **Operating region:** ตรวจ `V_DS ≥ V_GS − V_P` (JFET/d-MOSFET) หรือ `V_DS ≥ V_GS − V_T` (e-MOSFET) ทุกครั้ง; ถ้าไม่ผ่านต้องขึ้น WARNING ไม่ใช่ MODEL VALID
  4. **Node voltages:** ต้องแสดง `V_G, V_S, V_D, V_DS` ให้ตรวจย้อนสมการได้
  5. **R_G ในอุดมคติ DC:** `I_G = 0` ดังนั้น R_G ไม่ทำให้เกิดแรงดันตก แต่ต้องอธิบายว่าทำไมจึงมี R_G ในวงจร (ยึดเกต/ป้อนกลับ)

### 1.2 ไอเดียระบบ

- คงแกนคำนวณเป็น Python เพื่อใช้ซ้ำกราฟ matplotlib เดิม และตรวจสอบด้วย CLI ได้
- ทำ **Web app ด้วย Flask** (ติดตั้งเพิ่มได้ด้วย pip) เสิร์ฟหน้าเดียว + API JSON:
  - `POST /api/solve` รับ `device`, `bias`, `params` → คืน Q-point, node voltages, สถานะ, คำเตือน, สมการ, กราฟ base64
  - หน้า UI: แผงควบคุมด้านซ้าย (เลือก Case preset EE01–EE09 / Device / Bias + ช่องกรอกพารามิเตอร์ตามวงจร) แผงผลลัพธ์ด้านขวา (การ์ดค่า Q-point, badge สถานะ, กล่องคำเตือน, สมการ + region check, กราฟ 2 รูป)
- **กราฟ 2 ชนิดตามใบงาน:**
  - A: Transfer characteristic (เส้นอุปกรณ์) + Bias line ในระบบแกนเดียวกัน (`V_GS` vs `I_D`) ชี้จุดตัด Q
  - B: DC Drain Load Line (`V_DS` vs `I_D`) วาง Q และระบายสีบริเวณ Ohmic/triode (`V_DS < V_GS − V_*`)
- **Schematic (SVG) สร้างเอง** เปลี่ยนตาม Device/Bias และสะท้อนค่าล่าสุด: สัญลักษณ์ JFET / d-MOSFET (channel ต่อเนื่อง) / e-MOSFET (channel ขาดเป็นช่วง) พร้อมตำแหน่ง R_D, R_S, R1, R2, R_G, แหล่ง V_DD/V_G และขั้วแบตเตอรี่ตามเครื่องหมาย V_G
- **กันความสับสนของ response:** ถ้าผู้ใช้เปลี่ยนค่าถี่ ๆ ต้องไม่ให้ผลของ request เก่ามาทับผลใหม่ → serialize/coalesce request และใช้ sequence guard

### 1.3 สิ่งที่ยังไม่ทำ (นอกขอบเขต)

- ไม่ทำ transient/AC, ไม่มี temperature model, ไม่มี ngspice, ไม่รองรับ P-channel, ไม่มี login/database
- ไม่แก้โค้ด/เอกสาร Lab 05 เดิม (เพิ่มไฟล์ใหม่และเพิ่มส่วน Lab 06 ใน README)

## 2. AI Review (ตรวจไอเดียหลังลงมือ / สิ่งที่ AI ช่วยจับ)

- **ตรวจ coverage EE01–EE09:** จับคู่ device–bias ตามตารางใบงานและเพิ่ม validation ปฏิเสธคู่ที่ไม่อยู่ในขอบเขต (เช่น JFET + Feedback) พร้อมข้อความอธิบาย
- **ตรวจสมการ:** ยืนยันว่ากรณี Feedback ที่มี R_S ต้องเป็น `V_GS = V_DD − I_D(R_D+R_S)` ไม่ใช่แค่ `−I_D R_D`; และ `V_G = V_D` (ไม่ใช่ `V_DD`) เพราะเกตต่อกับเดรนหลัง R_D
- **ตรวจ cutoff ของ e-MOSFET divider:** ถ้า `V_G ≤ V_T` ต้องคืน cutoff ทันที (ไม่เลือก quadratic root ที่ติดลบ)
- **ตรวจ model limit:** พบว่า EE02 ที่ `V_DD = 6 V` ให้ `V_DS = 0 V < V_GS − V_P = 2 V` จึงต้องเป็น WARNING; ตรวจซ้ำว่า UI ไม่แสดง MODEL VALID
- **ตรวจ region boundary บนกราฟ:** เพิ่มเส้นประ/แถบสี Ohmic region (`V_DS < V_GS − V_*`) และแถบสีแดง `V_GS > 0` บนกราฟ JFET เพื่อไม่ให้ตีความผิดว่าเป็นบริเวณใช้งาน
- **ตรวจ scaling ของกราฟ:** พบว่าเดิม EE09 (feedback) แกน y บวมถึง ~120 mA เพราะวาด curve ถึง `V_GS = V_DD = 12 V` ทำให้ Q เล็กมาก → เปลี่ยนเป็นเลือกช่วงแกนจากคำแหน่ง Q และจุดที่กระแสถึงเพดานที่มองเห็นได้
- **ตรวจ UI race condition:** ตอนสลับ Case เร็ว ๆ พบว่า response ของ Case ก่อนหน้าทับ Case ใหม่ได้ → แก้ด้วยการส่ง request ทีละตัว + coalesce + sequence guard และทดสอบสลับทั้ง 9 Case ผ่าน browser แล้ว
- **ตรวจ input sync:** ตอนสลับ Case ขณะ input ยัง focus อยู่ ค่าในช่องไม่ตรงกับ state → แก้ให้ `writeParamsToInputs()` เขียนค่าทั้งหมดจาก state เสมอ
- **ตรวจ validation ฝั่ง API:** เพิ่มการปฏิเสธค่าที่ไม่ใช่ตัวเลข (`NaN`/ข้อความ) และค่าผิดช่วง (`V_DD ≤ 0`, `R_S < 0`, `V_P ≥ 0`, `K ≤ 0`, `V_T ≤ 0`, `R1/R2 ≤ 0`) พร้อมเคลียร์ผลลัพธ์เดิมใน UI
- **ตรวจว่านิยาม/หน่วยชัด:** ทุกช่องกรอกมีหน่วย (V, kΩ, mA, mA/V²), ผลลัพธ์ติดหน่วยทุกช่อง, Graph axes มีหน่วย, และ schematic แสดงค่าตาม input ล่าสุด

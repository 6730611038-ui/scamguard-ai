# ScamGuard AI

ระบบช่วยประเมินความเสี่ยงข้อความภาษาไทยด้วย Gemini 3.5 Flash-Lite สำหรับ PBL Project 3 (Generative AI) ผู้ใช้เลือก Zero-shot หรือ Few-shot แล้วดูระดับความเสี่ยง หลักฐาน เหตุผล และคำแนะนำ ผลลัพธ์ไม่ใช่คำยืนยันว่าข้อความปลอดภัยหรือผู้ส่งเป็นมิจฉาชีพ

เว็บไซต์ที่เผยแพร่และทดสอบแล้ว: https://scamguard-ai-6730611038.streamlit.app/

## ทดลองใช้งานในเครื่อง

ใช้ Python 3.10 ขึ้นไป:

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

ตั้งค่า `GEMINI_API_KEY` เป็น environment variable หรือใส่ในไฟล์ `.streamlit/secrets.toml` เฉพาะเครื่องของตน:

```toml
GEMINI_API_KEY = "YOUR_KEY_HERE"
```

ไฟล์ secrets ถูกกันออกจาก Git ด้วย `.gitignore` และต้องไม่ส่งให้ผู้อื่น

## เผยแพร่ฟรีด้วย Streamlit Community Cloud

1. อัปโหลดไฟล์โครงการขึ้น GitHub โดยไม่อัปโหลดคีย์หรือไฟล์ secrets
2. เข้า [Streamlit Community Cloud](https://share.streamlit.io/) แล้วเลือก repository, branch `main`, และ entry point `streamlit_app.py`
3. เพิ่ม `GEMINI_API_KEY` ใน **Advanced settings → Secrets** หรือ App settings → Secrets โดยให้เจ้าของคีย์กรอกเอง
4. เปิด URL ที่ระบบสร้างและทดสอบข้อความสมมติทั้งกรณีเสี่ยงต่ำและสูง

การเผยแพร่ Streamlit Community Cloud ฟรีตาม [เอกสารทางการ](https://docs.streamlit.io/deploy/streamlit-community-cloud) ส่วนการเรียก Gemini API อยู่ภายใต้โควตา/เงื่อนไขของบัญชี Google ที่ใช้ ไม่ควรเปิดการเรียกเก็บเงินสำหรับโครงการงบ 0 บาท

## การทดลองและหลักฐาน

- `dataset.csv`: ข้อความสมมติ 30 ข้อความ แบ่ง low, medium, high อย่างละ 10
- `predictions.csv`: ผลเรียก API สำเร็จ 60 แถว (30 ข้อความ × 2 วิธี Prompt) เก็บคำตอบจริงของโมเดล `gemini-3.5-flash-lite`
- `metrics.json`: สรุป Accuracy, Macro Precision, Macro Recall, Macro F1 และ confusion matrix จากผลที่บันทึก
- `evaluate.py`: ขั้นตอนทดลองเดิม **ไม่ต้องรันซ้ำเพื่อเผยแพร่เว็บ** เพราะจะเรียก API
- `app.py`: เกณฑ์ความเสี่ยง, Prompt, การลดข้อมูลบางรูปแบบ, การเรียก Gemini และการตรวจ JSON
- `streamlit_app.py`: หน้าตาเว็บสำหรับใช้งานจริง
- `ScamGuard_AI.ipynb`: notebook ต้นฉบับที่เก็บไว้เป็นหลักฐาน
- `report.py`: สร้างรายงาน Word จาก CSV และ JSON ที่เก็บไว้โดยไม่เรียก API

ติดตั้งส่วนของการประเมินผลเพิ่มเติมเมื่อจำเป็นด้วย `pip install -r requirements-analysis.txt` ผล 100% เป็นเพียงผลบนชุดข้อมูลสมมติขนาดเล็กนี้ ไม่ใช่การรับประกันการใช้กับข้อความจริง ทั้งสองวิธีได้คะแนนเท่ากันในชุดนี้ จึงยังสรุปไม่ได้ว่าวิธีใดดีกว่า

## ความเป็นส่วนตัวและข้อจำกัด

ก่อนส่งข้อความไปยัง Gemini API ผู้ใช้ควรลบข้อมูลส่วนบุคคลด้วยตนเอง `sanitize()` ปกปิดอีเมลและเลขติดกัน 6 หลักขึ้นไปบางกรณี แต่ไม่ครอบคลุมข้อมูลทุกแบบ ระบบไม่เปิดลิงก์จากข้อความที่รับเข้า และตรวจรูปแบบคำตอบก่อนแสดงผล อย่างไรก็ตาม โมเดลอาจตอบผิดหรือสร้างเหตุผลที่ไม่น่าเชื่อถือได้ ให้ตรวจสอบกับผู้ส่งผ่านช่องทางทางการเสมอ

แหล่งที่มา: ข้อกำหนด PBL Project 3 ของรายวิชา, ชุดข้อความสมมติที่สร้างเพื่อโครงการ, [Gemini API](https://ai.google.dev/gemini-api/docs), [Streamlit](https://docs.streamlit.io/), [scikit-learn model evaluation](https://scikit-learn.org/stable/modules/model_evaluation.html)

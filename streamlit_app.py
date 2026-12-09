"""Public interface for the ScamGuard AI text risk assessment."""

import os

import streamlit as st

st.set_page_config(page_title="ScamGuard AI", page_icon="🛡️", layout="centered")

st.title("🛡️ ScamGuard AI")
st.subheader("ช่วยประเมินความเสี่ยงของข้อความภาษาไทย")
st.info(
    "ผลลัพธ์เป็นการประเมินเบื้องต้นจากข้อความเท่านั้น "
    "ไม่ยืนยันว่าผู้ส่งเป็นมิจฉาชีพหรือข้อความนั้นปลอดภัย"
)
st.caption(
    "ก่อนวิเคราะห์ โปรดลบชื่อ เบอร์โทร รหัส OTP เลขบัญชี และข้อมูลส่วนบุคคล "
    "เพราะข้อความจะถูกส่งไปยัง Gemini API"
)

key = os.getenv("GEMINI_API_KEY")
if not key:
    try:
        key = st.secrets["GEMINI_API_KEY"]
    except (FileNotFoundError, KeyError):
        key = None
if key:
    os.environ["GEMINI_API_KEY"] = key
else:
    st.error("ระบบยังไม่ได้ตั้งค่า Gemini API key ใน Streamlit secrets")
    st.stop()

os.environ.setdefault("GEMINI_MODEL", "gemini-3.5-flash-lite")
from app import analyze  # noqa: E402: load after configuring the model and key

message = st.text_area(
    "ข้อความที่ต้องการตรวจสอบ",
    placeholder="วางข้อความที่สงสัย (ลบข้อมูลส่วนบุคคลก่อน)",
    height=180,
    max_chars=3000,
)
mode = st.radio(
    "รูปแบบคำสั่งให้ AI",
    ("Zero-shot", "Few-shot"),
    index=1,
    horizontal=True,
    help="Zero-shot ไม่มีตัวอย่าง; Few-shot มีตัวอย่างระดับความเสี่ยง 3 แบบ",
)

if st.button("วิเคราะห์ข้อความ", type="primary"):
    if not message.strip():
        st.warning("กรุณากรอกข้อความก่อน")
    else:
        try:
            with st.spinner("กำลังวิเคราะห์..."):
                result = analyze(message, mode)
        except Exception:
            st.error("วิเคราะห์ไม่สำเร็จ กรุณาตรวจการเชื่อมต่อและลองใหม่ภายหลัง")
        else:
            st.subheader("ผลการวิเคราะห์")
            risk = result["risk"]
            if risk == "low":
                st.success("🟢 ความเสี่ยงต่ำ: ไม่พบสัญญาณชัดเจนในข้อความนี้")
            elif risk == "medium":
                st.warning("🟡 ความเสี่ยงปานกลาง: ควรตรวจสอบเพิ่มเติม")
            else:
                st.error("🔴 ความเสี่ยงสูง: มีสัญญาณที่ควรระวัง")

            st.markdown("#### หลักฐานจากข้อความ")
            for item in result["evidence"]:
                st.write(f"• {item}")
            st.markdown("#### เหตุผล")
            st.write(result["reason"])
            st.markdown("#### คำแนะนำ")
            st.write(result["advice"])

st.divider()
st.caption("อย่าคลิกลิงก์ โอนเงิน หรือเปิดเผย OTP จากข้อความที่น่าสงสัย ตรวจสอบผ่านช่องทางทางการด้วยตนเอง")
st.caption("ScamGuard AI | PBL Project 3 | Gemini 3.5 Flash-Lite")

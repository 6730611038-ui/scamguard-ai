"""Build the Thai PBL Project 3 report from the preserved experiment files."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
BASE = HERE if (HERE / "dataset.csv").exists() else HERE.parent / "outputs" / "ScamGuard_Submission"
OUT = BASE.parent
REPO = "https://github.com/6730611038-ui/scamguard-ai"


def set_font(style, size, bold=False, color=(32, 43, 57)):
    style.font.name = "Tahoma"
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(*color)
    rpr = style._element.get_or_add_rPr()
    rf = rpr.rFonts
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    rf.set(qn("w:eastAsia"), "Tahoma")
    rf.set(qn("w:cs"), "Tahoma")


def shade(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, header in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = header
        shade(c, "E8EFF8")
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for run in c.paragraphs[0].runs:
            run.bold = True
    for ri, values in enumerate(rows):
        cells = t.add_row().cells
        for i, value in enumerate(values):
            cells[i].text = str(value)
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if ri % 2:
                shade(cells[i], "F7F9FC")
    if widths:
        for row in t.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)
    for row in t.rows:
        trpr = row._tr.get_or_add_trPr()
        trpr.append(OxmlElement("w:cantSplit"))
    for row in t.rows[:-1]:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph._p.get_or_add_pPr().append(OxmlElement("w:keepNext"))
    return t


def para(doc, text, style=None):
    return doc.add_paragraph(text, style=style)


def heading(doc, text, level=1):
    return doc.add_heading(text, level)


def build(name, student, website):
    data = list(csv.DictReader((BASE / "dataset.csv").open(encoding="utf-8-sig", newline="")))
    predictions = list(csv.DictReader((BASE / "predictions.csv").open(encoding="utf-8-sig", newline="")))
    metrics = {m["mode"]: m for m in json.loads((BASE / "metrics.json").read_text(encoding="utf-8"))}
    assert len(data) == 30 and len({r["id"] for r in data}) == 30
    assert Counter(r["label"] for r in data) == {"low": 10, "medium": 10, "high": 10}
    assert len(predictions) == 60
    lookup = {r["id"]: r for r in data}
    for mode in ("Zero-shot", "Few-shot"):
        rows = [r for r in predictions if r["mode"] == mode]
        assert len(rows) == 30 and len({r["id"] for r in rows}) == 30
        assert all(r["status"] == "ok" and r["model"] == "gemini-3.5-flash-lite" for r in rows)
        assert all(r["expected"] == lookup[r["id"]]["label"] for r in rows)
        assert all(r["predicted"] == r["expected"] for r in rows)
        assert all(all(e in lookup[r["id"]]["message"] for e in json.loads(r["evidence"])) for r in rows)
        assert metrics[mode]["n"] == 30 and metrics[mode]["accuracy"] == 1.0

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.9)
    sec.bottom_margin = Cm(1.7)
    sec.left_margin = Cm(2.15)
    sec.right_margin = Cm(2.15)
    for style_name, size, bold, color in [
        ("Normal", 10.5, False, (32, 43, 57)),
        ("Title", 22, True, (0, 0, 0)),
        ("Heading 1", 15, True, (22, 61, 104)),
        ("Heading 2", 11.5, True, (22, 61, 104)),
    ]:
        set_font(doc.styles[style_name], size, bold, color)
    normal = doc.styles["Normal"]
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.12
    for h in ("Heading 1", "Heading 2"):
        doc.styles[h].paragraph_format.space_before = Pt(11)
        doc.styles[h].paragraph_format.space_after = Pt(5)
        doc.styles[h].paragraph_format.keep_with_next = True

    title_props = doc.styles["Title"]._element.get_or_add_pPr()
    old_border = title_props.find(qn("w:pBdr"))
    if old_border is not None:
        title_props.remove(old_border)
    no_border = OxmlElement("w:pBdr")
    for side in ("top", "left", "bottom", "right", "between"):
        edge = OxmlElement(f"w:{side}")
        edge.set(qn("w:val"), "nil")
        no_border.append(edge)
    title_props.append(no_border)

    title = doc.add_paragraph(style="Title")
    title.add_run("รายงานโครงงาน ScamGuard AI")
    p = para(doc, "ระบบช่วยประเมินความเสี่ยงข้อความหลอกลวงภาษาไทยด้วย Generative AI")
    p.style = doc.styles["Heading 2"]
    para(doc, "Project Based Learning  โครงการที่ 3  Generative AI")
    table(doc, ["ข้อมูลโครงงาน", "รายละเอียด"], [
        ("ผู้จัดทำ", name or "รหัสนักศึกษา " + student),
        ("รหัสนักศึกษา", student),
        ("กำหนดส่ง", "10 ธันวาคม 2569"),
        ("Source code", REPO),
        ("เว็บไซต์", website or "อยู่ระหว่างเผยแพร่บน Streamlit Community Cloud"),
    ], [3.5, 13])
    heading(doc, "บทคัดย่อ")
    para(doc, "ScamGuard AI รับข้อความภาษาไทยและใช้ Gemini 3.5 Flash-Lite ประเมินความเสี่ยงเป็นต่ำ ปานกลาง หรือสูง พร้อมยกหลักฐานจากข้อความ เหตุผล และคำแนะนำ โครงงานเปรียบเทียบ Zero-shot กับ Few-shot บนข้อความสมมติ 30 ข้อความ โดยใช้ข้อความชุดเดียวกันทั้งสองวิธี ผลการเรียก API ที่บันทึกสำเร็จ 60 รายการให้ Accuracy, Macro Precision, Macro Recall และ Macro F1 เท่ากับ 1.00 ทั้งสองวิธีบนชุดทดสอบนี้ ผลดังกล่าวไม่ยืนยันความแม่นยำกับข้อความจริง ซึ่งมีรูปแบบหลากหลายกว่าชุดตัวอย่าง")

    heading(doc, "1 ปัญหา วัตถุประสงค์ และขอบเขต")
    para(doc, "ข้อความหลอกลวงมักอาศัยการเร่งให้ตัดสินใจ การอ้างรางวัล พัสดุ หรือหน่วยงาน และการขอเงินหรือข้อมูลลับ ผู้ใช้ SMS และแชตทั่วไปอาจต้องการเครื่องมือช่วยสังเกตสัญญาณในข้อความ โครงงานนี้มุ่งให้ระบบอธิบายเหตุผลที่ตรวจสอบได้จากข้อความและเสนอวิธีปฏิบัติที่ปลอดภัย โดยไม่ตัดสินตัวตนหรือเจตนาของผู้ส่ง")
    para(doc, "ขอบเขตคือข้อความภาษาไทยไม่เกิน 3,000 ตัวอักษร ผู้ใช้เลือกวิธี Prompt ได้ 2 แบบ ระบบไม่เปิดลิงก์ ไม่ตรวจสอบบัญชี เว็บไซต์ หรือผู้ส่ง และไม่ใช้ข้อมูลส่วนบุคคลจริงในการทดลอง ระดับ low หมายถึงไม่พบสัญญาณชัดเจนในข้อความที่เห็นเท่านั้น ไม่ได้แปลว่าปลอดภัย")
    heading(doc, "2 ข้อมูลและการเตรียมข้อมูล")
    para(doc, "ชุดข้อมูล dataset.csv สร้างเป็นสถานการณ์สมมติ 30 ข้อความ มีป้ายกำกับ low, medium และ high อย่างละ 10 ข้อความ low คือข้อความทั่วไปที่ไม่มีสัญญาณชัดเจน medium คือข้อความคลุมเครือที่ควรตรวจสอบ และ high คือข้อความที่มีสัญญาณรุนแรง เช่น ขอ OTP หรือเงินล่วงหน้า ข้อมูลไม่ใช่ข้อความจากผู้เสียหายและไม่ใช้เพื่อฝึกน้ำหนักโมเดล")
    para(doc, "ข้อความถูกตรวจว่าไม่ว่างและยาวไม่เกิน 3,000 ตัวอักษร ก่อนส่ง API โค้ดปกปิดอีเมลและลำดับเลขที่ติดกันอย่างน้อย 6 หลักบางกรณี การปกปิดนี้ไม่ครอบคลุมเบอร์โทรที่มีเว้นวรรค ชื่อ หรือ OTP สั้น ผู้ใช้ต้องลบข้อมูลลับเองก่อนกดวิเคราะห์")
    table(doc, ["ระดับ", "จำนวน", "ตัวอย่างจากชุดทดสอบ"], [
        ("low", 10, lookup["1"]["message"]),
        ("medium", 10, lookup["11"]["message"]),
        ("high", 10, lookup["21"]["message"]),
    ], [2.5, 2, 12])

    heading(doc, "3 โมเดล เครื่องมือ และโครงสร้างระบบ")
    para(doc, "โครงการใช้ Python, Google Gen AI SDK, Gemini API และโมเดล gemini-3.5-flash-lite ซึ่งเป็นโมเดลสำเร็จรูป ไม่ได้ฝึกหรือ fine-tune ใหม่ หน้าใช้งานจริงพัฒนาด้วย Streamlit ส่วน pandas และ scikit-learn ใช้สรุปผลการทดลองใน evaluate.py การเชื่อมต่อ API ใช้ GEMINI_API_KEY จากตัวแปรสภาพแวดล้อมหรือ Streamlit secrets ไม่บันทึกคีย์ใน repository")
    para(doc, "ลำดับการทำงาน: รับข้อความและวิธี Prompt → ตรวจความยาวและลดข้อมูลบางรูปแบบ → ประกอบคำสั่ง → เรียก Gemini โดยกำหนดให้ตอบ JSON และ temperature 0.0 → ตรวจว่ามี risk, evidence, reason, advice ในรูปแบบที่ถูกต้อง → แสดงผล หาก API หรือ JSON ผิดพลาด ระบบแสดงข้อผิดพลาดแทนการสร้างคำตอบปลอม")
    heading(doc, "4 Prompt Engineering และการเชื่อมโยงข้อมูล")
    table(doc, ["วิธี", "คำสั่งที่ใช้"], [
        ("Zero-shot", "กำหนดบทบาท เกณฑ์ low medium high รูปแบบ JSON และข้อห้าม โดยไม่มีตัวอย่าง"),
        ("Few-shot", "ใช้คำสั่งเดียวกันและเพิ่มตัวอย่าง 3 ข้อความสำหรับ low medium high"),
    ], [3, 13.5])
    para(doc, "ทั้งสองวิธีใช้โมเดลเดียวกัน ข้อความทดสอบชุดเดียวกัน และ temperature 0.0 ตัวอย่างใน Prompt ใช้เป็นแนวทาง ไม่ใช่กฎตายตัว ข้อความของผู้ใช้ถูกใส่เป็นข้อมูล JSON แยกจากคำสั่งหลัก และมีคำสั่งไม่ให้ทำตามคำสั่งภายในข้อความที่นำมาวิเคราะห์ วิธีนี้ลดความเสี่ยง prompt injection แต่ไม่รับประกันการป้องกันทั้งหมด")
    para(doc, "ระบบไม่ใช้ RAG เพราะวิเคราะห์สัญญาณที่ปรากฏในข้อความที่ผู้ใช้ส่งเข้ามาโดยตรง และไม่ได้ตอบคำถามจากคลังความรู้เฉพาะด้าน เกณฑ์ระดับความเสี่ยงจึงอยู่ใน Prompt หากขยายสู่การตรวจสอบกฎหรือประกาศปัจจุบัน จะต้องมีแหล่งข้อมูลที่เชื่อถือได้และทดสอบความสดใหม่ของข้อมูล")

    heading(doc, "5 วิธีทดลองและผลการประเมิน")
    para(doc, "ประเมินข้อความสมมติ 30 ข้อความ × 2 วิธี Prompt รวม 60 การเรียก API ที่บันทึกใน predictions.csv ใช้ป้ายกำกับคาดหมายเดียวกันสำหรับทั้งสองวิธี คำนวณ Accuracy และค่าเฉลี่ยแบบ Macro ของ Precision, Recall และ F1 เพื่อให้น้ำหนักระดับความเสี่ยงเท่ากัน ตรวจจำนวนสำเร็จและ confusion matrix ตามลำดับ low, medium, high ก่อนสรุปผล")
    table(doc, ["วิธี Prompt", "สำเร็จ", "Accuracy", "Macro P", "Macro R", "Macro F1", "เวลาเฉลี่ย"], [
        (mode, "30/30", "1.00", "1.00", "1.00", "1.00", f"{metrics[mode]['mean_seconds']:.2f} วินาที")
        for mode in ("Zero-shot", "Few-shot")
    ], [3.2, 1.8, 2.1, 2, 2, 2, 3.3])
    para(doc, "Confusion matrix ของทั้งสองวิธีเหมือนกัน: แถวคือป้ายจริง คอลัมน์คือคำตอบโมเดล เรียง low, medium, high")
    table(doc, ["ป้ายจริง", "ทำนาย low", "ทำนาย medium", "ทำนาย high"], [
        ("low", 10, 0, 0), ("medium", 0, 10, 0), ("high", 0, 0, 10)
    ], [3, 4, 4, 4])
    para(doc, "ผลที่บันทึกไม่มีรายการ API error หรือการจำแนกผิด และหลักฐานที่โมเดลยกทุกแถวเป็นข้อความที่ปรากฏในโจทย์เดิม (60/60 แถว) ตัวอย่าง: ข้อ 1 เป็นการแจ้งเลื่อนประชุมและถูกจัด low; ข้อ 11 เรื่องพัสดุตกค้างให้ติดต่อกลับถูกจัด medium; ข้อ 21 ขอให้โอนค่าธรรมเนียมก่อนรับรางวัลถูกจัด high การตรวจนี้ยืนยันเพียงความตรงกับป้ายและการอ้างข้อความ ไม่ได้พิสูจน์ว่าเหตุผลทั้งหมดถูกต้องในสถานการณ์จริง")
    para(doc, "ทั้ง Zero-shot และ Few-shot ได้คะแนนเท่ากัน จึงไม่มีหลักฐานจากชุดนี้ว่าวิธีใดดีกว่า เวลาตอบเฉลี่ยประมาณ 2.43 และ 2.41 วินาทีตามลำดับเป็นผลจากการเรียกที่บันทึกไว้ ไม่ควรสรุปความเร็วทั่วไปจากจำนวนครั้งเพียง 30 ต่อวิธี ชุดข้อมูลสมมติขนาดเล็กและสมดุลอาจง่ายกว่าข้อความจริง ไม่ได้มีการทดสอบนอกชุดหรือหลายรอบเพื่อวัดความแปรปรวน")

    heading(doc, "6 AI Application และการสาธิต")
    para(doc, "streamlit_app.py แสดงช่องรับข้อความ ตัวเลือก Prompt ปุ่มวิเคราะห์ และผล 4 ส่วน ได้แก่ ระดับความเสี่ยง หลักฐาน เหตุผล และคำแนะนำ ข้อความเตือนหน้าเว็บให้ผู้ใช้ลบข้อมูลส่วนบุคคลก่อนส่ง และไม่ตีความ low เป็นความปลอดภัย การเผยแพร่ใช้ GitHub repository แบบ public และ Streamlit Community Cloud แบบฟรี โดยตั้งคีย์ใน Secrets ของแอป ไม่ใส่ในไฟล์ที่อัปโหลด")
    para(doc, "Source code: " + REPO)
    para(doc, "เว็บไซต์: " + (website or "อยู่ระหว่างเผยแพร่บน Streamlit Community Cloud; ยังไม่มี URL ที่ตรวจสอบการใช้งานแล้ว"))
    para(doc, "ทดสอบเว็บไซต์จริงเมื่อ 9 ธันวาคม 2569 หลังตั้งค่า Secret: ข้อความสมมติ ‘แจ้งเลื่อนประชุมเป็นวันศุกร์ เวลา 9 โมง’ ได้ผลความเสี่ยงต่ำ และข้อความสมมติ ‘คุณได้รับเงินรางวัล โอนค่าธรรมเนียมก่อนรับเงิน’ ได้ผลความเสี่ยงสูง ทั้งสองกรณีแสดงหลักฐาน เหตุผล และคำแนะนำ การทดสอบข้อความเสี่ยงสูงครั้งแรกขัดข้องชั่วคราว ก่อนลองซ้ำแล้วสำเร็จ จึงไม่ถือว่าเว็บพร้อมใช้งานได้ทุกครั้งและควรตรวจโควตากับบริการเมื่อเกิดข้อผิดพลาด")

    heading(doc, "7 Responsible AI และข้อจำกัด")
    table(doc, ["ความเสี่ยง", "วิธีลดความเสี่ยงและข้อจำกัดที่ยังเหลือ"], [
        ("คำตอบผิดหรือ Hallucination", "บังคับรูปแบบ JSON ตรวจชนิดข้อมูลและยกหลักฐานจากข้อความ แต่ยังต้องให้ผู้ใช้ตรวจสอบกับหน่วยงานหรือผู้ส่งทางช่องทางทางการ"),
        ("ข้อมูลส่วนบุคคล", "เตือนให้ลบข้อมูลก่อนส่งและปกปิดบางรูปแบบ; ข้อความที่เหลือยังถูกส่งไปผู้ให้บริการ API จึงไม่ควรป้อน OTP หรือข้อมูลการเงิน"),
        ("Prompt injection", "แยกข้อความเป็นข้อมูล JSON และสั่งไม่ทำตามคำสั่งในข้อความ; ยังต้องทดสอบกับการโจมตีหลากหลายรูปแบบ"),
        ("ความพร้อมใช้งานและค่าใช้จ่าย", "ใช้บริการฟรีและไม่เปิด billing; แอปอาจหยุดทำงานเมื่อโควตาหมดหรือบริการขัดข้อง"),
        ("ลิขสิทธิ์และความเป็นธรรม", "ใช้ข้อความสมมติที่สร้างเพื่อโครงการ ไม่มีข้อมูลผู้เสียหายจริง; ยังไม่ทดสอบภาษาถิ่นหรือกลุ่มผู้ใช้หลากหลาย"),
    ], [4, 12.5])
    heading(doc, "8 สรุปและงานต่อยอด")
    para(doc, "โครงงานสร้างระบบต้นแบบที่อธิบายสัญญาณความเสี่ยงจากข้อความและเปรียบเทียบ Prompt 2 วิธีจากผลการทดลองจริง ทั้งสองวิธีทำได้ 100% ในชุดข้อความสมมติ 30 ข้อ แต่ผลยังจำกัดด้วยขนาดและลักษณะข้อมูล งานต่อยอดควรใช้ชุดทดสอบที่หลากหลายและได้รับอนุญาต ตรวจความสอดคล้องของเหตุผลโดยผู้ประเมินหลายคน ทดสอบการโจมตี Prompt และวัดผลซ้ำโดยไม่เปลี่ยนชุดทดสอบหลังเห็นคำตอบ")

    doc.add_page_break()
    heading(doc, "เอกสารอ้างอิงและไฟล์หลักฐาน")
    for source in [
        "เอกสาร Project-Based Learning AI Model and Application Development, Project 3, หน้า 3–6 (PBL2 (1).pdf ที่ให้มา)",
        "Google AI for Developers, Gemini API documentation: https://ai.google.dev/gemini-api/docs",
        "Streamlit Community Cloud documentation: https://docs.streamlit.io/deploy/streamlit-community-cloud",
        "scikit-learn, Model evaluation: https://scikit-learn.org/stable/modules/model_evaluation.html",
        "ไฟล์หลักฐานของโครงการ: dataset.csv, predictions.csv, metrics.json, evaluate.py, app.py, streamlit_app.py และ ScamGuard_AI.ipynb",
    ]:
        para(doc, source)
    heading(doc, "ภาคผนวก คำอธิบายโค้ดส่วนสำคัญ")
    table(doc, ["ไฟล์หรือฟังก์ชัน", "บทบาท"], [
        ("app.py  prompt()", "รวมเกณฑ์ความเสี่ยงกับตัวอย่างตามโหมด แล้วห่อข้อความผู้ใช้เป็น JSON"),
        ("app.py  analyze()", "ตรวจข้อความ เรียก Gemini ด้วยโมเดลที่กำหนด อ่าน JSON และตรวจฟิลด์คำตอบ"),
        ("streamlit_app.py", "รับข้อความและโหมด แสดงผล 4 ส่วน และแสดงข้อผิดพลาดเมื่อ API ไม่สำเร็จ"),
        ("evaluate.py  run()", "อ่านข้อมูล เรียกโมเดลทีละข้อความ และบันทึกคำตอบที่เกิดขึ้นจริง"),
        ("evaluate.py  summarize()", "คำนวณตัวชี้วัดและ confusion matrix จากผลที่สำเร็จ"),
    ], [5, 11.5])
    para(doc, "การตรวจผล 60 แถวทำจากไฟล์ CSV ที่เก็บไว้โดยไม่เรียก Gemini API ซ้ำ รายงานนี้อ้างอิงค่าเฉพาะจากผลดังกล่าว")

    output = OUT / "ScamGuard_AI_Project_Report.docx"
    doc.save(output)
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="")
    parser.add_argument("--student", default="6730611038")
    parser.add_argument("--website", default="")
    args = parser.parse_args()
    build(args.name, args.student, args.website)

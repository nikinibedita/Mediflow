import streamlit as st
import json, os, hashlib, io
from datetime import datetime
from fpdf import FPDF, XPos, YPos
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

# Must be the very first Streamlit command
st.set_page_config(page_title="MediFlow AI", layout="wide", page_icon="🏥")

# ─── PDF GENERATOR ──────────────────────────────────────────────────────────
def generate_pdf(record: dict) -> bytes:
    """Generate a high-quality, valid PDF prescription using fpdf2."""
    p = record["patient"]
    v = record["vitals"]
    meds = record["medications"]

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_margins(18, 18, 18)

    # ── Safe Text Helper ──────────
    def clean(text):
        if text is None: return ""
        # Strictly Latin-1 for standard Helvetica
        return str(text).encode("latin-1", errors="replace").decode("latin-1")

    # ── Header ────────────────────
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 42, style="F")

    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(56, 189, 248)
    pdf.set_xy(18, 8)
    pdf.cell(120, 10, "MediFlow Clinic", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(148, 163, 184)
    pdf.set_x(18)
    pdf.cell(0, 5, "123, Health Avenue, New Delhi - 110001 | +91-98765-43210 | www.mediflowclinic.in", 
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", "BI", 36)
    pdf.set_text_color(30, 58, 95)
    pdf.set_xy(160, 4)
    pdf.cell(30, 20, "Rx")

    pdf.set_y(48)

    # ── ID Bar ────────────────────
    pdf.set_fill_color(241, 245, 249)
    pdf.set_draw_color(226, 232, 240)
    pdf.rect(18, pdf.get_y(), 174, 9, style="FD")
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(30, 41, 59)
    pdf.set_x(20)
    pdf.cell(60, 9, clean(f"Prescription ID: {record['prescription_id']}"))
    pdf.set_x(85)
    pdf.cell(50, 9, clean(f"Patient ID: {record['patient']['patient_id']}"))
    pdf.set_x(140)
    pdf.cell(50, 9, clean(f"Date: {record['generated_on']}"), align="R")
    pdf.ln(13)

    # ── Content Helpers ──────────
    def section_title(title):
        pdf.set_font("Helvetica", "B", 7.5)
        pdf.set_text_color(14, 165, 233)
        pdf.cell(0, 5, clean(title.upper()), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_draw_color(226, 232, 240)
        pdf.set_line_width(0.3)
        pdf.line(18, pdf.get_y(), 192, pdf.get_y())
        pdf.ln(3)

    def info_card(label, value, x, y, w=42, h=14):
        pdf.set_fill_color(248, 250, 252)
        pdf.set_draw_color(226, 232, 240)
        pdf.rect(x, y, w, h, style="FD")
        pdf.set_font("Helvetica", "", 6.5); pdf.set_text_color(148, 163, 184)
        pdf.set_xy(x+2, y+2); pdf.cell(w-4, 4, clean(label.upper()))
        pdf.set_font("Helvetica", "B", 9); pdf.set_text_color(15, 23, 42)
        pdf.set_xy(x+2, y+7); pdf.cell(w-4, 5, clean(str(value)[:22]))

    def text_box(label, value):
        pdf.set_font("Helvetica", "B", 7.5); pdf.set_text_color(14, 165, 233)
        pdf.cell(0, 5, clean(label), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_fill_color(248, 250, 252); pdf.set_draw_color(226, 232, 240)
        pdf.set_font("Helvetica", "", 8.5); pdf.set_text_color(51, 65, 85)
        pdf.multi_cell(174, 5, clean(value) or "---", border=1, fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(2)

    # ── Sections ───────────────────
    section_title("Patient Information")
    by = pdf.get_y()
    info_card("Full Name",   p["name"],         18, by, 60)
    info_card("Age",         p["age"]+" yrs",   80, by, 30)
    info_card("Gender",      p["gender"],       112, by, 30)
    info_card("Blood Group", p["blood_group"],  144, by, 30)
    pdf.ln(20)

    section_title("Vitals")
    vy = pdf.get_y(); vw = 33
    info_card("Blood Pressure", v["blood_pressure"], 18, vy, vw)
    info_card("Blood Sugar",    v["blood_sugar"], 18+vw+2, vy, vw)
    info_card("Weight",         v["weight"], 18+2*(vw+2), vy, vw)
    info_card("Temperature",    v["temperature"], 18+3*(vw+2), vy, vw)
    info_card("SpO2",           v["spo2"], 18+4*(vw+2), vy, vw)
    pdf.ln(20)

    text_box("Chief Complaint", record["chief_complaint"])
    text_box("Medical History", record["medical_history"])
    text_box("Known Allergies", record["allergies"])

    section_title("Prescription / Medicines")
    pdf.set_fill_color(241, 245, 249); pdf.set_draw_color(226, 232, 240)
    pdf.set_font("Helvetica", "B", 7.5); pdf.set_text_color(14, 165, 233)
    pdf.cell(95, 7, "  MEDICINE", border=1, fill=True)
    pdf.cell(40, 7, "  DURATION", border=1, fill=True)
    pdf.cell(39, 7, "  INSTRUCTIONS", border=1, fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    pdf.set_font("Helvetica", "", 8.5); pdf.set_text_color(30, 41, 59)
    for i, m in enumerate(meds, 1):
        if i % 2 == 0:
            pdf.set_fill_color(255, 255, 255)
        else:
            pdf.set_fill_color(248, 250, 252)
        pdf.cell(95, 8, clean(f"  {i}. {m['medicine']}"), border=1, fill=True)
        pdf.cell(40, 8, clean(f"  {m['duration']}"),       border=1, fill=True)
        pdf.cell(39, 8, clean(f"  {m['instructions']}"),   border=1, fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(5)

    section_title("AI Risk Assessment")
    rsk = record.get("ai_risk", "Low")
    if "High" in rsk:
        pdf.set_fill_color(254, 242, 242); pdf.set_draw_color(239, 68, 68); pdf.set_text_color(185, 28, 28)
    elif "Moderate" in rsk:
        pdf.set_fill_color(255, 251, 235); pdf.set_draw_color(245, 158, 11); pdf.set_text_color(180, 83, 9)
    else:
        pdf.set_fill_color(240, 253, 244); pdf.set_draw_color(34, 197, 94); pdf.set_text_color(21, 128, 61)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.multi_cell(174, 6, clean(f"{rsk} - {record['ai_reasoning']}"), border="L", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)

    pdf.set_font("Helvetica", "", 8.5); pdf.set_text_color(30, 41, 59)
    pdf.cell(0, 6, clean(f"Follow-up: {record['follow_up']}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(8)

    pdf.set_draw_color(203, 213, 225); pdf.set_dash_pattern(dash=3, gap=2)
    pdf.line(18, pdf.get_y(), 192, pdf.get_y())
    pdf.set_dash_pattern(); pdf.ln(4)
    pdf.set_font("Helvetica", "", 8); pdf.set_text_color(71, 85, 105)
    pdf.cell(100, 5, clean(f"Date: {record['generated_on']}"))
    
    sx = 130; sy = pdf.get_y()
    pdf.line(sx, sy+18, 192, sy+18)
    pdf.set_font("Helvetica", "", 7.5); pdf.set_text_color(71, 85, 105); pdf.set_xy(sx, sy+20)
    pdf.multi_cell(62, 4, clean(record.get("doctor","Doctor")) + "\nSignature & Stamp", align="C")

    pdf.ln(22)
    pdf.set_font("Helvetica", "I", 7); pdf.set_text_color(148, 163, 184)
    pdf.cell(0, 5, clean(f"Generated by MediFlow AI | Confidential Medical Record | {record['prescription_id']}"), align="C")

    # In fpdf2, output() returns bytearray by default. Streamlit expects bytes.
    return bytes(pdf.output())

# ─── HTML PREVIEW GENERATOR ──────────────────────────────────────────────────
def generate_html_preview(record: dict) -> str:
    """Generate a professional-looking HTML/CSS preview of the prescription."""
    p = record["patient"]
    v = record["vitals"]
    meds = record["medications"]
    
    med_rows = "".join(f"""
        <tr>
            <td style="padding:10px; border-bottom:1px solid #eee;">{i}. {m['medicine']}</td>
            <td style="padding:10px; border-bottom:1px solid #eee;">{m['duration']}</td>
            <td style="padding:10px; border-bottom:1px solid #eee;">{m['instructions']}</td>
        </tr>
    """ for i, m in enumerate(meds, 1) if m['medicine'])

    risk = record.get('ai_risk', '')
    if "High" in risk:
        r_bg, r_border, r_text = "#fef2f2", "#ef4444", "#b91c1c"
    elif "Moderate" in risk:
        r_bg, r_border, r_text = "#fffbeb", "#f59e0b", "#b45309"
    else:
        r_bg, r_border, r_text = "#f0fdf4", "#22c55e", "#15803d"

    return f"""
    <div style="background: white; color: #333; padding: 5%; border-radius: 8px; font-family: 'Segoe UI', Arial, sans-serif; max-width: 100%; box-sizing: border-box; overflow-x: auto; margin: auto; border: 1px solid #ddd; box-shadow: 0 4px 12px rgba(0,0,0,0.1);">
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #0ea5e9; padding-bottom: 20px; margin-bottom: 20px; flex-wrap: wrap; gap: 10px;">
            <div>
                <h1 style="margin: 0; color: #0ea5e9; font-size: 24px;">MediFlow Clinic</h1>
                <p style="margin: 5px 0 0 0; font-size: 12px; color: #666;">123, Health Avenue, New Delhi - 110001 | +91-98765-43210</p>
            </div>
            <div style="font-size: 48px; font-weight: bold; color: #1e3a5f; font-style: italic;">Rx</div>
        </div>
        
        <div style="display: flex; flex-wrap: wrap; gap: 10px; justify-content: space-between; font-size: 12px; background: #f9f9f9; padding: 10px; border-radius: 4px; margin-bottom: 20px;">
            <span style="white-space: nowrap;">Prescription ID: <strong>{record['prescription_id']}</strong></span>
            <span style="white-space: nowrap;">Patient ID: <strong>{record['patient']['patient_id']}</strong></span>
            <span style="white-space: nowrap;">Date: <strong>{record['generated_on']}</strong></span>
        </div>

        <h3 style="font-size: 12px; text-transform: uppercase; color: #0ea5e9; border-bottom: 1px solid #eee; padding-bottom: 5px;">Patient Information</h3>
        <div style="overflow-x: auto;">
        <table style="width: 100%; min-width: 400px; font-size: 14px; margin-bottom: 20px;">
            <tr>
                <td style="width: 40%; vertical-align: top;"><strong>Name:</strong> {p['name']}</td>
                <td style="width: 20%; vertical-align: top;"><strong>Age:</strong> {p['age']} yrs</td>
                <td style="width: 20%; vertical-align: top;"><strong>Gender:</strong> {p['gender']}</td>
                <td style="width: 20%; vertical-align: top;"><strong>Blood:</strong> {p['blood_group']}</td>
            </tr>
        </table>
        </div>

        <h3 style="font-size: 12px; text-transform: uppercase; color: #0ea5e9; border-bottom: 1px solid #eee; padding-bottom: 5px;">Vitals</h3>
        <div style="overflow-x: auto;">
        <table style="width: 100%; min-width: 400px; font-size: 14px; margin-bottom: 20px;">
            <tr>
                <td><strong>BP:</strong> {v['blood_pressure']}</td>
                <td><strong>Sugar:</strong> {v['blood_sugar']}</td>
                <td><strong>Weight:</strong> {v['weight']}</td>
                <td><strong>Temp:</strong> {v['temperature']}</td>
                <td><strong>SpO2:</strong> {v['spo2']}</td>
            </tr>
        </table>
        </div>

        <h3 style="font-size: 12px; text-transform: uppercase; color: #0ea5e9; border-bottom: 1px solid #eee; padding-bottom: 5px;">Chief Complaint</h3>
        <p style="font-size: 14px; background: #fdfdfd; padding: 10px; border: 1px solid #f0f0f0; margin-bottom: 20px;">{record['chief_complaint']}</p>

        <h3 style="font-size: 12px; text-transform: uppercase; color: #0ea5e9; border-bottom: 1px solid #eee; padding-bottom: 5px;">Prescription</h3>
        <div style="overflow-x: auto;">
        <table style="width: 100%; min-width: 500px; border-collapse: collapse; font-size: 14px; margin-bottom: 20px;">
            <thead>
                <tr style="background: #f1f5f9;">
                    <th style="padding: 10px; text-align: left; color: #0ea5e9;">Medicine</th>
                    <th style="padding: 10px; text-align: left; color: #0ea5e9;">Duration</th>
                    <th style="padding: 10px; text-align: left; color: #0ea5e9;">Instructions</th>
                </tr>
            </thead>
            <tbody>
                {med_rows}
            </tbody>
        </table>
        </div>

        <h3 style="font-size: 12px; text-transform: uppercase; color: #0ea5e9; border-bottom: 1px solid #eee; padding-bottom: 5px;">AI Risk Assessment</h3>
        <div style="font-size: 14px; background: {r_bg}; border-left: 4px solid {r_border}; padding: 10px; margin-bottom: 20px; color: {r_text};">
            <strong>{record['ai_risk']}</strong>: {record['ai_reasoning']}
        </div>

        <div style="display: flex; justify-content: space-between; align-items: flex-end; margin-top: 40px; border-top: 1px dashed #ddd; padding-top: 20px; flex-wrap: wrap; gap: 20px;">
            <div style="font-size: 12px; color: #999;">
                <p style="margin: 0;">{record['doctor']}</p>
                <p style="margin: 0;">Follow-up: {record['follow_up']}</p>
            </div>
            <div style="text-align: center; width: 150px; border-top: 1px solid #333; font-size: 12px; padding-top: 5px;">
                Signature & Stamp
            </div>
        </div>
    </div>
    """

# ─── UI STYLES ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');
*, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.main, .block-container { background: #0d1117 !important; padding-top: 50px !important; }
.topbar {
  background: linear-gradient(135deg, #1a1f2e 0%, #0f172a 100%);
  border-bottom: 1px solid #1e3a5f; padding: 18px 40px;
  display: flex; align-items: center; justify-content: space-between; margin-bottom: 28px;
}
.topbar-brand { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.5em; font-weight: 800; color: #38bdf8; }
.search-wrap { background: linear-gradient(135deg, #111827, #1e293b); border: 1.5px solid #1e3a5f; border-radius: 16px; padding: 28px 32px; margin-bottom: 28px; }
.rx-card { background: linear-gradient(135deg, #111827 0%, #0f172a 100%); border: 1px solid #1e3a5f; border-radius: 16px; padding: 26px 28px; box-shadow: 0 4px 24px rgba(0,0,0,0.4); }
.clinic-header { display: flex; justify-content: space-between; align-items: center; padding-bottom: 18px; border-bottom: 1px solid #1e3a5f; margin-bottom: 22px; }
.sec { font-size: 0.68em; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; color: #38bdf8; border-bottom: 1px solid #1e3a5f; padding-bottom: 5px; margin: 20px 0 12px 0; }
.stButton > button { background: linear-gradient(135deg, #0ea5e9, #6366f1) !important; color: white !important; border-radius: 12px !important; font-weight: 700 !important; padding: 14px 32px !important; width: 100% !important; }

/* Mobile Compatibility */
@media (max-width: 768px) {
  .topbar { padding: 15px 20px; flex-direction: column; text-align: center; gap: 10px; }
  .search-wrap { padding: 20px 15px; }
  .rx-card { padding: 20px 15px; }
  .clinic-header { flex-direction: column; text-align: center; gap: 10px; }
  .clinic-header div:nth-child(2) { font-size: 3em !important; }
  .stButton > button { padding: 12px 20px !important; font-size: 0.9em !important; }
}
</style>
""", unsafe_allow_html=True)

# ─── DATA ENGINE ──────────────────────────────────────────────────────────────
# Initialize Groq Client
groq_api_key = os.environ.get("GROQ_API_KEY", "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")
try:
    groq_client = Groq(api_key=groq_api_key)
except Exception:
    groq_client = None

@st.cache_data
def load_medical_texts():
    texts = []
    for fname in ["train.dat", "test.dat"]:
        path = os.path.join(os.path.dirname(__file__), fname)
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    texts.extend([l.strip() for l in f if len(l.strip()) > 60][:2000])
            except: pass
    return texts or ["Chronic Heart Failure", "Hypertension", "Type 2 Diabetes"]

def build_patient(name: str) -> dict:
    h = int(hashlib.md5(name.lower().strip().encode()).hexdigest(), 16)
    texts = load_medical_texts()
    age, sys_bp, dia_bp, sugar = 22+(h%58), 105+(h%65), 60+(h%40), 78+(h%110)
    weight, temp, spo2 = 48+(h%55), round(36.1+(h%25)/100,1), 94+(h%7)
    genders, groups = ["Male", "Female", "Other"], ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
    meds = ["Tab. Lisinopril 10 mg", "Tab. Metformin 500 mg", "Tab. Atorvastatin 40 mg", "Cap. Omeprazole 20 mg"]
    doctors = ["Dr. Arun Kumar - MBBS, MD", "Dr. Sunita Patel - MBBS, MS", "Dr. Ravi Sharma - MBBS, DNB"]
    
    # ── AI Risk Evaluation using Groq ──
    if groq_client:
        try:
            prompt = f"Assess the medical risk for a {age}yo {genders[h%3]} with BP {sys_bp}/{dia_bp}, sugar {sugar}, SpO2 {spo2}. History: {texts[h%len(texts)][:150]}."
            response = groq_client.chat.completions.create(
                messages=[
                    {"role": "system", "content": 'You are a medical AI. Output exactly a JSON object with keys "risk_label" (strictly one of: Low Risk, Moderate Risk, High Risk) and "explanation" (strictly ONE short, clear sentence under 12 words).'},
                    {"role": "user", "content": prompt}
                ],
                model="llama-3.1-8b-instant", max_tokens=100, temperature=0.1, response_format={"type": "json_object"}
            )
            res_json = json.loads(response.choices[0].message.content)
            risk = res_json.get("risk_label")
            expl = res_json.get("explanation")
            if not risk or str(risk).strip().lower() == "none": risk = "Evaluated Risk"
            if not expl or str(expl).strip().lower() == "none": expl = "Patient assessment complete."
        except Exception as e:
            risk, expl = "Evaluation Error", "Could not connect to Groq API."
    else:
        if sys_bp > 145 or sugar > 160:
            risk, expl = "High Risk Patient", f"Elevated vitals - BP: {sys_bp}/{dia_bp} mmHg. Immediate attention recommended."
        else:
            risk, expl = "Low Risk", "Vitals within normal range."

    return {
        "name": name, "age": str(age), "gender": genders[h%3], "blood_group": groups[h%8],
        "bp": f"{sys_bp}/{dia_bp} mmHg", "sugar": f"{sugar} mg/dL", "weight": f"{weight} kg",
        "temp": f"{temp} C", "spo2": f"{spo2}%", "history": texts[h%len(texts)][:300],
        "allergies": "NKDA", "med1": meds[h%len(meds)], "med2": meds[(h+1)%len(meds)],
        "doctor": doctors[h%len(doctors)], "risk_label": risk, "explanation": expl
    }

def get_all_names():
    """Return a curated list of ~200 diverse patient names for search."""
    return sorted(list(set([
        "Aarav Sharma", "Aditi Rao", "Akash Gupta", "Ananya Singh", "Arjun Varma", "Avani Iyer", "Bhavya Reddy", "Chaitanya Jain", "Deepak Malhotra", "Divya Nair",
        "Eshan Kapoor", "Fatima Khan", "Gautam Bose", "Hema Malini", "Ishaan Deshmukh", "Jasmine Kaur", "Karan Johar", "Kavya Menon", "Lokesh Yadav", "Meera Pillai",
        "Nikhil Agarwal", "Ojaswi Joshi", "Pranav Kulkarni", "Priya Bhatt", "Rahul Dravid", "Riya Sen", "Sanjay Dutt", "Sneha Patil", "Tarun Khanna", "Uma Bharti",
        "Varun Dhawan", "Vidya Balan", "Yuvraj Singh", "Zoya Akhtar", "Amitabh Bachchan", "Anushka Sharma", "Hrithik Roshan", "Katrina Kaif", "Ranbir Kapoor", "Salman Khan",
        "Shah Rukh Khan", "Aruna Roy", "Bikram Singh", "Chetan Bhagat", "Durga Das", "Ekta Kapoor", "Farah Khan", "Geeta Phogat", "Harbhajan Singh", "Indira Gandhi",
        "Jyoti Basu", "Kiran Bedi", "Lata Mangeshkar", "Milka Singh", "Narendra Modi", "Om Puri", "Pratibha Patil", "Rajiv Gandhi", "Sania Mirza", "Tenzing Norgay",
        "Usha Mangeshkar", "Vijay Amritraj", "Zakir Hussain", "Abhinav Bindra", "Baichung Bhutia", "Cyrus Mistry", "Deepika Padukone", "Eisheth Zenunim", "Feroz Khan", "Govinda",
        "Himesh Reshammiya", "Irfan Pathan", "Juhi Chawla", "Kajol Devgan", "Leander Paes", "Madhuri Dixit", "Nana Patekar", "Opposite Many", "Prakash Padukone", "Qamar Ali",
        "Rani Mukerji", "Sridevi Kapoor", "Tabu Hashmi", "Udit Narayan", "Vivek Oberoi", "Waheeda Rehman", "Xander Cage", "Yami Gautam", "Zeenat Aman", "Aamir Khan",
        "Bill Gates", "Charles Dickens", "David Beckham", "Emma Watson", "Frank Sinatra", "George Clooney", "Hugh Jackman", "Isaac Newton", "John Lennon", "Kate Winslet",
        "Leonardo DiCaprio", "Marilyn Monroe", "Nelson Mandela", "Oprah Winfrey", "Paul McCartney", "Quentin Tarantino", "Robert De Niro", "Steve Jobs", "Tom Hanks", "Usain Bolt",
        "Vincent van Gogh", "Walt Disney", "Xavier Woods", "Yanni", "Zinedine Zidane", "Adele Adkins", "Brad Pitt", "Cristiano Ronaldo", "Dwayne Johnson", "Ellen DeGeneres",
        "Freddy Mercury", "Gal Gadot", "Harry Potter", "Ian McKellen", "Jennifer Lawrence", "Keanu Reeves", "Lady Gaga", "Meryl Streep", "Nicole Kidman", "Orlando Bloom",
        "Penelope Cruz", "Queen Elizabeth", "Ryan Reynolds", "Sandra Bullock", "Taylor Swift", "Uma Thurman", "Vin Diesel", "Will Smith", "Xena Warrior", "Yolanda Foster",
        "Zac Efron", "Aditya Birla", "Baba Amte", "Chanda Kochhar", "Dhirubhai Ambani", "E. Sreedharan", "Faiza Khan", "Ghanshyam Das", "Homi Bhabha", "Ishwar Gupta",
        "Jamsetji Tata", "Kailash Satyarthi", "Lakshmi Mittal", "M. S. Swaminathan", "Narayana Murthy", "Osama Bin", "Prannoy Roy", "Ratan Tata", "Sunil Mittal", "Tulsi Tanti",
        "Uday Kotak", "Verghese Kurien", "Wajahat Habibullah", "Xylos Gupta", "Yogeshwar Dutt", "Zafar Sareshwala", "Amrita Sher-Gil", "Bhupen Hazarika", "Charles Correa", "Damodar Mauzo",
        "Ebrahim Alkazi", "Firaq Gorakhpuri", "Girish Karnad", "Habib Tanvir", "Ismat Chughtai", "Javed Akhtar", "Kaifi Azmi", "Laxmi Or", "Mahasweta Devi", "Nissim Ezekiel",
        "O. V. Vijayan", "Premchand", "Qurratulain Hyder", "Rabindranath Tagore", "Saadat Hasan Manto", "Tulsidas", "Upendranath Ashk", "Vikram Seth", "Wajida Tabassum", "Xavier",
        "Yashpal", "Zulfikar Ali Bhutto"
    ])))

# ─── APP STATE ────────────────────────────────────────────────────────────────
def get_patient_id(name: str) -> str:
    norm_name = name.lower().strip()
    if not norm_name: return ""
    if "patient_ids" not in st.session_state:
        st.session_state["patient_ids"] = {}
    if norm_name not in st.session_state["patient_ids"]:
        h = int(hashlib.md5(norm_name.encode()).hexdigest(), 16)
        st.session_state["patient_ids"][norm_name] = f"PT-{h % 10**6:06d}"
    return st.session_state["patient_ids"][norm_name]

KEYS = ["f_name","f_age","f_gender","f_bg","f_bp","f_sugar","f_weight","f_temp","f_spo2","f_history","f_allergy","f_med1","f_dur1","f_inst1","f_med2","f_dur2","f_inst2","f_doctor"]
for k in KEYS:
    if k not in st.session_state: st.session_state[k] = ""
if "_prev_name" not in st.session_state: st.session_state["_prev_name"] = ""
if "_pdata" not in st.session_state: st.session_state["_pdata"] = None

# UI Header
st.markdown('<div class="topbar"><div class="topbar-brand">🏥 MediFlow AI</div></div>', unsafe_allow_html=True)

st.markdown('<div class="search-wrap"><div class="sec">Patient Lookup</div>', unsafe_allow_html=True)
def get_search_names():
    base_names = set(get_all_names())
    if "patient_ids" in st.session_state:
        for n in st.session_state["patient_ids"].keys():
            base_names.add(n.title())
    return sorted(list(base_names))

options_list = get_search_names()
id_list = sorted([get_patient_id(n) for n in options_list])

def sync_by_name():
    name = st.session_state.search_name
    st.session_state.search_id = get_patient_id(name) if name else None

def sync_by_id():
    eid = st.session_state.search_id
    if eid:
        for n in options_list:
            if get_patient_id(n) == eid:
                st.session_state.search_name = n
                break
    else:
        st.session_state.search_name = None

def reset_form():
    for k in KEYS: st.session_state[k] = ""
    st.session_state["f_complaint"] = ""
    st.session_state["search_name"] = None
    st.session_state["search_id"] = None
    st.session_state["_pdata"] = None

c1, c2, c3, c4 = st.columns([3, 2, 1, 1])
with c1: 
    selected_name = st.selectbox("Search Patient Name", options=options_list, index=None, placeholder="Patient's Name", key="search_name", on_change=sync_by_name, label_visibility="collapsed")
with c2:
    selected_id = st.selectbox("Search by ID", options=id_list, index=None, placeholder="Patient ID", key="search_id", on_change=sync_by_id, label_visibility="collapsed")
with c3: 
    lookup = st.button("Auto-Fill ▶")
with c4:
    st.button("↻ Reset", on_click=reset_form)
st.markdown('</div>', unsafe_allow_html=True)

if lookup and st.session_state.search_name:
    actual_name = st.session_state.search_name
    d = build_patient(actual_name)
    st.session_state["_prev_name"], st.session_state["_pdata"] = actual_name, d
    st.session_state["f_name"], st.session_state["f_age"] = d["name"], d["age"]
    st.session_state["f_gender"], st.session_state["f_bg"] = d["gender"], d["blood_group"]
    st.session_state["f_bp"], st.session_state["f_sugar"] = d["bp"], d["sugar"]
    st.session_state["f_weight"], st.session_state["f_temp"], st.session_state["f_spo2"] = d["weight"], d["temp"], d["spo2"]
    st.session_state["f_history"], st.session_state["f_allergy"] = d["history"], d["allergies"]
    st.session_state["f_med1"], st.session_state["f_med2"] = d["med1"], d["med2"]
    st.session_state["f_dur1"], st.session_state["f_inst1"] = "7 Days", "After meals"
    st.session_state["f_dur2"], st.session_state["f_inst2"] = "5 Days", "Bedtime"
    st.session_state["f_doctor"] = d["doctor"]
    st.rerun()

# ─── FORM ─────────────────────────────────────────────────────────────────────
st.markdown('<div class="rx-card">', unsafe_allow_html=True)
st.markdown('<div class="clinic-header"><div style="font-size:1.6em;font-weight:800;color:#38bdf8;">MediFlow Clinic</div><div style="font-size:4em;font-style:italic;font-weight:900;color:#1e3a5f;">Rx</div></div>', unsafe_allow_html=True)

st.markdown('<div class="sec">Patient Details</div>', unsafe_allow_html=True)
c0, c1, c2, c3, c4 = st.columns([1.5, 2, 1, 1, 1.5])
with c0:
    current_name = st.session_state.get("f_name", "")
    st.text_input("Patient ID", value=get_patient_id(current_name) if current_name else "", disabled=True)
with c1: st.text_input("Name", key="f_name")
with c2: st.text_input("Age", key="f_age")
with c3:
    opts = ["Male","Female","Other"]
    cur = st.session_state.get("f_gender", "Male")
    idx = opts.index(cur) if cur in opts else 0
    st.session_state["f_gender"] = st.selectbox("Gender", opts, index=idx)
with c4: st.text_input("Blood Group", key="f_bg")

st.markdown('<div class="sec">Vitals</div>', unsafe_allow_html=True)
v1, v2, v3, v4, v5 = st.columns(5)
with v1: st.text_input("BP", key="f_bp")
with v2: st.text_input("Sugar", key="f_sugar")
with v3: st.text_input("Weight", key="f_weight")
with v4: st.text_input("Temp", key="f_temp")
with v5: st.text_input("SpO2", key="f_spo2")

st.markdown('<div class="sec">History & Complaint</div>', unsafe_allow_html=True)
h1, h2 = st.columns([2,1])
with h1: st.text_area("History", key="f_history", height=100)
with h2: st.text_area("Complaint *", key="f_complaint", height=100)

st.markdown('<div class="sec">Prescription</div>', unsafe_allow_html=True)
m1, d1, i1 = st.columns([3,1,2])
with m1: st.text_input("Medicine 1", key="f_med1")
with d1: st.text_input("Dur 1", key="f_dur1")
with i1: st.text_input("Inst 1", key="f_inst1")
m2, d2, i2 = st.columns([3,1,2])
with m2: st.text_input("Medicine 2", key="f_med2")
with d2: st.text_input("Dur 2", key="f_dur2")
with i2: st.text_input("Inst 2", key="f_inst2")

st.markdown('<div class="sec">Doctor</div>', unsafe_allow_html=True)
doc_name = st.text_input("Doctor Name", key="f_doctor")

pd = st.session_state["_pdata"]
if pd:
    st.markdown('<div class="sec">AI Insights</div>', unsafe_allow_html=True)
    risk_label = pd['risk_label']
    if "High" in risk_label:
        colored_risk = f":red[**{risk_label}**]"
    elif "Moderate" in risk_label:
        colored_risk = f":orange[**{risk_label}**]"
    else:
        colored_risk = f":green[**{risk_label}**]"
    st.info(f"{colored_risk}: {pd['explanation']}")

st.markdown('</div><br>', unsafe_allow_html=True)

if st.button("📋 Generate & Download"):
    name = st.session_state["f_name"]
    complaint = st.session_state.get("f_complaint", "")
    if not name or not complaint:
        st.error("Name and Complaint required.")
    else:
        rec = {
            "prescription_id": f"RX-{abs(hash(name))%10**6:06d}",
            "generated_on": datetime.now().strftime("%d %B %Y"),
            "doctor": st.session_state["f_doctor"],
            "follow_up": "1 week",
            "patient": {"patient_id": get_patient_id(name), "name": name, "age": st.session_state["f_age"], "gender": st.session_state["f_gender"], "blood_group": st.session_state["f_bg"]},
            "vitals": {"blood_pressure": st.session_state["f_bp"], "blood_sugar": st.session_state["f_sugar"], "weight": st.session_state["f_weight"], "temperature": st.session_state["f_temp"], "spo2": st.session_state["f_spo2"]},
            "chief_complaint": complaint,
            "medical_history": st.session_state["f_history"],
            "allergies": "NKDA",
            "medications": [
                {"medicine": st.session_state["f_med1"], "duration": st.session_state["f_dur1"], "instructions": st.session_state["f_inst1"]},
                {"medicine": st.session_state["f_med2"], "duration": st.session_state["f_dur2"], "instructions": st.session_state["f_inst2"]}
            ],
            "ai_risk": pd["risk_label"] if pd else "Low",
            "ai_reasoning": pd["explanation"] if pd else ""
        }
        
        pdf_bytes = generate_pdf(rec)
        html_preview = generate_html_preview(rec)
        
        st.success("Prescription generated successfully!")
        
        # Preview
        st.markdown("### 👁️ Prescription Preview")
        st.components.v1.html(html_preview, height=800, scrolling=True)
        
        st.markdown("---")
        c1, c2, _ = st.columns([2,2,4])
        with c1:
            st.download_button("📄 Download PDF", data=pdf_bytes, file_name=f"Rx_{name.replace(' ','_')}.pdf", mime="application/pdf")
        with c2:
            st.download_button("⬇️ JSON Record", data=json.dumps(rec, indent=2), file_name=f"Rx_{name.replace(' ','_')}.json", mime="application/json")

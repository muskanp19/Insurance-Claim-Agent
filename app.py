import re
import streamlit as st
import streamlit.components.v1 as components
import tempfile
from pathlib import Path

# Import the Graph for Validation
from graph import app
from graph2 import app2

st.set_page_config(
    page_title="Insurance Document AI",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== CUSTOM CSS FOR DARK THEME ====================
st.markdown("""
<style>
    /* Main App Background with Gradient */
    .main {
        background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
    }
    
    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
    }
    
    /* Progress Bar Container */
    .progress-container {
        background: rgba(255, 255, 255, 0.05);
        border-radius: 15px;
        padding: 25px;
        margin-bottom: 30px;
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    /* Progress Steps */
    .progress-steps {
        display: flex;
        justify-content: space-between;
        align-items: center;
        position: relative;
        margin-bottom: 10px;
    }
    
    /* Progress Line */
    .progress-line {
        position: absolute;
        top: 20px;
        left: 0;
        right: 0;
        height: 4px;
        background: rgba(255, 255, 255, 0.1);
        z-index: 0;
    }
    
    .progress-line-fill {
        height: 100%;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        transition: width 0.5s ease;
    }
    
    /* Step Circle */
    .step {
        position: relative;
        z-index: 1;
        text-align: center;
        flex: 1;
    }
    
    .step-circle {
        width: 40px;
        height: 40px;
        border-radius: 50%;
        background: rgba(255, 255, 255, 0.1);
        border: 3px solid rgba(255, 255, 255, 0.2);
        margin: 0 auto 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: bold;
        color: rgba(255, 255, 255, 0.5);
        transition: all 0.3s ease;
    }
    
    .step-circle.active {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-color: #667eea;
        color: white;
        box-shadow: 0 0 20px rgba(102, 126, 234, 0.5);
    }
    
    .step-circle.completed {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        border-color: #11998e;
        color: white;
    }
    
    .step-label {
        font-size: 12px;
        color: rgba(255, 255, 255, 0.5);
        font-weight: 500;
    }
    
    .step-label.active {
        color: #667eea;
        font-weight: 600;
    }
    
    .step-label.completed {
        color: #38ef7d;
    }
    
    /* Card Styling */
    .claim-card {
        background: rgba(255, 255, 255, 0.05);
        border-radius: 15px;
        padding: 20px;
        margin: 15px 0;
        border: 1px solid rgba(255, 255, 255, 0.1);
        backdrop-filter: blur(10px);
    }
    
    /* Sidebar Info Cards */
    .info-card {
        background: rgba(102, 126, 234, 0.1);
        border-left: 4px solid #667eea;
        padding: 15px;
        border-radius: 8px;
        margin: 10px 0;
    }
    
    .info-label {
        color: rgba(255, 255, 255, 0.6);
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 5px;
    }
    
    .info-value {
        color: white;
        font-size: 14px;
        font-weight: 600;
    }
    
    /* Status Badge */
    .status-badge {
        display: inline-block;
        padding: 5px 15px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        margin: 5px 0;
    }
    
    .status-pending {
        background: rgba(255, 193, 7, 0.2);
        color: #ffc107;
        border: 1px solid rgba(255, 193, 7, 0.4);
    }
    
    .status-validated {
        background: rgba(56, 239, 125, 0.2);
        color: #38ef7d;
        border: 1px solid rgba(56, 239, 125, 0.4);
    }
    
    .status-failed {
        background: rgba(239, 56, 56, 0.2);
        color: #ef3838;
        border: 1px solid rgba(239, 56, 56, 0.4);
    }
    
    /* Form Input Styling */
    .stTextInput input, .stTextArea textarea, .stSelectbox select {
        background: rgba(255, 255, 255, 0.05) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        color: white !important;
        border-radius: 8px !important;
    }
    
    /* Button Styling */
    .stButton button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 30px;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton button:hover {
        box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
        transform: translateY(-2px);
    }
    
    /* Title Styling */
    h1, h2, h3 {
        color: white !important;
    }
    
    /* File Uploader */
    [data-testid="stFileUploader"] {
        background: rgba(255, 255, 255, 0.05);
        border: 2px dashed rgba(255, 255, 255, 0.2);
        border-radius: 10px;
        padding: 20px;
    }
    
    /* Image Preview */
    .image-preview-container {
        background: rgba(255, 255, 255, 0.05);
        border-radius: 10px;
        padding: 10px;
        margin: 5px;
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
</style>
""", unsafe_allow_html=True)

# ==================== PROGRESS TRACKER FUNCTION ==============================
def render_progress_bar(current_step):
    """
    Renders a visual progress tracker
    Steps: 1=Intake, 2=Validation, 3=Evidence
    """
    steps = [
        {"num": 1, "label": "Claim Intake"},
        {"num": 2, "label": "Document Validation"},
        {"num": 3, "label": "Evidence Analysis"}
    ]
    
    # Calculate progress percentage
    progress_pct = ((current_step - 1) / 2) * 100
    
    step_html = ""
    for step in steps:
        circle_class = "step-circle"
        label_class = "step-label"
        
        if step["num"] < current_step:
            circle_class += " completed"
            label_class += " completed"
            icon = "✓"
        elif step["num"] == current_step:
            circle_class += " active"
            label_class += " active"
            icon = str(step["num"])
        else:
            icon = str(step["num"])
        
        step_html += f'<div class="step"><div class="{circle_class}">{icon}</div><div class="{label_class}">{step["label"]}</div></div>'
    
    components.html(f"""
    <style>
        .progress-container {{
            background: rgba(255, 255, 255, 0.05);
            border-radius: 10px;
            padding: 15px;
            margin-bottom: 30px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
        }}
        
        .progress-steps {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            position: relative;
            margin-bottom: 10px;
        }}
        
        .progress-line {{
            position: absolute;
            top: 20px;
            left: 0;
            right: 0;
            height: 4px;
            background: rgba(255, 255, 255, 0.1);
            z-index: 0;
        }}
        
        .progress-line-fill {{
            height: 100%;
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            transition: width 0.5s ease;
        }}
        
        .step {{
            position: relative;
            z-index: 1;
            text-align: center;
            flex: 1;
        }}
        
        .step-circle {{
            width: 40px;
            height: 40px;
            border-radius: 50%;
            background: rgba(255, 255, 255, 0.3);
            border: 3px solid rgba(255, 255, 255, 0.5);
            margin: 0 auto 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            color: rgba(255, 255, 255, 0.5);
            transition: all 0.3s ease;
        }}
        
        .step-circle.active {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-color: #667eea;
            color: white;
            box-shadow: 0 0 20px rgba(102, 126, 234, 0.5);
        }}
        
        .step-circle.completed {{
            background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
            border-color: #11998e;
            color: white;
        }}
        
        .step-label {{
            font-size: 12px;
            color: rgba(255, 255, 255, 0.5);
            font-weight: 500;
        }}
        
        .step-label.active {{
            color: #667eea;
            font-weight: 600;
        }}
        
        .step-label.completed {{
            color: #38ef7d;
        }}
    </style>
    <div class="progress-container">
        <div class="progress-steps">
            <div class="progress-line">
                <div class="progress-line-fill" style="width: {progress_pct}%"></div>
            </div>
            {step_html}
        </div>
    </div>
    """, height=120)

# ==================== SIDEBAR FUNCTION ====================
def render_sidebar():
    """Renders claim details in sidebar"""
    with st.sidebar:
        st.markdown("### 🛡️ Claim Overview")
        
        if st.session_state.claim_details:
            details = st.session_state.claim_details
            
            st.markdown(f"""
            <div class="info-card">
                <div class="info-label">Vehicle Number</div>
                <div class="info-value">{details['vehicle_number']}</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="info-card">
                <div class="info-label">Policy Number</div>
                <div class="info-value">{details['policy_number']}</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="info-card">
                <div class="info-label">Owner Name</div>
                <div class="info-value">{details['owner_name']}</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="info-card">
                <div class="info-label">Claim Type</div>
                <div class="info-value">{details['claim_type']}</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="info-card">
                <div class="info-label">Incident Date</div>
                <div class="info-value">{details['incident_date']}</div>
            </div>
            """, unsafe_allow_html=True)
            
            # Status Badge
            if st.session_state.validation_status == "Passed":
                status_class = "status-validated"
                status_text = "✓ Validated"
            elif st.session_state.validation_status == "Failed":
                status_class = "status-failed"
                status_text = "✗ Validation Failed"
            else:
                status_class = "status-pending"
                status_text = "⋯ Pending Validation"
            
            st.markdown(f"""
            <div style="margin-top: 20px; text-align: center;">
                <div class="status-badge {status_class}">{status_text}</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info("No active claim yet")

# --- Session State Management ---
if "claim_details" not in st.session_state:
    st.session_state.claim_details = None
if "validation_status" not in st.session_state:
    st.session_state.validation_status = None

# Render Sidebar
render_sidebar()

# Main Title
st.markdown("<h1 style='text-align: center; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: 48px; font-weight: 800; margin-bottom: 10px;'>🛡️ Smart Claims Processor</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: rgba(255,255,255,0.6); margin-bottom: 30px;'>AI-Powered Insurance Claim Validation & Processing</p>", unsafe_allow_html=True)

# =====================================================================================
# STEP 1: CLAIM INTAKE FORM
# =====================================================================================

def validate_vehicle_no(plate_number):
    pattern = r"^[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}$"
    clean_plate = plate_number.replace(" ", "").replace("-", "").upper()
    return re.match(pattern, clean_plate)

if st.session_state.claim_details is None:
    render_progress_bar(1)
    
    
    st.markdown("### 📝 Claim Intake Form")
    st.caption("Provide initial incident details. Fields marked with * are required.")
    
    with st.form("intake_form"):
        col1, col2 = st.columns(2)
        with col1:
            owner_name = st.text_input("Owner Name*", placeholder="Insurer's Name")
            insurance_company = st.text_input("Insurance Company*", placeholder="Name of Insurance Provider")
            claim_type = st.selectbox("Claim Type", ["Self Damage", "Third Party Damage", "Theft"])
        
        with col2:
            policy_no = st.text_input("Policy Number*", placeholder="e.g. POL-998877")
            vehicle_no = st.text_input("Vehicle Number*", placeholder="e.g. KA 01 AB 1234")
            incident_date = st.date_input("Incident Date")

        description = st.text_area("Incident Description*", placeholder="Min. 100 characters required...", height=120)
        
        submit_button = st.form_submit_button("Next: Verify Documents ➡️", use_container_width=True)

        if submit_button:
            if not (owner_name and policy_no and vehicle_no and description and insurance_company):
                st.error("Please fill in all required fields.")
            elif not validate_vehicle_no(vehicle_no):
                st.error("Invalid Vehicle Number format. Please use a format like KA 01 AB 1234.")
            elif len(description) < 100:
                st.error(f"Description is too short. Please add {100 - len(description)} more characters.")
            else:
                vehicle_no_clean = vehicle_no.replace(" ", "").replace("-", "").upper()
                st.session_state.claim_details = {
                    "owner_name": owner_name,
                    "insurance_company": insurance_company,
                    "claim_type": claim_type,
                    "incident_date": str(incident_date),
                    "policy_number": policy_no,
                    "vehicle_number": vehicle_no_clean,
                    "description": description
                }
                st.success("Details saved successfully!")
                st.rerun()
    

# ====================================================================================
# STEP 2: DOCUMENT VALIDATION
# ====================================================================================
elif st.session_state.validation_status != "Passed":
    render_progress_bar(2)
    
    col1, col2 = st.columns([5, 1])
    with col2:
        if st.button("🔄 Reset"):
            st.session_state.claim_details = None
            st.session_state.validation_status = None
            st.rerun()
    
    # st.markdown("<div class='claim-card'>", unsafe_allow_html=True)
    st.markdown("### 📄 Document Verification")
    st.info(f"Processing **{st.session_state.claim_details['claim_type']}** claim for **{st.session_state.claim_details['vehicle_number']}**")

    files = st.file_uploader("Upload RC / Policy Document", type=["jpg", "png", "pdf"], accept_multiple_files=True)
    
    if files and st.button("Validate Document", use_container_width=True):
        tmp_paths = []
        for f in files:
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(f.name).suffix) as tmp:
                tmp.write(f.read())
                tmp_paths.append(tmp.name)

        print("Temp Paths Created:", tmp_paths)

        with st.spinner("🤖 Extracting OCR... 📡 Checking API Ground Truth..."):
            inputs = {
                "file_path": tmp_paths,
                "user_claim_details": st.session_state.claim_details,
                "initial_check_passed": False,
                "final_check_passed": False,
                "consistency_reasoning": "",
                "api_reasoning": ""
            }
            
            final_state = app.invoke(inputs)
            print(final_state)
            st.session_state.graph_result = final_state
            
            if not final_state.get("initial_check_passed"):
                st.error("❌ Mismatch: Document does not match the User provided inputs")
                st.warning(final_state.get("consistency_reasoning"))
                st.session_state.validation_status = "Failed"
            elif not final_state.get("final_check_passed"):
                st.error("❌ API Mismatch: Data contradicts with the original registered insurance and vehicle details.")
                st.warning(final_state.get("api_reasoning"))
                st.session_state.validation_status = "Failed"
            else:
                st.session_state.validation_status = "Passed"
                st.success("✅ Identity & Vehicle Validated Successfully")
                st.rerun()
    
    # st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# STEP 3: EVIDENCE COLLECTION & DECISION
# ==============================================================================
else:
    render_progress_bar(3)
    
    st.markdown("### 🔍 Evidence Analysis & Approval")
    c_type = st.session_state.claim_details["claim_type"]
    
    st.divider()
    
    evidence_files = []
    fir_file_path = None
    
    # st.markdown("<div class='claim-card'>", unsafe_allow_html=True)
    st.subheader(f"Upload Evidence for {c_type}")
    
    if "Theft" in c_type:
        fir_file = st.file_uploader("Upload Police FIR (PDF)", type=["pdf", "jpeg", "png"])
        if fir_file:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as t:
                t.write(fir_file.read())
                fir_file_path = t.name
    
    elif "Self Damage" in c_type:
        img_files = st.file_uploader("Upload Damage Photos", type=["jpg", "png", "jpeg", "pdf"], accept_multiple_files=True)
        if img_files:
            for img in img_files:
                with tempfile.NamedTemporaryFile(delete=False, suffix=Path(img.name).suffix) as t:
                    t.write(img.read())
                    evidence_files.append(t.name)
    
    elif "Third Party" in c_type:
        st.info("Third Party Claims require both Proof of Damage and Police Report.")
        img_files = st.file_uploader("1. Damage Photos", type=["jpg", "png", "jpeg", "pdf"], accept_multiple_files=True)
        fir_file = st.file_uploader("2. Police FIR", type=["pdf"])
        
        if img_files:
            for img in img_files:
                with tempfile.NamedTemporaryFile(delete=False, suffix=Path(img.name).suffix) as t:
                    t.write(img.read())
                    evidence_files.append(t.name)
        if fir_file:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as t:
                t.write(fir_file.read())
                fir_file_path = t.name

    if evidence_files:
        st.markdown("---")
        st.subheader("🖼️ Preview Uploaded Evidence")
        cols = st.columns(4)
        for idx, img_path in enumerate(evidence_files):
            with cols[idx % 4]:
                st.markdown("<div class='image-preview-container'>", unsafe_allow_html=True)
                st.image(img_path, use_container_width=True, caption=f"Evidence {idx+1}")
                st.markdown("</div>", unsafe_allow_html=True)

    if st.button("Analyze Evidence & Finalize Claim", use_container_width=True):
        if ("Theft" in c_type and not fir_file_path) or \
           ("Self Damage" in c_type and not evidence_files) or \
           ("Third Party" in c_type and (not evidence_files or not fir_file_path)):
            st.error("Please provide all required evidence documents.")
        else:
            with st.spinner("🧠 AI analyzing the evidence..."):
                inputs = {
                    "evidence_image_paths": evidence_files,
                    "evidence_fir_path": fir_file_path,
                    "user_claim_details": st.session_state.claim_details,
                    "api_data": st.session_state.graph_result['api_data']
                }
                
                final_state_2 = app2.invoke(inputs)
                
                st.divider()
                final_decision = final_state_2.get("final_decision", "Review")
                final_reason = final_state_2.get("decision_reasoning", "No reasoning provided.")

                if final_decision == "Approved":
                    st.balloons()
                    st.success("✅ CLAIM APPROVED FOR AUTO-PROCESSING")
                    st.markdown(f"**Analysis:** {final_reason}")
                else:
                    st.warning("⚠️ SENT FOR MANUAL ADJUSTER REVIEW")
                    st.markdown(f"**Reason:** {final_reason}")
                    st.info("Our team will contact you within 24 hours.")
    
    # st.markdown("</div>", unsafe_allow_html=True)

    if st.button("Start New Claim", use_container_width=True):
        st.session_state.claim_details = None
        st.session_state.validation_status = None
        st.rerun()
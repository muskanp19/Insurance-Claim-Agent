# 🛡️ AI Insurance Claims Portal

An AI agent that automates insurance claim verification and fraud detection using agentic workflow by leveraging **LangGraph** and **Google Gemini**. Acts as a first-line defense by cross-validating user inputs, documents, and official records to ensure claim authenticity.

## 🚀 Key Features

* **Multi-layer Verification** - Cross-validates user input, document extracted data, and official exisitng records.
* **Multi-Modal Analysis** - AI vision detects photo-description mismatches (e.g., claimed scratch vs. actual shattered windshield)
* **Smart Routing** - Dynamically directs Self, Third Party, and Theft claims to specialized validation pipelines.
* **Document Verification** - Extracts and validates dates, sections, and timeline consistency.
* **Automated Decisioning** - Approves valid claims instantly, flags suspicious cases for manual review, rejects clear fraud.
* **Cost-Optimized** - Early-exit logic stops processing on failed validations, reducing costs.

## 🛠️ Tech Stack

* **Language**: Python
* **Orchestration**: LangGraph, LangChain
* **LLM**: Google Gemini 2.5 flash (Multimodal)
* **Frontend**: Streamlit

## ⚙️ Installation & Setup

### 1. Clone Repository
```bash
git clone https://github.com/muskanp19/Insurance-Claim-Agent.git
cd Insurance-Claim-Agent
```

### 2. Setup Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate     # Windows
source venv/bin/activate  # Mac/Linux
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. API Configuration

Create a `.env` file in the project root:
```bash
GEMINI_API_KEY=your_gemini_key_here
RAPIDAPI_KEY=your_rapidapi_key_here
```

**Get your API keys:**
* **Gemini API**: [Google AI Studio](https://makersuite.google.com/app/apikey)
* **RapidAPI**: [Vehicle RC Information API](https://rapidapi.com/)

### 4. Run the Application

Launch the Streamlit application:

```bash
streamlit run app.py
```

## 🔄 Usage Workflow

1. **Intake** - User submits claim details such as vehicle number, incident date, and description via the UI.
2. **OCR & Initial Validation** - Uploaded documents are processed using OCR and checked for consistency with user-provided data.
3. **Ground Truth Verification** - Extracted vehicle details are cross-referenced with the official Vehicle Registry via API.
4. **Evidence Analysis**
   * Accident Claims: Damage photos are analyzed against the textual description.
   * Theft Claims: FIR documents are verified for date, incident, and legal consistency.
5. **Final Verdict** - The claim is either:
   * Approved, or
   * Flagged for Manual Review, with a detailed reasoning report displayed on the dashboard.

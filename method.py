import http.client
import pathlib
import os
import json
from google.genai import Client, types
from Prompts.prompt_consistency import prompt_consistency
from Prompts.prompt_API import prompt_API
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from typing import List
from dotenv import load_dotenv
load_dotenv(override=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

#-----OCR extract data----------------------------
def process_document(file_paths: List[str], prompt) -> dict:
    client = Client(api_key=GEMINI_API_KEY)
    
    parts = []
    
    for path_str in file_paths:
        #convert the string to a Path object first
        path_obj = pathlib.Path(path_str)
        
        # Now use path_obj for suffix checking
        if path_obj.suffix.lower() == ".pdf":
            mime_type = "application/pdf"
        elif path_obj.suffix.lower() in [".png"]:
            mime_type = "image/png"
        elif path_obj.suffix.lower() in [".jpg", ".jpeg"]:
            mime_type = "image/jpeg"
        else:
            # Fallback or error
            raise ValueError(f"Unsupported file type: {path_str}")

        parts.append(
            types.Part.from_bytes(
                data=path_obj.read_bytes(),
                mime_type=mime_type
            )
        )
        
    parts.append(prompt)
    response = client.models.generate_content(
        model="gemini-2.5-flash", # Ensure you use a valid model version
        contents=parts
    )
    
    raw_text = response.text

    clean_text = raw_text.replace("```json", "").replace("```", "").strip()
    parsed = json.loads(clean_text)

    return parsed

#---------Consistency Check Agent--------------------------------------------------------------------------------------------------------------------
class VerificationResult(BaseModel):
    is_consistent: bool = Field(description="True if the vehicle number and policy details match. False if there is a discrepancy.")
    reasoning: str = Field(description="A concise explanation of what matched or why it failed (e.g., 'Vehicle Number mismatch: User provided X, Document showed Y').")

def check_agent(user_data, doc_data):
    # Setup LLM and Parser
    parser = JsonOutputParser(pydantic_object=VerificationResult)
    # llm = ChatOpenAI(model="gpt-4-turbo", temperature=0,)
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash-lite",
        api_key = GEMINI_API_KEY)

    # Prompt with BOTH contexts
    prompt = prompt_consistency.format(
    user_data=user_data,
    doc_data=doc_data,
    format_instructions=parser.get_format_instructions()
)
    try:
        chain = llm | parser
        response = chain.invoke(prompt)
        return response
    
    except Exception as e:
        print(e)
        return False
    
#----API Call and check--------------------------------------------

RAPIDAPI_HOST = "vehicle-rc-information-v2.p.rapidapi.com"
rapi_api = os.getenv("RAPIDAPI_KEY")

def fetch_vehicle_details(vehicle_number):
    try:
        conn = http.client.HTTPSConnection(RAPIDAPI_HOST)
        payload = json.dumps({"vehicle_number": vehicle_number})
        headers = {
            "x-rapidapi-key": rapi_api,
            "x-rapidapi-host": RAPIDAPI_HOST,
            "Content-Type": "application/json"
        }
        conn.request("POST", "/", payload, headers)
        res = conn.getresponse()
        data = res.read()
        print("vehicle data from API call==", data)
        return json.loads(data.decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}

class FinalCheckResult(BaseModel):
    matches_api: bool = Field(description="True if the Data matches the API Ground Truth.")
    final_reason: str = Field(description="Final verdict explanation.")

def api_check_agent(user_data, doc_data, api_data):
    parser = JsonOutputParser(pydantic_object=FinalCheckResult)
    llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash-lite")

    prompt = prompt_API.format(
        user_data=user_data,
        doc_data=doc_data,
        api_data=api_data,
        format_instructions=parser.get_format_instructions())
    try:
        res = (llm | parser).invoke(prompt)
        return res
    except Exception as e:
        return False


#-------images and fir methods-------------------------------------------------------------------------------------------

class DamageAssessmentResult(BaseModel):
    match_score: int = Field(description="A score from 0 to 100 indicating how well the images match the text description.")
    status: str = Field(description="'Approved' if score > 75, else 'Manual Review'.")
    reasoning: str = Field(description="Detailed observation of damage visible in photos vs. described text.")

class FIRAssessmentResult(BaseModel):
    is_valid_fir: bool = Field(description="True if the FIR relates to the claim description (dates, incident type match).")
    status: str = Field(description="'Approved' if valid, else 'Manual Review'.")
    extracted_summary: str = Field(description="Key details found in the FIR (Date, Section, Incident).")
    discrepancies: str = Field(description="Any mismatches found between User Story and FIR.")


# ----Visual Damage Analysis-------------------------------------------------------------------
class ImageAnalysisResult(BaseModel):
    status: str = Field(description="Verdict: 'Approved', 'Rejected', or 'Review'")
    match_score: int = Field(description="Score from 0-100 based on how well the damage matches the user description.")
    reasoning: str = Field(description="Detailed explanation of the visual findings.")
    
def analyze_damage_images(image_paths: List[str], user_description: str, prompt: str, api_data:dict):
    """
    Multimodal analysis: Sends images + text description to LLM.
    """
    client = Client()
    string_api = str(api_data)
    parts = []
    print("=====API_DATA FOR ANALYSIS INSIDE METHOD: =====", string_api)
    print("=====type of this data======", type(string_api))
    
    
    for path_str in image_paths:
        #convert the string to a Path object first
        path_obj = pathlib.Path(path_str)
        
        # Now use path_obj for suffix checking
        if path_obj.suffix.lower() == ".pdf":
            mime_type = "application/pdf"
        elif path_obj.suffix.lower() in [".png"]:
            mime_type = "image/png"
        elif path_obj.suffix.lower() in [".jpg", ".jpeg"]:
            mime_type = "image/jpeg"
        else:
            # Fallback or error
            raise ValueError(f"Unsupported file type: {path_str}")

        parts.append(
            types.Part.from_bytes(
                data=path_obj.read_bytes(),
                mime_type=mime_type
            )
        )
    parser = JsonOutputParser(pydantic_object=ImageAnalysisResult)
    prompt = prompt.format(
        desc=user_description,
        vehicle_details= string_api,
        format_instructions=parser.get_format_instructions())
    
    parts.append(prompt)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=parts
    )
    clean = response.text
    parsed = json.loads(clean)
    return parsed


#-------FIR Document Analysis------------------------------------------------------------------------------------

class FIRAnalysisResult(BaseModel):
    status: str = Field(description="Verdict: 'Approved', 'Rejected', or 'Review'")
    fir_number: str = Field(description="The extracted FIR number/ID from the document.")
    incident_date: str = Field(description="The date of the incident as mentioned in the FIR.")
    extracted_summary: str = Field(description="A brief summary of what happened according to the FIR.")
    discrepancies: str = Field(description="Any mismatches found between the user's claim and the FIR details.")

def analyze_fir_document(file_paths: str, user_claim_details: str, prompt_template: str):
    """
    FIR Analysis: Sends FIR documents (PDF/Images) + Claim details to LLM.
    """

    # Initialize Gemini Client
    client = Client(api_key=GEMINI_API_KEY)
    
    parts = []
    print(type(file_paths))
    print("file path",file_paths)
    # 1. Process Files (PDF or Image)
 
    path_obj = pathlib.Path(file_paths)
    
    if path_obj.suffix.lower() == ".pdf":
        mime_type = "application/pdf"
    elif path_obj.suffix.lower() in [".png"]:
        mime_type = "image/png"
    elif path_obj.suffix.lower() in [".jpg", ".jpeg"]:
        mime_type = "image/jpeg"
    else:
        raise ValueError(f"Unsupported file type: {file_paths}")

    parts.append(
        types.Part.from_bytes(
            data=path_obj.read_bytes(),
            mime_type=mime_type
        )
    )

    # 2. Setup Parser and Format Prompt
    parser = JsonOutputParser(pydantic_object=FIRAnalysisResult)
    
    # Inject user claim and format instructions into the template
    formatted_prompt = prompt_template.format(
        claim_details=user_claim_details,
        format_instructions=parser.get_format_instructions()
    )
    
    parts.append(formatted_prompt)

    # 3. Generate and Parse Response
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=parts
    )
    
    # Clean and load JSON
    raw_text = response.text
    clean_text = raw_text.replace("```json", "").replace("```", "").strip()
    
    try:
        parsed_data = json.loads(clean_text)
        return parsed_data
    except json.JSONDecodeError:
        # Fallback in case of parsing error
        return {
            "status": "Review",
            "extracted_summary": "Error parsing FIR response",
            "discrepancies": "The model response was not valid JSON."
        }
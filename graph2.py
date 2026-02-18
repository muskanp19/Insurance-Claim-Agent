from typing import TypedDict, Optional
from langgraph.graph import StateGraph, START, END
from method import analyze_damage_images, analyze_fir_document
from Prompts.ocr_image_fir import fir_prompt, image_analysis

class Graph2State(TypedDict):
    user_claim_details:dict

    evidence_image_paths: Optional[list]
    evidence_fir_path: Optional[str]     
    
    final_decision: str      
    decision_reasoning: str 
    api_data: dict
    
#---------Images node---------------------------------------------------------
def self_damage_node(state: Graph2State) -> Graph2State:
    
    """Node for Self Damage & Mixed Claims"""
    
    print("-------4. Self Damage Images ------")
    
    images = state.get("evidence_image_paths", [])
    desc = state["user_claim_details"].get("description", "")
    api_data = state["api_data"]
    print("Vehicle details for image analysis: ", api_data)

    if not images:
        return {"final_decision": "Review", "decision_reasoning": "No images provided for damage claim."}
    
    # Call Method
    analysis = analyze_damage_images(images, desc, image_analysis, api_data)
    print("Image analysis: ", analysis)
    
    return {
        "final_decision": analysis["status"],
        "decision_reasoning": f"AI Score: {analysis['match_score']}/100. {analysis['reasoning']}"
    }
    #inputs - image paths and description
    #output - status, match_score, reasoning

#---------Fir logic Node---------------------------------------------------------
def theft_node(state: Graph2State) -> Graph2State:
    """Node for Theft & Mixed Claims"""
    fir_path = state.get("evidence_fir_path")
    user_claim = state.get("user_claim_details")
    if not fir_path:
        return {"final_decision": "Review", "decision_reasoning": "No FIR document provided for Theft claim."}
    
    # Call Method
    analysis = analyze_fir_document(state.get("evidence_fir_path"),user_claim,fir_prompt)
    
    return {
        "final_decision": analysis["status"],
        "decision_reasoning": f"FIR Check: {analysis['extracted_summary']}. Discrepancies: {analysis['discrepancies']}"
    }

#--------Image and Fir Node-------------------------------------------
def third_party_node(state: Graph2State) -> Graph2State:
    """
    For 'Third Party', we usually need BOTH. 
    We run both checks and only Approve if BOTH pass.
    """
    # 1. Check Images
    img_res = analyze_damage_images(state.get("evidence_image_paths", []), state["user_claim_details"]["description"],image_analysis)
    
    # 2. Check FIR
    user_claim = state.get("user_claim_details")
    fir_res = analyze_fir_document(state.get("evidence_fir_path"),user_claim,fir_prompt)
    
    # 3. Combine Logic
    if img_res["status"] == "Approved" and fir_res["status"] == "Approved":
        final_status = "Approved"
        reason = f"Both Checks Passed. Image Score {img_res['match_score']}. FIR Valid."

    elif fir_res["status"] != "Approved":
        final_status = "Manual Review"
        reason = f"Mixed Check Failed. Image Status: {img_res['status']}. FIR Status: {fir_res['status']}. Reason: {fir_res['discrepancies']}"
    else:
        final_status = "Manual Review"
        reason = f"Mixed Check Failed. Image Status: {img_res['status']}. FIR Status: {fir_res['status']}. Reason: {img_res['reasoning']}"
        
    return {
        "final_decision": final_status,
        "decision_reasoning": reason
    }
#---------router conditional logic-----------------------------------------------------------------------
def combined_router(state: Graph2State):
    """
    First checks if validation passed.
    If Yes -> Check claim type and route.
    If No -> End.
    """

    print("-------App2 Entered-----------------------")
    # If passed, look at claim type
    c_type = state["user_claim_details"].get("claim_type", "").lower()
    
    if "theft" in c_type:
        return "theft_claim"
    elif "third party" in c_type:
        return "third_party_claim"
    else:
        return "self_damage_claim"

#-------Node and Edges-------------------------------------------------------------

graph = StateGraph(Graph2State)

# Define Nodes
graph.add_node("self_damage_claim", self_damage_node)
graph.add_node("theft_claim", theft_node)
graph.add_node("third_party_claim", third_party_node)


# Conditional Edges for Consistency Check
graph.add_conditional_edges(
    START,
    combined_router, 
    {
        "self_damage_claim": "self_damage_claim", 
        "theft_claim": "theft_claim",
        "third_party_claim": "third_party_claim",
    }
)

# Final Edges to END
graph.add_edge("self_damage_claim", END)
graph.add_edge("theft_claim", END)
graph.add_edge("third_party_claim", END)

app2 = graph.compile()



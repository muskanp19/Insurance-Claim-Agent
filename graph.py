from typing import Literal, TypedDict, Dict, Any, Optional,List
from langgraph.graph import StateGraph, START, END
from method import process_document, check_agent, api_check_agent, fetch_vehicle_details
# from method import analyze_damage_images, analyze_fir_document
from Prompts.ocr_image_fir import MASTER_PROMPT

class GraphState(TypedDict):
    file_path: List[str]
    result: Optional[List[Dict[str, Any]]]
    initial_check_passed: bool
    final_check_passed: bool
    consistency_reasoning: str
    api_reasoning: str
    user_claim_details:dict
    api_data:Optional[Dict]
    
#-----------Processing and extracting data----------------------------------------------
def document_node(state: GraphState) -> GraphState:
    print("-----1. Process the documents---------------")
    result = process_document(state["file_path"], MASTER_PROMPT)
    print("Extracted data= ",result)
    return {
        "file_path": state["file_path"],
        "result": result
    }

#----------Checking consistency-------------------------------------------------------------
def consistency_node(state: GraphState) -> GraphState:
    """
    LLM compares Form Data vs. Extracted Data.
    """
    print("---2. Verifying Consistency --------")
    
    user_data = state["user_claim_details"]
    doc_data = state.get("result", {})
    response = check_agent(user_data,doc_data)
    print("user details from form= ", user_data)
    print('Consistency check output= ', response)
    if response:
        return {
            "initial_check_passed": response["is_consistent"],
            "consistency_reasoning": response["reasoning"]
        }
    return {
            "initial_check_passed": False,
            "reasoning": f"Error during verification."
        }

#---Define Conditional Logic ---------------------------
def should_continue(state: GraphState) -> Literal["api_verify", "end"]:
    """
    Decides the path based on initial consistency check.
    """
    if state.get("initial_check_passed", False):
        return "api_verify"  # Success: Move to API node
    else:
        return "end"         # Failure: Stop workflow immediately

#----API verification node------------------------------------------------------
def api_verify(state: GraphState) -> GraphState:
    """Check Everything vs Ground Truth"""
    print("-------3. Final Ground Truth Check ------")

    user_data = state["user_claim_details"]
    raw_vehicle_num = state["user_claim_details"].get('vehicle_number')
    vehicle_num = str(raw_vehicle_num).strip()

    print("Vehicle Num = ", vehicle_num)

    api_data = fetch_vehicle_details(vehicle_num)
    doc_data = state.get("result", {})
    print("API data output= ",api_data)
    response = api_check_agent(user_data, doc_data, api_data)
    if response:
        return {
            "final_check_passed": response["matches_api"],
            "api_reasoning": response["final_reason"],
            "api_data": api_data
        }
    return {"final_check_passed": False, "api_reasoning": "Error in final check.", "api_data": api_data}
    
#----Node and Edges-------------------------------------------------------------

graph = StateGraph(GraphState)

# Define Nodes
graph.add_node("document_process", document_node)
graph.add_node("consistency_check", consistency_node)
graph.add_node("api_verify", api_verify)

# Edges 
graph.add_edge(START, "document_process")
graph.add_edge("document_process", "consistency_check")

# Conditional Edges for Consistency Check
graph.add_conditional_edges(
    "consistency_check",
    should_continue,
    {
        "api_verify": "api_verify",
        "end": END
    }
)

graph.add_edge("api_verify", END)

app = graph.compile()




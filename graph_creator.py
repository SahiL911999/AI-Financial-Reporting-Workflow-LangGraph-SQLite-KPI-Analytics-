from IPython.display import Image, display
from langchain_core.runnables.graph import MermaidDrawMethod
from langgraph.graph import END, StateGraph
from pydantic import BaseModel, Field
from typing import List, Dict, Any

# Updated WorkflowState to match your production code
class WorkflowState(BaseModel):
    """Persistent state shared across nodes."""

    # user prompt
    user_question: str
    # NEW FIELDS FOR DUAL MODE
    query_mode: str = "auto"  # 'auto', 'report', 'chat'
    is_report_query: bool = False
    quick_answer: str = ""
    classification_confidence: float = 0.0
    # context
    schema_context: str = ""
    kpi_context: str = ""
    # SQL generation
    generated_sql: str = ""
    sql_explanation: str = ""
    tables_used: List[str] = []
    key_metrics: List[str] = []
    # execution
    query_results: List[Dict[str, Any]] = []
    context_summary: str = ""
    # report
    final_report: str = ""
    markdown_filename: str = ""
    pdf_filename: str = ""
    # errors / retries
    error_message: str = ""
    retry_count: int = 0
    max_retries: int = 3

# Node functions (dummy implementations for graph generation)
def node_schema_analysis(state):
    pass

def node_sql_generation(state):
    pass

def node_query_execution(state):
    pass

def node_report_generation(state):
    pass

def node_markdown_save(state):
    pass

def node_pdf_conversion(state):
    pass

def no_data_handler_node(state):
    pass

def node_query_classification(state):
    pass

def node_quick_answer(state):
    pass    
def routing_after_classification(state: WorkflowState):
    pass

def routing_after_execution_dual(state: WorkflowState):
    pass

def build_workflow():
    g = StateGraph(WorkflowState)
    g.set_entry_point("schema")

    # Existing nodes
    g.add_node("schema", node_schema_analysis)
    g.add_node("generate_sql", node_sql_generation)
    g.add_node("execute", node_query_execution)
    g.add_node("generate_report", node_report_generation)
    g.add_node("save_md", node_markdown_save)
    g.add_node("convert_pdf", node_pdf_conversion)
    g.add_node("handle_no_data", lambda s: s)

    # NEW NODES
    g.add_node("classify_query", node_query_classification)
    g.add_node("generate_sql_chat", node_sql_generation)  # Same function, different path
    g.add_node("quick_answer", node_quick_answer)

    # UPDATED EDGE STRUCTURE
    g.add_edge("schema", "classify_query")
    
    # After classification routing
    g.add_conditional_edges(
        "classify_query",
        routing_after_classification,
        {
            "generate_sql": "generate_sql",        # Report mode
            "generate_sql_chat": "generate_sql_chat", # Chat mode  
            "handle_no_data": "handle_no_data",
        },
    )
    
    # Both SQL paths go to execution
    g.add_edge("generate_sql", "execute")
    g.add_edge("generate_sql_chat", "execute")
    
    # Enhanced conditional routing after execution
    g.add_conditional_edges(
        "execute",
        routing_after_execution_dual,
        {
            "generate_sql": "generate_sql",           # Retry report mode
            "generate_sql_chat": "generate_sql_chat", # Retry chat mode
            "generate_report": "generate_report",     # Full report path
            "quick_answer": "quick_answer",           # Chat answer path
            "no_data": "handle_no_data",
        },
    )
    
    # Report path (unchanged)
    g.add_edge("generate_report", "save_md")
    g.add_edge("save_md", "convert_pdf")
    g.add_edge("convert_pdf", END)
    
    # Chat path ends after quick answer
    g.add_edge("quick_answer", END)
    g.add_edge("handle_no_data", END)

    return g.compile()

# Compile the workflow
app = build_workflow()

# Generate the graph image
graph_image = app.get_graph().draw_mermaid_png(draw_method=MermaidDrawMethod.API)

# Save the image locally
with open("financial_agent_production.png", "wb") as f:
    f.write(graph_image)

print("Production workflow graph saved as financial_agent_production.png")


# Optional: Display in Jupyter notebook
# display(Image(graph_image))

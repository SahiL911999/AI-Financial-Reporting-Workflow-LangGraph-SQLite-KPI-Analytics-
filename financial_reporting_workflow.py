#!/usr/bin/env python3
"""
AI Financial Reporting Workflow (Production)
===========================================

This script implements a production-ready LangGraph workflow that converts
natural-language finance questions into SQL queries against a local SQLite
database and produces a KPI-aware Markdown report.

Prerequisites
-------------
• database_schema.yaml          –  database schema description
• kpi_definitions.yaml          –  KPI target definitions
• purchase_orders.db            –  SQLite database with `purchase_orders` and
                                   `line_items` tables
• .env                          –  contains GROQ_API_KEY

Install the Python dependencies with:
    pip install -r requirements.txt
"""
from __future__ import annotations

import os
import sqlite3
import logging
import requests
import argparse
from datetime import datetime
from typing import Dict, List, Any
import markdown
from weasyprint import HTML


import pandas as pd
import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_google_genai import GoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langsmith import traceable



# ---------------------------------------------------------------------------
# Logging                                                                    
# ---------------------------------------------------------------------------
import logging
logger = logging.getLogger(__name__)
# --- Your clean logging setup ---
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# --- Silence noisy libraries ---
for noisy_logger in [
    "fontTools", "fontTools.subset",
    "weasyprint", "weasyprint.css",
    "urllib3", "reportlab", "PIL"
]:
    logging.getLogger(noisy_logger).setLevel(logging.WARNING)


# ---------------------------------------------------------------------------
# Environment & Config                                                       
# ---------------------------------------------------------------------------
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
# GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# LangSmith Configuration
LANGSMITH_TRACING = os.getenv("LANGSMITH_TRACING")
LANGSMITH_ENDPOINT = os.getenv("LANGSMITH_ENDPOINT")
LANGSMITH_API_KEY = os.getenv("LANGSMITH_API_KEY")
LANGSMITH_PROJECT = os.getenv("LANGSMITH_PROJECT")

# Log LangSmith status
if LANGSMITH_API_KEY:
    logger.info("✅ LangSmith tracing enabled for project: %s", LANGSMITH_PROJECT)
else:
    logger.warning("⚠️ LangSmith API key not found - tracing disabled")

# Paths – adjust if required
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
# Output directory for reports
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)
DB_PATH = os.path.join(BASE_DIR, "purchase_orders.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database_schema.yaml")
KPI_PATH = os.path.join(BASE_DIR, "kpi_definitions.yaml")

# ---------------------------------------------------------------------------
# Utility Classes                                                            
# ---------------------------------------------------------------------------
class DatabaseManager:
    """Thin wrapper around SQLite connection/validation/metadata."""

    def __init__(self, db_path: str):
        self.db_path = db_path

    # ---- helpers ---------------------------------------------------------
    def _connect(self):
        return sqlite3.connect(self.db_path)

    # ---- public API ------------------------------------------------------
    @traceable(name="Database Query Execution")
    def execute_query(self, query: str) -> pd.DataFrame:
        try:
            with self._connect() as conn:
                return pd.read_sql_query(query, conn)
        except Exception as exc:
            raise RuntimeError(f"Query execution failed: {exc}") from exc

    def validate_query(self, query: str) -> tuple[bool, str]:
        try:
            with self._connect() as conn:
                conn.execute(f"EXPLAIN {query}")
            return True, ""
        except Exception as exc:
            return False, str(exc)

    def get_table_info(self) -> str:
        try:
            with self._connect() as conn:
                cur = conn.cursor()
                cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = cur.fetchall()
                info_lines: list[str] = ["Database Tables:\n"]
                for (tbl,) in tables:
                    cur.execute(f"PRAGMA table_info({tbl})")
                    cols = cur.fetchall()
                    info_lines.append(f"\n{tbl}:")
                    for col in cols:
                        info_lines.append(f" - {col[1]} ({col[2]})")
                return "\n".join(info_lines)
        except Exception as exc:
            return f"Error retrieving table info: {exc}"

# ---------------------------------------------------------------------------
# Configuration loading                                                      
# ---------------------------------------------------------------------------

def load_yaml(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    with open(path, "r", encoding="utf-8") as fp:
        return yaml.safe_load(fp)

logger.info("Loading configuration files …")
DB_SCHEMA = load_yaml(SCHEMA_PATH)
KPI_DEFS = load_yaml(KPI_PATH)
DB = DatabaseManager(DB_PATH)

# ---------------------------------------------------------------------------
# Prompt context builders                                                    
# ---------------------------------------------------------------------------

def build_schema_context(schema: Dict[str, Any]) -> str:
    ctx_lines: list[str] = ["Database Schema:\n"]
    for table, tbl_info in schema["database"]["tables"].items():
        ctx_lines.append(f"Table: {table}")
        ctx_lines.append(f"Description: {tbl_info['description']}")
        ctx_lines.append("Fields:")
        for field, fld_info in tbl_info["fields"].items():
            ctx_lines.append(f" - {field} ({fld_info['type']}): {fld_info['description']}")
        ctx_lines.append("")
    # relationships
    if schema.get("relationships"):
        ctx_lines.append("Relationships:")
        for rel in schema["relationships"]:
            ctx_lines.append(
                f" - {rel['from_table']}.{rel['from_field']} -> "
                f"{rel['to_table']}.{rel['to_field']} ({rel['relationship_type']})"
            )
    return "\n".join(ctx_lines)


from typing import Dict, Any

def build_kpi_context(kpis: Dict[str, Any]) -> str:
    lines = ["KPI Targets, Thresholds, and Details:\n"]
    
    for key, kpi in kpis.get("kpis", {}).items():
        # Extract optional fields safely
        name = kpi.get("name", key)
        target = kpi.get("target", "N/A")
        unit = kpi.get("unit", "")
        warning = kpi.get("threshold_warning", "N/A")
        critical = kpi.get("threshold_critical", "N/A")
        direction = kpi.get("direction", "N/A")
        category = kpi.get("category", "uncategorized")
        formula = kpi.get("formula")
        impact = kpi.get("business_impact", "")
        
        # Add formatted KPI info
        lines.append(f"🔹 {name} ({category.replace('_', ' ').title()}):")
        lines.append(f"    • Target: {target}{unit}")
        lines.append(f"    • Warning Threshold: {warning}")
        lines.append(f"    • Critical Threshold: {critical}")
        lines.append(f"    • Direction: {direction.replace('_', ' ').title()}")
        
        if formula:
            lines.append(f"    • Formula: {formula}")
        if impact:
            lines.append(f"    • Business Impact: {impact}")
        lines.append("")  # Add spacing between KPIs
    
    return "\n".join(lines)


SCHEMA_CONTEXT = build_schema_context(DB_SCHEMA)
KPI_CONTEXT = build_kpi_context(KPI_DEFS)

# ---------------------------------------------------------------------------
# LLM setup                                                                  
# ---------------------------------------------------------------------------
LLM = ChatGroq(model="openai/gpt-oss-120b")
# LLM = GoogleGenerativeAI(model="gemini-2.5-pro")

# ---------------------------------------------------------------------------
# LangGraph state model                                                      
# ---------------------------------------------------------------------------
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

# ---------------------------------------------------------------------------
# Pydantic model for structured LLM output                                   
# ---------------------------------------------------------------------------
class SQLQueryResponse(BaseModel):
    sql_query: str
    explanation: str
    tables_used: List[str]
    key_metrics: List[str]

# ---------------------------------------------------------------------------
# Node definitions                                                           
# ---------------------------------------------------------------------------
@traceable(name="Schema Analysis")
def node_schema_analysis(state: WorkflowState) -> WorkflowState:
    logger.info("Step 1 – building schema & KPI context …")
    state.schema_context = SCHEMA_CONTEXT
    state.kpi_context = KPI_CONTEXT
    return state

@traceable(name="SQL Generation")
def node_sql_generation(state: WorkflowState) -> WorkflowState:
    logger.info("Step 2 – generating SQL (attempt %d/%d)…", state.retry_count + 1, state.max_retries)
    error_ctx = (
        f"\n\nPrevious attempt failed with error: {state.error_message}\n"
        "Please fix the SQL query to avoid this error."
        if state.retry_count and state.error_message else ""
    )
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            (
                "You are an expert SQL generator for SQLite.\n"
                "Use the provided schema to answer the user's question with a valid SQL query.\n\n"
                f"{state.schema_context}\n{error_ctx}"
            ),
        ),
        ("human", "{question}")
    ])
    try:
        structured_llm = LLM.with_structured_output(SQLQueryResponse)
        response: SQLQueryResponse = structured_llm.invoke(
            prompt.format_messages(question=state.user_question)
        )
        state.generated_sql = response.sql_query.strip()
        state.sql_explanation = response.explanation
        state.tables_used = response.tables_used
        state.key_metrics = response.key_metrics
        logger.info("✅ SQL generated successfully")
    except Exception as exc:
        state.error_message = f"SQL generation failed: {exc}"
        logger.error(state.error_message)
    return state

@traceable(name="Query Execution")
def node_query_execution(state: WorkflowState) -> WorkflowState:
    logger.info("Step 3 – executing SQL…")
    try:
        df = DB.execute_query(state.generated_sql)
        state.query_results = df.to_dict("records")
        logger.info("✅ Query executed (%d rows)", len(state.query_results))
        # simple context summary
        if state.query_results:
            cols = list(state.query_results[0].keys())
            state.context_summary = (
                f"Rows: {len(state.query_results)}\nColumns: {cols}\nSample: {state.query_results[:3]}"
            )
    except Exception as exc:
        state.error_message = f"Execution failed: {exc}"
        logger.error(state.error_message)
    return state


def routing_after_execution(state: WorkflowState):
    if state.error_message:
        if state.retry_count < state.max_retries:
            state.retry_count += 1
            return "generate_sql"  # retry from sql generation
        return "no_data"
    if not state.query_results:
        return "no_data"
    return "generate_report"

@traceable(name="Query Classification")
def node_report_generation(state: WorkflowState) -> WorkflowState:
    logger.info("Step 4 – generating analytical report…")
    if not state.query_results:
        state.final_report = (
            "⚠️ No data returned for the specified criteria."
        )
        return state
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            (
                "You are a senior financial analyst. Use the data context and KPI targets to write a "
                "comprehensive Markdown report and add relevant icons for better readability with the following sections:\n"
                "1. Executive Summary\n2. KPI Performance Analysis\n3. Data Analysis\n4. Recommendations"
            ),
        ),
        (
            "human",
            (
                "Data Context:\n{ctx}\n\nKPI Context:\n{kpi}\n\nQuestion: {q}\n"
                "Write the report."
            ),
        ),
    ])
    msg = prompt.format_messages(ctx=state.context_summary, kpi=state.kpi_context, q=state.user_question)
    try:
        llm_resp = LLM.invoke(msg)
        state.final_report = llm_resp.content
        logger.info("✅ Report generated")
    except Exception as exc:
        state.error_message = f"Report generation failed: {exc}"
        logger.error(state.error_message)
    return state

# --- Markdown file writer --------------------------------------------------

def save_markdown(report_md: str, sql: str, question: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(REPORTS_DIR, f"Financial_Report_{ts}.md")
    header = (
        f"# Financial Report\n\nPowered by Axiom World\n\nGenerated: {datetime.now():%Y-%m-%d %H:%M}\n\n"
        f"**Question:** {question}\n\n---\n\n"
    )
    with open(filename, "w", encoding="utf-8") as fp:
        fp.write(header)
        fp.write(report_md.strip())
        # fp.write("\n\n---\n\n## Generated SQL\n\n```sql\n" + sql + "\n```")
    return filename

@traceable(name="Markdown Save")
def node_markdown_save(state: WorkflowState) -> WorkflowState:
    logger.info("Step 5 – writing Markdown file…")
    if not state.final_report:
        state.error_message = "No report content to save"
        return state
    try:
        state.markdown_filename = save_markdown(
            state.final_report, state.generated_sql, state.user_question
        )
        logger.info("✅ Markdown saved to %s", state.markdown_filename)
    except Exception as exc:
        state.error_message = f"Markdown save failed: {exc}"
        logger.error(state.error_message)
    return state

def convert_md_to_pdf(md_file_path: str) -> str:
    """Convert Markdown file to PDF locally using WeasyPrint"""
    try:
        with open(md_file_path, "r", encoding="utf-8") as f:
            md_content = f.read()

        # Convert Markdown → HTML
        html_content = markdown.markdown(
            md_content,
            extensions=["tables", "fenced_code", "codehilite", "toc"]
        )

        # Basic CSS for styling
        html_template = f"""
        <html>
        <head>
        <meta charset="utf-8">
        <style>
        body {{
            font-family: "Helvetica", sans-serif;
            margin: 2em;
            line-height: 1.6;
        }}
        table {{
            border-collapse: collapse;
            width: 100%;
            margin: 1em 0;
        }}
        th, td {{
            border: 1px solid #ccc;
            padding: 8px 12px;
        }}
        code, pre {{
            background-color: #f4f4f4;
            border-radius: 4px;
            padding: 4px 8px;
            font-family: monospace;
        }}
        h1, h2, h3 {{
            color: #333;
        }}
        </style>
        </head>
        <body>
        {html_content}
        </body>
        </html>
        """

        # Generate PDF file path
        pdf_name = os.path.splitext(os.path.basename(md_file_path))[0] + ".pdf"
        output_pdf_path = os.path.join(REPORTS_DIR, pdf_name)

        # Convert HTML → PDF
        HTML(string=html_template).write_pdf(output_pdf_path)

        logger.info("✅ Local PDF generated successfully: %s", output_pdf_path)
        return output_pdf_path

    except Exception as exc:
        logger.error("PDF conversion failed: %s", exc)
        return ""


@traceable(name="PDF Conversion")
def node_pdf_conversion(state: WorkflowState) -> WorkflowState:
    logger.info("Step 6 – converting to PDF…")
    if not state.markdown_filename:
        state.error_message = "No markdown file to convert"
        return state
    
    try:
        state.pdf_filename = convert_md_to_pdf(state.markdown_filename)
        if state.pdf_filename:
            logger.info("✅ PDF conversion completed: %s", state.pdf_filename)
        else:
            state.error_message = "PDF conversion failed"
    except Exception as exc:
        state.error_message = f"PDF conversion error: {exc}"
        logger.error(state.error_message)
    
    return state

# NEW: Query Classification and Chat Mode Nodes
# ---------------------------------------------------------------------------

def node_query_classification(state: WorkflowState) -> WorkflowState:
    """Classify whether query needs full report or quick answer."""
    logger.info("Step 1.5 – classifying query intent...")
    
    # Skip classification if mode is explicitly set
    if state.query_mode in ['report', 'chat']:
        state.is_report_query = (state.query_mode == 'report')
        state.classification_confidence = 1.0
        logger.info("✅ Mode explicitly set to: %s", state.query_mode)
        return state
    
    # Classification prompt
    classification_prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            (
                "You are a query classifier. Determine if the user's question requires:\n"
                "- REPORT: A comprehensive financial report with analysis, files, and multiple sections\n"
                "- CHAT: A quick answer to a specific question\n\n"
                "REPORT indicators:\n"
                "• Keywords: 'report', 'analysis', 'comprehensive', 'detailed', 'summary', 'overview'\n"
                "• Requests for: trend analysis, comparative studies, multiple KPIs, business insights\n"
                "• Complex analytical questions requiring deep analysis\n\n"
                "CHAT indicators:\n"
                "• Keywords: 'what', 'how many', 'show', 'list', 'find', 'count'\n"
                "• Simple lookups, single metrics, specific data points\n"
                "• Quick factual questions\n\n"
                "Respond with only 'REPORT' or 'CHAT' followed by confidence (0.0-1.0).\n"
                "Format: 'REPORT 0.85' or 'CHAT 0.92'"
            ),
        ),
        ("human", "{question}")
    ])
    
    try:
        response = LLM.invoke(
            classification_prompt.format_messages(question=state.user_question)
        )
        
        # Parse response
        parts = response.content.strip().split()
        classification = parts[0].upper()
        confidence = float(parts[1]) if len(parts) > 1 else 0.8
        
        state.is_report_query = (classification == 'REPORT')
        state.classification_confidence = confidence
        
        logger.info("✅ Classification: %s (confidence: %.2f)", 
                   classification, confidence)
        
    except Exception as exc:
        # Default to chat mode on classification error
        state.is_report_query = False
        state.classification_confidence = 0.5
        logger.warning("Classification failed, defaulting to CHAT mode: %s", exc)
    
    return state

@traceable(name="Quick Answer Generation")
def node_quick_answer(state: WorkflowState) -> WorkflowState:
    """Generate quick answer without creating files."""
    logger.info("Step 2 (Chat Mode) – generating quick answer...")
    
    if not state.generated_sql or not state.query_results:
        state.quick_answer = "❌ Unable to retrieve data for your question."
        return state
    
    # Create quick answer prompt
    quick_prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            (  
                "You are a senior financial data assistant.\n\n"
                "Provide a concise yet informative answer to the user's question using the query results\n\n"
                "Be specific and factual, incorporating relevant numbers and key context.\n\n"
                "Explain the reasoning or relevant background briefly to enhance understanding.\n\n"
                "Keep the response conversational and under 200 words without excessive detail or lengthy analysis.\n\n"
                "Database Schema Context:\n{schema}\n\n"
                "KPI Context:\n{kpi}"
            ),
        ),
        (
            "human",
            (
                "Question: {question}\n\n"
                "Query Results Summary:\n{results}\n\n"
                "Provide an answer to the question."
            ),
        ),
    ])
    
    try:
        # Prepare results summary
        results_summary = f"Rows: {len(state.query_results)}\n"
        if state.query_results:
            results_summary += f"Sample data: {state.query_results[:3]}"
        
        response = LLM.invoke(
            quick_prompt.format_messages(
                question=state.user_question,
                results=results_summary,
                schema=state.schema_context,
                kpi=state.kpi_context
            )
        )
        
        state.quick_answer = response.content
        logger.info("✅ Quick answer generated (%d chars)", len(state.quick_answer))
        
    except Exception as exc:
        state.error_message = f"Quick answer generation failed: {exc}"
        logger.error(state.error_message)
    
    return state


def routing_after_classification(state: WorkflowState):
    """Route based on query classification."""
    if state.error_message:
        return "handle_no_data"
    
    if state.is_report_query:
        logger.info("→ Routing to REPORT mode")
        return "generate_sql"
    else:
        logger.info("→ Routing to CHAT mode")
        return "generate_sql_chat"  # Same SQL generation but different flow


def routing_after_execution_dual(state: WorkflowState):
    """Enhanced routing that considers mode after SQL execution."""
    # Handle errors first
    if state.error_message:
        if state.retry_count < state.max_retries:
            state.retry_count += 1
            return "generate_sql" if state.is_report_query else "generate_sql_chat"
        return "no_data"
    
    # Handle no data
    if not state.query_results:
        return "no_data"
    
    # Route based on mode
    if state.is_report_query:
        return "generate_report"  # Full report path
    else:
        return "quick_answer"     # Chat path


# ---------------------------------------------------------------------------
# Workflow builder                                                           
# ---------------------------------------------------------------------------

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

# ---------------------------------------------------------------------------
# Public API                                                                 
# ---------------------------------------------------------------------------
@traceable(name="Financial Analysis Workflow", run_type="chain")
def run_financial_analysis(fin_graph, question: str, mode: str = "auto") -> WorkflowState:
    """
    Run financial analysis with dual-mode capability.
    
    Args:
        fin_graph: Compiled LangGraph workflow
        question: User's natural language question
        mode: 'auto' (classify), 'report' (force report), 'chat' (force chat)
    
    Returns:
        WorkflowState with results
    """
    logger.info("Starting analysis for question: %s (mode: %s)", question, mode)
    
    # Validate mode parameter
    if mode not in ['auto', 'report', 'chat']:
        logger.warning("Invalid mode '%s', defaulting to 'auto'", mode)
        mode = 'auto'
    
    initial_state = WorkflowState(user_question=question, query_mode=mode)

    # Invoke the graph
    result = fin_graph.invoke(initial_state)

    # Handle result conversion (existing logic)
    if isinstance(result, dict):
        try:
            final_state = WorkflowState(**result)
            logger.debug("Converted dict result to WorkflowState")
        except Exception as exc:
            logger.error("Failed to convert result dict to WorkflowState: %s", exc)
            final_state = WorkflowState(user_question=question, error_message=f"Conversion error: {exc}")
    elif isinstance(result, WorkflowState):
        final_state = result
    else:
        logger.warning("fin_graph.invoke returned unexpected type: %s", type(result))
        final_state = WorkflowState(user_question=question, error_message=f"Unexpected return type: {type(result)}")

    # Log results based on mode
    if final_state.is_report_query:
        if getattr(final_state, "markdown_filename", None):
            logger.info("Report saved to %s", final_state.markdown_filename)
        if getattr(final_state, "pdf_filename", None):
            logger.info("PDF saved to %s", final_state.pdf_filename)
    else:
        if getattr(final_state, "quick_answer", None):
            logger.info("Quick answer generated: %s", final_state.quick_answer[:100] + "...")
    
    if getattr(final_state, "error_message", None):
        logger.error("Workflow finished with error: %s", final_state.error_message)

    return final_state


# ---------------------------------------------------------------------------
# CLI driver                                                                 
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    agent_graph = build_workflow()
    parser = argparse.ArgumentParser(description="AI Financial Reporting (Dual Mode)")
    parser.add_argument("question", nargs="*", help="Natural-language question")
    parser.add_argument(
        "--mode", 
        choices=['auto', 'report', 'chat'],
        default='auto',
        help="Processing mode: auto (classify), report (force report), chat (force quick answer)"
    )
    args = parser.parse_args()

    if args.question:
        q = " ".join(args.question)
        result = run_financial_analysis(
            fin_graph=agent_graph,
            question=q,
            mode=args.mode
        )
        
        # Display result based on mode
        if result.is_report_query:
            print(f"📊 Report Mode - Files generated:")
            if result.markdown_filename:
                print(f"   • Markdown: {result.markdown_filename}")
            if result.pdf_filename:
                print(f"   • PDF: {result.pdf_filename}")
        else:
            print(f"💬 Chat Mode - Answer:")
            print(f"   {result.quick_answer}")
            
    else:
        print("Usage examples:")
        print('  python financial_reporting_workflow.py "How many emergency orders do we have?"')
        print('  python financial_reporting_workflow.py "Generate comprehensive financial report" --mode report')
        print('  python financial_reporting_workflow.py "What is total revenue?" --mode chat')
# 🏦 AI Financial Reporting Workflow (LangGraph-SQLite-KPI-Analytics)

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Workflow-green.svg)](https://github.com/langchain-ai/langgraph)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![SQLite](https://img.shields.io/badge/Database-SQLite-lightgrey.svg)](https://www.sqlite.org/)

> **Transform natural language questions into comprehensive financial reports with AI-powered SQL generation, KPI analysis, and automated report generation.**

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Prerequisites](#-prerequisites)
- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Usage](#-usage)
- [Configuration](#-configuration)
- [Project Structure](#-project-structure)
- [Workflow Process](#-workflow-process)
- [Frontend Interface](#-frontend-interface)
- [API Reference](#-api-reference)
- [Examples](#-examples)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)
- [License](#-license)
- [Acknowledgments](#-acknowledgments)

---

## 🌟 Overview

The **AI Financial Reporting Workflow** is a production-ready system that leverages advanced AI technologies to automate financial data analysis and reporting. It converts plain English questions into SQL queries, executes them against your financial database, and generates professional analytical reports with KPI performance insights.

### What Makes This Special?

- **🤖 Natural Language Processing**: Ask questions in plain English, get SQL queries automatically
- **📊 Intelligent KPI Analysis**: Automatic comparison against predefined targets and thresholds
- **🔄 Dual-Mode Operation**: Choose between comprehensive reports or quick chat-style answers
- **🎯 Error Recovery**: Built-in retry mechanisms with intelligent error handling
- **📄 Professional Output**: Generate both Markdown and PDF reports with styling
- **🔍 LangSmith Integration**: Full observability and tracing for debugging and optimization
- **🌐 Web Interface**: Beautiful Gradio-based UI with authentication and real-time logging

---

## ✨ Key Features

### Core Capabilities

- **Natural Language to SQL**: Convert business questions into optimized SQL queries
- **Automated Report Generation**: Create comprehensive financial reports with executive summaries
- **KPI Performance Tracking**: Monitor metrics against targets with warning/critical thresholds
- **Multi-Table Analysis**: Handle complex queries across related database tables
- **Real-Time Processing**: Stream logs and updates during report generation
- **File Management**: Automatic timestamped report storage with easy access

### Technical Features

- **LangGraph Workflow**: State-based workflow orchestration for reliable processing
- **Structured Output**: Pydantic models ensure consistent AI responses
- **Query Classification**: Intelligent routing between report and chat modes
- **Retry Logic**: Automatic retry with error context for failed queries
- **PDF Conversion**: Local PDF generation using WeasyPrint
- **Authentication**: Secure CSV-based user authentication system

---

## 🏗️ Architecture

The system uses **LangGraph** for workflow orchestration, creating a robust state machine that handles the entire analysis pipeline:

```
┌─────────────────┐
│  User Question  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Schema Analysis │ ◄── Load DB Schema & KPI Definitions
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│Query Classifier │ ◄── Determine Report vs Chat Mode
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌────────┐
│ Report │ │  Chat  │
│  Mode  │ │  Mode  │
└───┬────┘ └───┬────┘
    │          │
    ▼          ▼
┌─────────────────┐
│ SQL Generation  │ ◄── AI-Powered Query Creation
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│Query Execution  │ ◄── Execute Against SQLite DB
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌────────┐
│ Report │ │ Quick  │
│Generate│ │ Answer │
└───┬────┘ └───┬────┘
    │          │
    ▼          │
┌────────┐     │
│Save MD │     │
└───┬────┘     │
    │          │
    ▼          │
┌────────┐     │
│PDF Gen │     │
└───┬────┘     │
    │          │
    └────┬─────┘
         ▼
    ┌────────┐
    │  END   │
    └────────┘
```

### Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Workflow Engine** | LangGraph | State-based workflow orchestration |
| **LLM Provider** | Groq (GPT-OSS-120B) | Natural language processing |
| **Database** | SQLite | Financial data storage |
| **Data Processing** | Pandas | Query result manipulation |
| **Validation** | Pydantic | Structured data validation |
| **Report Generation** | Markdown + WeasyPrint | Professional document creation |
| **Web Interface** | Gradio | Interactive user interface |
| **Observability** | LangSmith | Workflow tracing and debugging |

---

## 📦 Prerequisites

### System Requirements

- **Python**: 3.8 or higher
- **Operating System**: Windows, macOS, or Linux
- **Memory**: Minimum 4GB RAM recommended
- **Disk Space**: 500MB for dependencies + space for reports

### Required API Keys

- **Groq API Key**: For LLM access ([Get one here](https://console.groq.com/))
- **LangSmith API Key** (Optional): For workflow tracing ([Get one here](https://smith.langchain.com/))

---

## 🚀 Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/SahiL911999/AI-Financial-Reporting-Workflow-LangGraph-SQLite-KPI-Analytics-.git
cd AI-Financial-Reporting-Workflow-LangGraph-SQLite-KPI-Analytics-
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file in the project root:

```env
# Required
GROQ_API_KEY=your_groq_api_key_here

# Optional - LangSmith Tracing
LANGSMITH_TRACING=true
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_API_KEY=your_langsmith_api_key_here
LANGSMITH_PROJECT=financial-reporting
```

### Step 5: Verify Installation

```bash
python financial_reporting_workflow.py "How many purchase orders do we have?"
```

---

## 🎯 Quick Start

### Command Line Usage

```bash
# Basic query (auto-detects mode)
python financial_reporting_workflow.py "What is our total revenue?"

# Force report mode
python financial_reporting_workflow.py "Analyze Q4 performance" --mode report

# Force chat mode for quick answers
python financial_reporting_workflow.py "How many orders?" --mode chat
```

### Python API Usage

```python
from financial_reporting_workflow import build_workflow, run_financial_analysis

# Build the workflow graph
workflow = build_workflow()

# Run analysis
result = run_financial_analysis(
    fin_graph=workflow,
    question="What are our top 5 suppliers by order volume?",
    mode="auto"  # or "report" or "chat"
)

# Access results
if result.is_report_query:
    print(f"Report saved: {result.markdown_filename}")
    print(f"PDF saved: {result.pdf_filename}")
else:
    print(f"Answer: {result.quick_answer}")
```

### Web Interface

```bash
# Start the Gradio web interface
python app.py
```

Then open your browser to `http://localhost:7860`

**Default Login Credentials:**
- Username: `admin`
- Password: `admin`

---

## 📖 Usage

### Dual-Mode Operation

The system intelligently classifies queries into two modes:

#### 1. Report Mode 🗂️
**Triggers**: Keywords like "report", "analysis", "comprehensive", "detailed", "summary"

**Output**: 
- Full markdown report with sections
- PDF version with styling
- Executive summary
- KPI performance analysis
- Data insights
- Recommendations

**Example Questions**:
```
"Generate a comprehensive financial report for Q4"
"Analyze supplier performance trends"
"Create a detailed summary of emergency orders"
```

#### 2. Chat Mode 💬
**Triggers**: Keywords like "what", "how many", "show", "list", "count"

**Output**:
- Quick, concise answer
- No file generation
- Faster response time
- Conversational format

**Example Questions**:
```
"How many orders were placed last month?"
"What is the average order value?"
"Show me the top 3 suppliers"
```

### Advanced Usage

#### Custom Mode Selection

```python
# Force report generation
result = run_financial_analysis(
    fin_graph=workflow,
    question="Show order statistics",
    mode="report"  # Override auto-detection
)

# Force quick answer
result = run_financial_analysis(
    fin_graph=workflow,
    question="Generate comprehensive analysis",
    mode="chat"  # Override auto-detection
)
```

#### Batch Processing

```python
questions = [
    "What's our total revenue this quarter?",
    "How many emergency orders did we process?",
    "Which suppliers have the highest defect rates?"
]

results = []
for question in questions:
    result = run_financial_analysis(workflow, question)
    results.append(result)
```

---

## ⚙️ Configuration

### Database Schema Configuration

Edit [`database_schema.yaml`](database_schema.yaml) to define your database structure:

```yaml
database:
  path: purchase_orders.db
  type: sqlite
  tables:
    purchase_orders:
      primary_key: po_number
      description: "Main purchase order records"
      fields:
        po_number:
          type: TEXT
          description: "Unique purchase order identifier"
        vendor_name:
          type: TEXT
          description: "Name of the supplier/vendor"
        total_amount:
          type: REAL
          description: "Total monetary value"

relationships:
  - from_table: line_items
    from_field: po_number
    to_table: purchase_orders
    to_field: po_number
    relationship_type: many_to_one
```

### KPI Definitions

Edit [`kpi_definitions.yaml`](kpi_definitions.yaml) to set your performance targets:

```yaml
kpis:
  on_time_delivery:
    name: "On-Time Delivery Rate"
    description: "Percentage of orders delivered on time"
    target: 95
    threshold_warning: 90
    threshold_critical: 80
    unit: "percentage"
    direction: "higher_is_better"
    category: "performance"
    business_impact: "Indicates supplier reliability"
    
  emergency_order_rate:
    name: "Emergency Order Rate"
    description: "Percentage of emergency orders"
    target: 5
    threshold_warning: 10
    threshold_critical: 15
    unit: "percentage"
    direction: "lower_is_better"
    category: "planning"
```

---

## 📁 Project Structure

```
.
├── app.py                 # Web interface
├── financial_reporting_workflow.py  # Main workflow
├── graph_creator.py       # Workflow visualization
├── requirements.txt       # Dependencies
├── database_schema.yaml   # DB configuration
├── kpi_definitions.yaml   # KPI definitions
├── frontend_server/      # Server components
└── frontend_local/       # Local interface
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests.

1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Open a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 👨‍💻 Contributors

- [Sahil Ranmbail](https://github.com/SahiL911999) - Project Creator and Maintainer
AI-Financial-Reporting-Workflow-LangGraph-SQLite-KPI-Analytics-/
│
├── 📄 financial_reporting_workflow.py    # Main workflow engine
├── 📄 graph_creator.py                   # Workflow visualization generator
├── 📄 app.py.py                          # Alternative entry point
│
├── 📊 Database Files
│   ├── purchase_orders.db                # SQLite database
│   ├── companies.csv                     # Company data
│   ├── income_statements.csv             # Financial statements
│   ├── line_items.csv                    # Order line items
│   ├── purchase_orders.csv               # Purchase order data
│   └── users.csv                         # User authentication data
│
├── ⚙️ Configuration Files
│   ├── database_schema.yaml              # Database structure definition
│   ├── kpi_definitions.yaml              # KPI targets and thresholds
│   ├── requirements.txt                  # Python dependencies
│   ├── .env                              # Environment variables (create this)
│   └── .gitignore                        # Git ignore rules
│
├── 📓 Documentation
│   ├── README.md                         # This file
│   ├── LICENSE                           # MIT License
│   └── langgraph_financial_reporting.ipynb  # Jupyter notebook demo
│
├── 🖼️ Visualizations
│   ├── financial_agent_graph.png         # Workflow diagram
│   └── graph.png                         # Alternative workflow view
│
└── 🌐 Frontend Applications
    ├── frontend_local/
    │   └── financial_reporting_app.py    # Local Gradio interface
    └── frontend_server/
        ├── financial_reporting_app.py    # Server deployment version
        ├── financial_reporting.service   # Systemd service file
        └── gradio-dual-mode-app.py       # Dual-mode interface
```

---

## 🔄 Workflow Process

### Detailed Step-by-Step Flow

#### 1. **Initialization Phase**
```python
# Load environment and configuration
load_dotenv()
DB_SCHEMA = load_yaml(SCHEMA_PATH)
KPI_DEFS = load_yaml(KPI_PATH)
DB = DatabaseManager(DB_PATH)
```

#### 2. **Schema Analysis Node**
- Loads database schema context
- Loads KPI definitions and targets
- Prepares context for AI processing

#### 3. **Query Classification Node** (New in v2.0)
- Analyzes user question intent
- Determines report vs chat mode
- Calculates classification confidence
- Routes to appropriate workflow path

#### 4. **SQL Generation Node**
- Constructs AI prompt with schema context
- Includes error context for retries
- Uses structured output for validation
- Extracts SQL, explanation, tables, and metrics

#### 5. **Query Execution Node**
- Validates SQL syntax
- Executes against SQLite database
- Converts results to structured format
- Creates context summary for analysis

#### 6. **Conditional Routing**
- **On Error**: Retry with error context (up to 3 attempts)
- **No Data**: Generate "no results" message
- **Success**: Route to report or chat generation

#### 7A. **Report Generation Path**
- Analyzes data with KPI context
- Generates comprehensive markdown report
- Saves to timestamped file
- Converts to styled PDF

#### 7B. **Quick Answer Path**
- Generates concise response
- Returns answer directly
- No file creation
- Faster completion

---

## 🌐 Frontend Interface

### Features

- **🔐 Authentication**: Secure login with CSV-based user management
- **💬 Interactive Chat**: Real-time query processing with streaming logs
- **📊 Report Management**: View, download, and open generated reports
- **🎨 Modern UI**: ChatGPT-inspired design with gradient themes
- **📱 Responsive**: Works on desktop and mobile devices
- **🔄 Auto-Refresh**: Reports list updates after generation

### Screenshots

#### Login Screen
```
┌─────────────────────────────────────┐
│  🏦 AI Financial Reporting System   │
│                                     │
│  Username: [____________]           │
│  Password: [____________]           │
│           [🔐 Login]                │
└─────────────────────────────────────┘
```

#### Main Interface
```
┌─────────────────────────────────────────────────────┐
│  💬 Your Financial Question                         │
│  ┌───────────────────────────────────────────────┐ │
│  │ How many emergency orders do we have?         │ │
│  └───────────────────────────────────────────────┘ │
│                [🚀 Generate Report]                 │
│                                                     │
│  📁 Generated Reports                               │
│  ┌───────────────────────────────────────────────┐ │
│  │ 📑 Financial_Report_20240115_143022.pdf       │ │
│  │ 📑 Financial_Report_20240115_120530.pdf       │ │
│  └───────────────────────────────────────────────┘ │
│                                                     │
│  📊 Processing Logs & Results                       │
│  ┌───────────────────────────────────────────────┐ │
│  │ [2024-01-15 14:30:22] Starting analysis...    │ │
│  │ [2024-01-15 14:30:23] ✅ SQL generated        │ │
│  │ [2024-01-15 14:30:24] ✅ Query executed       │ │
│  └───────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────┘
```

---

## 📚 API Reference

### Core Functions

#### `build_workflow() -> CompiledGraph`
Constructs and compiles the LangGraph workflow.

**Returns**: Compiled workflow graph ready for execution

**Example**:
```python
workflow = build_workflow()
```

#### `run_financial_analysis(fin_graph, question, mode="auto") -> WorkflowState`
Main entry point for financial analysis.

**Parameters**:
- `fin_graph` (CompiledGraph): The compiled workflow graph
- `question` (str): Natural language question
- `mode` (str): Processing mode - "auto", "report", or "chat"

**Returns**: WorkflowState object with results

**Example**:
```python
result = run_financial_analysis(
    fin_graph=workflow,
    question="What is our average order value?",
    mode="auto"
)
```

### WorkflowState Attributes

```python
class WorkflowState:
    # Input
    user_question: str                    # Original question
    query_mode: str                       # "auto", "report", or "chat"
    
    # Classification
    is_report_query: bool                 # True if report mode
    classification_confidence: float      # 0.0 to 1.0
    
    # Context
    schema_context: str                   # Database schema description
    kpi_context: str                      # KPI definitions
    
    # SQL Generation
    generated_sql: str                    # Generated SQL query
    sql_explanation: str                  # Human-readable explanation
    tables_used: List[str]                # Tables involved
    key_metrics: List[str]                # Metrics calculated
    
    # Execution
    query_results: List[Dict]             # Query results
    context_summary: str                  # Results summary
    
    # Output
    final_report: str                     # Markdown report content
    quick_answer: str                     # Chat mode answer
    markdown_filename: str                # Saved report path
    pdf_filename: str                     # Saved PDF path
    
    # Error Handling
    error_message: str                    # Error details
    retry_count: int                      # Current retry attempt
    max_retries: int                      # Maximum retries (default: 3)
```

---

## 💡 Examples

### Example 1: Basic Financial Query

```python
from financial_reporting_workflow import build_workflow, run_financial_analysis

workflow = build_workflow()

result = run_financial_analysis(
    fin_graph=workflow,
    question="What is our total revenue for Q4 2024?"
)

print(f"SQL Generated: {result.generated_sql}")
print(f"Report saved to: {result.markdown_filename}")
```

### Example 2: KPI Performance Analysis

```python
result = run_financial_analysis(
    fin_graph=workflow,
    question="Are we meeting our on-time delivery targets?",
    mode="report"
)

# Access KPI analysis from the report
print(result.final_report)
```

### Example 3: Supplier Analysis

```python
result = run_financial_analysis(
    fin_graph=workflow,
    question="Which suppliers have the highest defect rates?",
    mode="report"
)

# Check if analysis was successful
if not result.error_message:
    print(f"✅ Analysis complete!")
    print(f"📄 Markdown: {result.markdown_filename}")
    print(f"📑 PDF: {result.pdf_filename}")
else:
    print(f"❌ Error: {result.error_message}")
```

### Example 4: Quick Data Lookup

```python
result = run_financial_analysis(
    fin_graph=workflow,
    question="How many emergency orders were placed last month?",
    mode="chat"
)

print(f"Answer: {result.quick_answer}")
# No files generated in chat mode
```

### Example 5: Batch Processing

```python
questions = [
    "What's our average order value?",
    "How many suppliers do we have?",
    "What percentage of orders are emergency orders?"
]

for question in questions:
    result = run_financial_analysis(workflow, question, mode="chat")
    print(f"Q: {question}")
    print(f"A: {result.quick_answer}\n")
```

---

## 🔧 Troubleshooting

### Common Issues

#### Issue 1: "GROQ_API_KEY not found"
**Solution**: Create `.env` file with your API key
```env
GROQ_API_KEY=your_actual_api_key_here
```

#### Issue 2: "Database file not found"
**Solution**: Ensure `purchase_orders.db` exists in the project directory
```bash
ls -la purchase_orders.db
```

#### Issue 3: SQL Generation Failures
**Solution**: Verify database schema accuracy
```python
from financial_reporting_workflow import DatabaseManager

db = DatabaseManager("purchase_orders.db")
print(db.get_table_info())
```

#### Issue 4: PDF Generation Errors
**Solution**: Install system dependencies for WeasyPrint
```bash
# Ubuntu/Debian
sudo apt-get install python3-dev python3-pip python3-cffi libcairo2 libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf2.0-0 libffi-dev shared-mime-info

# macOS
brew install cairo pango gdk-pixbuf libffi

# Windows
# WeasyPrint should work out of the box with pip install
```

#### Issue 5: Empty Query Results
**Solution**: Check data availability and query logic
```python
result = run_financial_analysis(workflow, "Your question")
print(f"Generated SQL: {result.generated_sql}")
print(f"Results: {result.query_results}")
```

### Debug Mode

Enable detailed logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### LangSmith Tracing

View detailed workflow execution:
1. Set up LangSmith in `.env`
2. Visit https://smith.langchain.com/
3. View traces for your project

---

## 🤝 Contributing

We welcome contributions! Here's how you can help:

### Ways to Contribute

1. **🐛 Report Bugs**: Open an issue with detailed reproduction steps
2. **💡 Suggest Features**: Share your ideas for improvements
3. **📝 Improve Documentation**: Help make docs clearer
4. **🔧 Submit Pull Requests**: Fix bugs or add features

### Development Setup

```bash
# Fork and clone the repository
git clone https://github.com/yourusername/AI-Financial-Reporting-Workflow.git
cd AI-Financial-Reporting-Workflow

# Create a feature branch
git checkout -b feature/your-feature-name

# Make your changes and test
python financial_reporting_workflow.py "Test question"

# Commit and push
git add .
git commit -m "Add: your feature description"
git push origin feature/your-feature-name

# Open a Pull Request
```

### Code Style

- Follow PEP 8 guidelines
- Add docstrings to functions
- Include type hints
- Write descriptive commit messages

---

## 📄 License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

```
MIT License

Copyright (c) 2025 SahiL

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
```

---

## 🙏 Acknowledgments

### Technologies Used

- **[LangGraph](https://github.com/langchain-ai/langgraph)** - Workflow orchestration framework
- **[LangChain](https://github.com/langchain-ai/langchain)** - LLM application framework
- **[Groq](https://groq.com/)** - High-performance LLM inference
- **[Gradio](https://gradio.app/)** - Web interface framework
- **[WeasyPrint](https://weasyprint.org/)** - PDF generation library
- **[Pydantic](https://pydantic-docs.helpmanual.io/)** - Data validation
- **[Pandas](https://pandas.pydata.org/)** - Data manipulation

### Special Thanks

- The LangChain team for excellent documentation and support
- The open-source community for invaluable tools and libraries
- All contributors who have helped improve this project

---

## 📞 Support

### Get Help

- **📖 Documentation**: Read the full docs in [`AI_Financial_Reporting_Documentation.md`](AI_Financial_Reporting_Documentation.md)
- **💬 Issues**: [Open an issue](https://github.com/yourusername/AI-Financial-Reporting-Workflow/issues)
- **📧 Email**: Contact the maintainer for support

### Stay Updated

- ⭐ Star this repository to show support
- 👀 Watch for updates and new features
- 🔔 Enable notifications for important changes

---

## 🎯 Roadmap

### Upcoming Features

- [ ] Multi-database support (PostgreSQL, MySQL)
- [ ] Advanced visualization with charts and graphs
- [ ] Email report delivery
- [ ] Scheduled report generation
- [ ] Custom report templates
- [ ] API endpoint for integration
- [ ] Docker containerization
- [ ] Cloud deployment guides

---

## 📊 Project Stats

- **Lines of Code**: ~2,500+
- **Python Version**: 3.8+
- **Dependencies**: 15+ packages
- **Documentation**: Comprehensive
- **Test Coverage**: In development
- **Active Development**: Yes

---

<div align="center">

### 🌟 If you find this project useful, please consider giving it a star! 🌟

**Built with ❤️ by the AI Financial Reporting Team**

**Contribution by: Sahil Ranmbail**

---

*Last Updated: January 2025*

</div>
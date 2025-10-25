import os
import shutil
import gradio as gr
import logging
import io
import sys
from pathlib import Path
from typing import Tuple, Optional
from contextlib import redirect_stdout, redirect_stderr
import csv

# Step 1: Go up one folder to reach /sourcewall
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# Step 2: Go up another level to reach the project root (/Source Wall)
project_root = os.path.abspath(os.path.join(parent_dir, '..'))

# Step 3: Add that to sys.path so Python can find "sourcewall"
sys.path.insert(0, project_root)

from financial_reporting_workflow import build_workflow, run_financial_analysis

# Initialize the workflow graph once
WORKFLOW_GRAPH = build_workflow()

# Setup logging capture with streaming
class StreamingLogCapture:
    def __init__(self):
        self.logs = []
        self.handler = None
        self.original_handlers = []
        self.callback = None
    
    def start_capture(self, callback=None):
        self.logs = []
        self.callback = callback
        
        # Remove existing handlers to prevent duplicates
        root_logger = logging.getLogger()
        self.original_handlers = root_logger.handlers[:]
        root_logger.handlers.clear()
        
        # Add our custom handler
        self.handler = logging.StreamHandler(self)
        self.handler.setLevel(logging.INFO)
        formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] %(message)s', 
                                    datefmt='%Y-%m-%d %H:%M:%S')
        self.handler.setFormatter(formatter)
        root_logger.addHandler(self.handler)
    
    def stop_capture(self):
        if self.handler:
            root_logger = logging.getLogger()
            root_logger.removeHandler(self.handler)
            # Restore original handlers
            root_logger.handlers = self.original_handlers
        self.callback = None
    
    def write(self, message):
        if message.strip():
            self.logs.append(message.strip())
            if self.callback:
                self.callback('\n'.join(self.logs))
    
    def flush(self):
        pass
    
    def get_logs(self):
        return '\n'.join(self.logs)

log_capture = StreamingLogCapture()

def get_reports_files():
    """Get list of PDF report files only."""
    reports_dir = os.path.join(project_root, 'sourcewall', 'reports')
    
    if not os.path.exists(reports_dir):
        return []
    
    try:
        files = [f for f in os.listdir(reports_dir) 
                if os.path.isfile(os.path.join(reports_dir, f)) and f.lower().endswith('.pdf')]
        files.sort(key=lambda x: os.path.getmtime(os.path.join(reports_dir, x)), reverse=True)
        return [(f, os.path.join(reports_dir, f)) for f in files]
    except:
        return []

def get_reports_choices():
    """Return a list of filenames (sorted) to be used as choices in a dropdown."""
    files = get_reports_files()
    return [f for f, p in files]

def resolve_report_path(filename: str) -> Optional[str]:
    """Given a filename from the dropdown, return the absolute path or None."""
    files = get_reports_files()
    for f, p in files:
        if f == filename:
            return p
    return None

def download_selected_file(filename: str):
    """Return the absolute path to the selected PDF so Gradio can serve it as a file download."""
    if not filename:
        return None
    path = resolve_report_path(filename)
    if not path or not os.path.exists(path):
        return None
    try:
        import urllib.parse
        encoded = urllib.parse.quote(path, safe='')
        return f"/gradio_api/file={encoded}"
    except Exception:
        return None

def refresh_reports_dropdown():
    """Return a Gradio update for the dropdown choices and pre-select the newest file if present."""
    choices = get_reports_choices()
    if choices:
        return gr.update(choices=choices, value=choices[0])
    return gr.update(choices=[], value=None)

def ensure_users_csv(path=None):
    """Ensure the users CSV exists. If missing, create a default admin user."""
    if path is None:
        path = os.path.join(project_root, 'sourcewall', 'users.csv')
    if not os.path.exists(path):
        try:
            sample_users = [
                ('admin', 'admin')
            ]
            with open(path, 'w', newline='') as f:
                writer = csv.writer(f)
                for u, p in sample_users:
                    writer.writerow([u, p])
        except Exception:
            pass
    return path

def authenticate_user(username: str, password: str) -> Tuple[bool, str]:
    """Authenticate against the users CSV. Returns (success, message)."""
    if not username or not password:
        return False, "❌ Username and password required"

    users_csv = ensure_users_csv()
    try:
        with open(users_csv, newline='') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) < 2:
                    continue
                u = row[0].strip()
                p = row[1].strip()
                if username == u and password == p:
                    return True, f"✅ Welcome, {username}!"
    except Exception as e:
        return False, f"❌ Error reading users file: {e}"

    return False, "❌ Invalid username or password"

def process_query_with_streaming(question: str, mode: str):
    """
    Process financial query with dual-mode support and yield real-time streaming updates.
    
    Args:
        question: User's natural language question
        mode: 'auto', 'chat', or 'report'
    
    Yields:
        Tuple of (chat_answer, logs)
    """
    if not question.strip():
        yield "❌ Please enter a question", "No query provided"
        return
    
    try:
        # Start log capture
        log_capture.start_capture()
        
        # Initial status
        yield "", "🔄 Starting analysis..."
        
        import time
        import threading
        
        # Run workflow in thread to allow streaming
        result_container = {}
        exception_container = {}
        
        def run_workflow():
            try:
                result_container['result'] = run_financial_analysis(WORKFLOW_GRAPH, question.strip(), mode)
            except Exception as e:
                exception_container['error'] = e
        
        # Start workflow thread
        workflow_thread = threading.Thread(target=run_workflow)
        workflow_thread.start()
        
        # Stream logs while workflow runs
        while workflow_thread.is_alive():
            current_logs = log_capture.get_logs()
            if current_logs:
                yield "", current_logs
            time.sleep(0.5)  # Update every 500ms
        
        # Wait for thread to complete
        workflow_thread.join()
        
        # Stop log capture
        log_capture.stop_capture()
        
        # Check for exceptions
        if 'error' in exception_container:
            final_logs = log_capture.get_logs() + f"\n\n❌ Unexpected error: {exception_container['error']}"
            yield "", final_logs
            return
        
        # Get final result
        result = result_container.get('result')
        if not result:
            yield "", log_capture.get_logs() + "\n\n❌ No result returned"
            return
            
        if result.error_message:
            final_logs = log_capture.get_logs() + f"\n\n❌ Error: {result.error_message}"
            yield "", final_logs
            return
        
        # Handle dual-mode results
        final_logs = log_capture.get_logs()
        chat_answer = ""
        
        # Check if this was a report or chat query
        if hasattr(result, 'is_report_query') and result.is_report_query:
            # REPORT MODE - Files were generated
            md_path = getattr(result, 'markdown_filename', "")
            pdf_path = getattr(result, 'pdf_filename', "")
            
            chat_answer = "📊 **Report Generated Successfully!**\n\n"
            
            if pdf_path:
                filename = os.path.basename(pdf_path)
                chat_answer += f"📑 **PDF Report:** {filename}\n"
                final_logs += f"\n📑 PDF: {filename}"
            
            if md_path:
                filename = os.path.basename(md_path)
                chat_answer += f"📄 **Markdown:** {filename}\n"
                final_logs += f"\n📄 Markdown: {filename}"
            
            chat_answer += "\n*Use the file selector on the right to download your reports.*"
                
        else:
            # CHAT MODE - Quick answer provided
            chat_answer = getattr(result, 'quick_answer', "No answer provided")
            final_logs += f"\n\n💬 Quick Answer Generated"
        
        # Add confidence info if available
        if hasattr(result, 'classification_confidence'):
            conf = result.classification_confidence
            final_logs += f"\n🎯 Classification confidence: {conf:.2f}"
            
        yield chat_answer, final_logs
        
    except Exception as e:
        log_capture.stop_capture()
        final_logs = log_capture.get_logs() + f"\n\n❌ Unexpected error: {str(e)}"
        yield "", final_logs

def open_file_system(file_path):
    """Open file with system default application."""
    import subprocess
    import platform
    
    if not os.path.exists(file_path):
        return f"File not found: {file_path}"
    
    try:
        system = platform.system()
        if system == "Darwin":  # macOS
            subprocess.run(["open", file_path])
        elif system == "Windows":
            os.startfile(file_path)
        else:  # Linux
            subprocess.run(["xdg-open", file_path])
        return f"Opened: {os.path.basename(file_path)}"
    except Exception as e:
        return f"Error opening file: {str(e)}"

def create_interface():
    """Create and configure the Gradio interface."""
    
    # Professional theme
    theme = gr.themes.Base(
        primary_hue="blue",
        secondary_hue="emerald",
        neutral_hue="slate",
        font=gr.themes.GoogleFont("Inter")
    ).set(
        body_background_fill="*neutral_50",
        block_background_fill="white",
        border_color_primary="*neutral_200",
        button_primary_background_fill="*primary_600",
        button_primary_background_fill_hover="*primary_700"
    )
    
    with gr.Blocks(
        title="AI Financial Reporting System",
        theme=theme,
        css="""
        .main-container { 
            max-width: 1400px; 
            margin: 0 auto; 
            padding: 20px;
        }
        
        /* Compact Centered Login */
        .login-wrapper {
            display: flex !important;
            justify-content: center !important;
            align-items: center !important;
            min-height: 60vh !important;
            padding: 20px !important;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        }
        
        .login-card {
            width: 400px !important;
            max-width: 90vw !important;
            background: white !important;
            border-radius: 16px !important;
            padding: 2.5rem 2rem !important;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.15) !important;
            text-align: center !important;
        }
        
        .login-title {
            font-size: 1.8rem !important;
            font-weight: 700 !important;
            color: #1f2937 !important;
            margin-bottom: 1rem !important;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
            -webkit-background-clip: text !important;
            -webkit-text-fill-color: transparent !important;
            background-clip: text !important;
        }
        
        .login-input {
            width: 100% !important;
            margin-bottom: 1rem !important;
            padding: 0.75rem !important;
            border: 2px solid #e5e7eb !important;
            border-radius: 8px !important;
            font-size: 1rem !important;
        }
        
        .login-input:focus {
            border-color: #667eea !important;
            outline: none !important;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1) !important;
        }
        
        .login-button {
            width: 100% !important;
            padding: 0.875rem !important;
            font-size: 1.1rem !important;
            font-weight: 600 !important;
            border-radius: 8px !important;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
            border: none !important;
            color: white !important;
            cursor: pointer !important;
            transition: transform 0.2s ease !important;
        }
        
        .login-button:hover {
            transform: translateY(-1px) !important;
        }
        
        /* Main Interface */
        .query-box { 
            font-size: 16px !important;
            border-radius: 12px !important;
            border: 2px solid #e5e7eb !important;
            padding: 1rem !important;
        }
        
        .query-box:focus {
            border-color: #667eea !important;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1) !important;
        }
        
        /* Large Chat Response Area */
        .chat-response {
            background: #f8fafc !important;
            border: 2px solid #e2e8f0 !important;
            border-radius: 12px !important;
            padding: 1.5rem !important;
            min-height: 350px !important;
            max-height: 450px !important;
            overflow-y: auto !important;
            font-size: 1rem !important;
            line-height: 1.6 !important;
            margin-bottom: 2rem !important;
        }
        
        /* Mode Selector */
        .mode-selector {
            margin: 1rem 0 !important;
            border: 2px solid #10b981 !important;
            border-radius: 8px !important;
            padding: 1rem !important;
            background: #f0fdf4 !important;
        }
        
        /* File Section - Compact */
        .file-section {
            background: white !important;
            border-radius: 12px !important;
            padding: 1.5rem !important;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1) !important;
            border: 1px solid #e5e7eb !important;
        }
        
        /* Processing Logs - Bottom */
        .log-box {
            font-family: 'SF Mono', 'Monaco', 'Consolas', monospace !important;
            background: #1e293b !important;
            color: #e2e8f0 !important;
            border-radius: 8px !important;
            font-size: 13px !important;
            line-height: 1.4 !important;
            padding: 1rem !important;
            margin-top: 2rem !important;
        }
        
        .header-gradient {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
            -webkit-background-clip: text !important;
            -webkit-text-fill-color: transparent !important;
            background-clip: text !important;
        }
        
        .card {
            background: white !important;
            border-radius: 16px !important;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1) !important;
            border: 1px solid #e5e7eb !important;
            padding: 20px !important;
            margin: 10px 0 !important;
        }
        
        .welcome-message {
            background: linear-gradient(135deg, #10b981 0%, #059669 100%) !important;
            color: white !important;
            padding: 1rem 1.5rem !important;
            border-radius: 12px !important;
            margin-bottom: 1.5rem !important;
            font-weight: 600 !important;
            text-align: center !important;
        }
        """
    ) as app:
        
        # Header (always visible)
        gr.HTML('''
            <div class="main-container">
                <h1 class="header-gradient">🏦 AI Financial Reporting System</h1>
                <p style="font-size: 18px; color: #64748b; margin-top: 10px;">
                    Get quick answers or comprehensive reports from your financial data using natural language.
                </p>
            </div>
        ''')

        # Compact Centered Login
        login_section = gr.Column(visible=True)
        with login_section:
            with gr.Row(elem_classes=["login-wrapper"]):
                with gr.Column(elem_classes=["login-card"]):
                    gr.HTML('<div class="login-title">🔐 Sign In</div>')
                    username = gr.Textbox(
                        label="",
                        placeholder="Username",
                        elem_classes=["login-input"]
                    )
                    password = gr.Textbox(
                        label="",
                        placeholder="Password",
                        type="password",
                        elem_classes=["login-input"]
                    )
                    login_btn = gr.Button(
                        "Sign In",
                        variant="primary",
                        elem_classes=["login-button"]
                    )
                    login_status = gr.Textbox(
                        label="",
                        interactive=False,
                        visible=False
                    )

        # Main app container (hidden until login)
        main_container = gr.Column(visible=False)

        with main_container:
            # Welcome message
            welcome_msg = gr.HTML("", elem_classes=["welcome-message"])
            
            # Main content area
            with gr.Row():
                # Left side - Query input and response
                with gr.Column(scale=3):
                    with gr.Column(elem_classes=["card"]):
                        gr.HTML('<h3 style="margin-bottom: 1rem; color: #1f2937;">💬 Ask Your Financial Question</h3>')
                        
                        question_input = gr.Textbox(
                            label="",
                            placeholder="e.g., How many emergency orders do we have? OR Generate comprehensive quarterly analysis",
                            lines=3,
                            elem_classes=["query-box"]
                        )
                        
                        # Mode selector (simplified)
                        mode_selector = gr.Radio(
                            choices=[
                                ("🤖 Auto (Smart Detection)", "auto"),
                                ("💬 Chat (Quick Answer)", "chat"), 
                                ("📊 Report (Full Analysis)", "report")
                            ],
                            value="auto",
                            label="Processing Mode",
                            elem_classes=["mode-selector"]
                        )
                        
                        submit_btn = gr.Button(
                            "🚀 Process Query",
                            variant="primary",
                            size="lg"
                        )
                    
                    # Large Chat Response Area
                    chat_output = gr.Markdown(
                        "*Ask a question above to get started...*",
                        elem_classes=["chat-response"]
                    )
                
                # Right side - Compact file management
                with gr.Column(scale=1):
                    with gr.Column(elem_classes=["file-section"]):
                        gr.HTML('<h4 style="margin-bottom: 1rem; color: #1f2937;">📁 Report Files</h4>')
                        
                        reports_dropdown = gr.Dropdown(
                            label="Available Reports",
                            choices=get_reports_choices(),
                            value=None,
                            interactive=True
                        )
                        
                        with gr.Row():
                            download_btn = gr.Button(
                                "⬇️ Download",
                                variant="secondary",
                                size="sm"
                            )
                            refresh_btn = gr.Button(
                                "🔄 Refresh",
                                variant="secondary",
                                size="sm"
                            )

            # Processing Logs at Bottom
            logs_output = gr.Textbox(
                label="📊 Processing Logs",
                value="Ready to process your queries...",
                lines=12,
                interactive=False,
                elem_classes=["log-box"],
                show_copy_button=True
            )

        # Hidden components
        download_url_box = gr.Textbox(visible=False)

        # Event Handlers
        def handle_login(u, p):
            success, message = authenticate_user(u, p)
            if success:
                welcome_html = f'<div class="welcome-message">✅ Welcome back, {u}! 👋</div>'
                return (
                    gr.update(visible=False),  # Hide login
                    gr.update(visible=True),   # Show main app
                    welcome_html,              # Show welcome message
                    "",                        # Clear login status
                    refresh_reports_dropdown() # Refresh dropdown
                )
            else:
                return (
                    gr.update(visible=True),   # Keep login visible
                    gr.update(visible=False),  # Keep main app hidden
                    "",                        # No welcome message
                    message,                   # Show error
                    gr.update()                # No dropdown update
                )

        login_btn.click(
            fn=handle_login,
            inputs=[username, password],
            outputs=[login_section, main_container, welcome_msg, login_status, reports_dropdown]
        )

        # Query processing with dual mode support
        submit_btn.click(
            fn=process_query_with_streaming,
            inputs=[question_input, mode_selector],
            outputs=[chat_output, logs_output]
        ).then(
            fn=refresh_reports_dropdown,
            outputs=[reports_dropdown]
        )
        
        question_input.submit(
            fn=process_query_with_streaming,
            inputs=[question_input, mode_selector],
            outputs=[chat_output, logs_output]
        ).then(
            fn=refresh_reports_dropdown,
            outputs=[reports_dropdown]
        )

        # File management
        refresh_btn.click(
            fn=refresh_reports_dropdown,
            outputs=[reports_dropdown]
        )

        download_btn.click(
            fn=download_selected_file,
            inputs=[reports_dropdown],
            outputs=[download_url_box]
        )

        # Download trigger
        download_url_box.change(
            fn=None,
            inputs=[download_url_box],
            outputs=[],
            js="""
            (url) => {
                if(!url) return '';
                let a = document.createElement('a');
                a.href = window.location.origin + url;
                a.style.display = 'none';
                try { 
                    const parts = decodeURIComponent(url).split('/'); 
                    a.download = parts[parts.length-1]; 
                } catch(e) { 
                    a.removeAttribute('download'); 
                }
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                return '';
            }
            """
        )
    
    return app

def main():
    """Launch the Gradio application."""
    app = create_interface()
    
    print("🚀 Starting AI Financial Reporting System...")
    print("📊 Access the web interface at: http://localhost:7800")
    print("🔐 Default credentials: admin / admin")
    print("💬 Chat Mode: Quick answers without files")
    print("📊 Report Mode: Comprehensive reports with PDF/Markdown files")
    print("🤖 Auto Mode: Automatic classification based on query content")
    
    reports_dir = os.path.join(project_root, 'sourcewall', 'reports')
    
    # Add custom routes for file handling
    @app.app.post("/open_file")
    async def open_file_endpoint(request):
        import json
        body = await request.body()
        data = json.loads(body)
        file_path = data.get('file_path')
        if file_path and os.path.exists(file_path):
            open_file_system(file_path)
            return {"status": "success"}
        return {"status": "error"}

    @app.app.get("/download")
    async def download_file_endpoint(request):
        from fastapi.responses import FileResponse
        import urllib.parse

        q = request.query_params.get('file')
        if not q:
            return {"status": "error", "message": "missing file parameter"}

        filename = urllib.parse.unquote(q)
        file_path = resolve_report_path(filename)
        if not file_path or not os.path.exists(file_path):
            return {"status": "error", "message": "file not found"}

        return FileResponse(path=file_path, filename=os.path.basename(file_path), media_type='application/pdf')

    @app.app.get("/get_download_url")
    async def get_download_url(request):
        import urllib.parse
        q = request.query_params.get('file')
        if not q:
            return {"error": "missing file parameter"}
        filename = urllib.parse.unquote(q)
        file_path = resolve_report_path(filename)
        if not file_path or not os.path.exists(file_path):
            return {"error": "file not found"}
        encoded = urllib.parse.quote(file_path, safe='')
        return {"url": f"/gradio_api/file={encoded}"}
    
    app.launch(
        server_name="0.0.0.0",
        server_port=7800,
        share=False,
        show_error=True,
        quiet=False,
        allowed_paths=[reports_dir]
    )

if __name__ == "__main__":
    main()
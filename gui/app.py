"""PsyToolkit Assistant -- Tkinter GUI.

Layout:
  ┌─────────────────────────────────────────────┐
  │  Instruction text box                       │
  ├─────────────────────────────────────────────┤
  │  Button bar                                 │
  ├──────────────────────┬──────────────────────┤
  │  Script input/output │  Diagnostic panel    │
  │  (code editor)       │  (structured results)│
  ├──────────────────────┴──────────────────────┤
  │  Status bar                                 │
  └─────────────────────────────────────────────┘
"""

import logging
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from llm.client import LLMClient
from retrieval.loader import load_reference_folder
from retrieval.search import ReferenceIndex
from services import pipeline
from schemas.results import (
    GenerateScriptResult,
    FixScriptResult,
    DebugScriptResult,
    ExplainScriptResult,
    ValidateScriptResult,
)

logger = logging.getLogger(__name__)


class PsyToolkitApp:
    """Main application window."""

    def __init__(self, api_key: str = "", model: str = "") -> None:
        from llm.client import DEFAULT_MODEL

        self._api_key = api_key
        self._model = model or DEFAULT_MODEL
        self._client = LLMClient(api_key=api_key, model=self._model)
        self._index = ReferenceIndex()
        self._ref_folder: str = ""

        self._root = tk.Tk()
        self._root.title("PsyToolkit Assistant")
        self._root.geometry("1280x820")
        self._root.minsize(900, 600)

        self._build_ui()
        self._update_status()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        root = self._root

        # -- Menu bar --
        menubar = tk.Menu(root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Load Reference Folder...", command=self._load_reference_folder)
        file_menu.add_command(label="Load Script...", command=self._load_script)
        file_menu.add_command(label="Save Output...", command=self._save_output)
        file_menu.add_separator()
        file_menu.add_command(label="Quit", command=root.quit)
        menubar.add_cascade(label="File", menu=file_menu)
        root.config(menu=menubar)

        # -- Top: instruction area --
        instr_frame = ttk.LabelFrame(root, text="Instruction / Description", padding=4)
        instr_frame.pack(fill=tk.X, padx=6, pady=(6, 2))

        self._instr_text = scrolledtext.ScrolledText(instr_frame, height=4, wrap=tk.WORD, font=("Menlo", 12))
        self._instr_text.pack(fill=tk.X)

        # -- Button bar --
        btn_frame = ttk.Frame(root, padding=4)
        btn_frame.pack(fill=tk.X, padx=6)

        buttons = [
            ("Generate", self._on_generate),
            ("Fix", self._on_fix),
            ("Debug", self._on_debug),
            ("Explain", self._on_explain),
            ("Validate", self._on_validate),
        ]
        for label, cmd in buttons:
            ttk.Button(btn_frame, text=label, command=cmd).pack(side=tk.LEFT, padx=2)

        ttk.Separator(btn_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=6)
        ttk.Button(btn_frame, text="Load Reference Folder", command=self._load_reference_folder).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Load Script", command=self._load_script).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Save Output", command=self._save_output).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Copy Code", command=self._copy_code).pack(side=tk.LEFT, padx=2)

        # -- Middle paned: code + diagnostics --
        paned = ttk.PanedWindow(root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=6, pady=4)

        # Left: code editor
        code_frame = ttk.LabelFrame(paned, text="PsyToolkit Script", padding=4)
        self._code_text = scrolledtext.ScrolledText(code_frame, wrap=tk.NONE, font=("Menlo", 11))
        self._code_text.pack(fill=tk.BOTH, expand=True)
        paned.add(code_frame, weight=3)

        # Right: diagnostics
        diag_frame = ttk.LabelFrame(paned, text="Diagnostics", padding=4)
        self._diag_notebook = ttk.Notebook(diag_frame)
        self._diag_notebook.pack(fill=tk.BOTH, expand=True)

        # Tab: Summary
        self._summary_text = scrolledtext.ScrolledText(self._diag_notebook, wrap=tk.WORD, font=("Menlo", 11), state=tk.DISABLED)
        self._diag_notebook.add(self._summary_text, text="Summary")

        # Tab: Details
        self._details_text = scrolledtext.ScrolledText(self._diag_notebook, wrap=tk.WORD, font=("Menlo", 11), state=tk.DISABLED)
        self._diag_notebook.add(self._details_text, text="Details")

        # Tab: References
        self._refs_text = scrolledtext.ScrolledText(self._diag_notebook, wrap=tk.WORD, font=("Menlo", 11), state=tk.DISABLED)
        self._diag_notebook.add(self._refs_text, text="References")

        # Tab: Warnings
        self._warnings_text = scrolledtext.ScrolledText(self._diag_notebook, wrap=tk.WORD, font=("Menlo", 11), state=tk.DISABLED)
        self._diag_notebook.add(self._warnings_text, text="Warnings")

        paned.add(diag_frame, weight=2)

        # -- Status bar --
        status_frame = ttk.Frame(root)
        status_frame.pack(fill=tk.X, padx=6, pady=(0, 4))

        self._status_var = tk.StringVar(value="Ready")
        ttk.Label(status_frame, textvariable=self._status_var, anchor=tk.W).pack(side=tk.LEFT, fill=tk.X, expand=True)

        self._model_var = tk.StringVar()
        ttk.Label(status_frame, textvariable=self._model_var, anchor=tk.E).pack(side=tk.RIGHT)

    # ------------------------------------------------------------------
    # Status helpers
    # ------------------------------------------------------------------

    def _update_status(self) -> None:
        mode = "DEMO" if self._client.is_demo else "CONNECTED"
        refs = f"refs: {self._index.chunk_count} chunks" if self._index.is_loaded else "refs: not loaded"
        self._model_var.set(f"Model: {self._client.model_name}  |  {mode}  |  {refs}")

    def _set_status(self, msg: str) -> None:
        self._status_var.set(msg)
        self._root.update_idletasks()

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        for child in self._root.winfo_children():
            self._set_widget_state(child, state)
        if busy:
            self._set_status("Working...")
        else:
            self._set_status("Ready")

    @staticmethod
    def _set_widget_state(widget: tk.Widget, state: str) -> None:
        try:
            widget.configure(state=state)  # type: ignore[arg-type]
        except tk.TclError:
            pass
        for child in widget.winfo_children():
            PsyToolkitApp._set_widget_state(child, state)

    # ------------------------------------------------------------------
    # File operations
    # ------------------------------------------------------------------

    def _load_reference_folder(self) -> None:
        folder = filedialog.askdirectory(title="Select PsyToolkit Reference Folder")
        if not folder:
            return
        self._ref_folder = folder
        self._set_status(f"Loading references from {folder}...")
        chunks = load_reference_folder(folder)
        if not chunks:
            messagebox.showwarning("No References", f"No .txt files found in {folder}")
            self._set_status("Ready")
            return
        self._index.build(chunks)
        self._set_status(f"Loaded {len(chunks)} reference chunks from {folder}")
        self._update_status()

    def _load_script(self) -> None:
        path = filedialog.askopenfilename(
            title="Open PsyToolkit Script",
            filetypes=[("Text files", "*.txt"), ("PsyToolkit scripts", "*.psy"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                content = f.read()
        except OSError as e:
            messagebox.showerror("Error", f"Could not read file: {e}")
            return
        self._code_text.delete("1.0", tk.END)
        self._code_text.insert("1.0", content)
        self._set_status(f"Loaded script: {os.path.basename(path)}")

    def _save_output(self) -> None:
        content = self._code_text.get("1.0", tk.END).strip()
        if not content:
            messagebox.showinfo("Nothing to save", "The script area is empty.")
            return
        path = filedialog.asksaveasfilename(
            title="Save Script",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self._set_status(f"Saved to {os.path.basename(path)}")
        except OSError as e:
            messagebox.showerror("Error", f"Could not save file: {e}")

    def _copy_code(self) -> None:
        content = self._code_text.get("1.0", tk.END).strip()
        if content:
            self._root.clipboard_clear()
            self._root.clipboard_append(content)
            self._set_status("Code copied to clipboard")

    # ------------------------------------------------------------------
    # Getters
    # ------------------------------------------------------------------

    def _get_instruction(self) -> str:
        return self._instr_text.get("1.0", tk.END).strip()

    def _get_script(self) -> str:
        return self._code_text.get("1.0", tk.END).strip()

    # ------------------------------------------------------------------
    # Display results
    # ------------------------------------------------------------------

    def _display_result(self, result) -> None:  # noqa: ANN001
        """Populate the diagnostic panels from a structured result."""

        # Extract the script field (varies by result type).
        script_field = None
        for attr in ("script", "fixed_script", "minimally_corrected_script"):
            val = getattr(result, attr, None)
            if val and val.strip():
                script_field = val
                break

        if script_field:
            self._code_text.delete("1.0", tk.END)
            self._code_text.insert("1.0", script_field)

        # Summary tab
        summary = getattr(result, "summary", "")
        self._write_diag(self._summary_text, summary)

        # Details tab -- collect list fields.
        details_parts: list[str] = []
        list_field_labels = {
            "assumptions": "Assumptions",
            "detected_problems": "Detected Problems",
            "changes_made": "Changes Made",
            "unresolved_issues": "Unresolved Issues",
            "syntax_errors": "Syntax Errors",
            "logic_issues": "Logic Issues",
            "risky_sections": "Risky Sections",
            "suggested_fixes": "Suggested Fixes",
            "explanation_steps": "Explanation",
            "important_constructs": "Important Constructs",
            "possible_mistakes": "Possible Mistakes",
            "violations": "Violations",
            "suspicious_patterns": "Suspicious Patterns",
            "recommendations": "Recommendations",
        }
        for attr_name, label in list_field_labels.items():
            items = getattr(result, attr_name, None)
            if items:
                details_parts.append(f"── {label} ──")
                for i, item in enumerate(items, 1):
                    details_parts.append(f"  {i}. {item}")
                details_parts.append("")

        # Boolean fields
        if hasattr(result, "valid_likely"):
            verdict = "LIKELY VALID" if result.valid_likely else "LIKELY INVALID"
            details_parts.insert(0, f"Validation verdict: {verdict}\n")

        if hasattr(result, "task_type"):
            details_parts.insert(0, f"Task type: {result.task_type}\n")

        self._write_diag(self._details_text, "\n".join(details_parts))

        # References tab
        refs = getattr(result, "references_used", [])
        self._write_diag(self._refs_text, "\n".join(f"• {r}" for r in refs) if refs else "(none)")

        # Warnings tab
        warnings = getattr(result, "warnings", [])
        unresolved = getattr(result, "unresolved_issues", [])
        all_warnings = warnings + unresolved
        self._write_diag(
            self._warnings_text,
            "\n".join(f"⚠ {w}" for w in all_warnings) if all_warnings else "No warnings.",
        )

        self._diag_notebook.select(1)  # Show Details tab.

    @staticmethod
    def _write_diag(widget: scrolledtext.ScrolledText, text: str) -> None:
        widget.configure(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.insert("1.0", text)
        widget.configure(state=tk.DISABLED)

    # ------------------------------------------------------------------
    # Action handlers (run LLM calls on a background thread)
    # ------------------------------------------------------------------

    def _run_action(self, action_name: str, action_fn, needs_script: bool = True) -> None:
        instruction = self._get_instruction()
        script = self._get_script()

        if needs_script and not script.strip():
            messagebox.showinfo("No Script", f"Paste or load a PsyToolkit script before using {action_name}.")
            return

        if not instruction.strip() and action_name == "Generate":
            messagebox.showinfo("No Instruction", "Enter an experiment description in the instruction box.")
            return

        if not self._index.is_loaded:
            proceed = messagebox.askyesno(
                "References Not Loaded",
                "No reference folder has been loaded. Results will not be grounded in PsyToolkit docs.\n\nContinue anyway?",
            )
            if not proceed:
                return

        self._set_busy(True)

        def worker():
            try:
                result = action_fn(
                    self._client, self._index, instruction or "(no instruction)", script,
                )
                self._root.after(0, lambda: self._on_action_done(result))
            except Exception as e:
                logger.exception("Action %s failed", action_name)
                self._root.after(0, lambda: self._on_action_error(action_name, e))

        threading.Thread(target=worker, daemon=True).start()

    def _on_action_done(self, result) -> None:
        self._set_busy(False)
        self._display_result(result)
        self._set_status("Done")

    def _on_action_error(self, action_name: str, error: Exception) -> None:
        self._set_busy(False)
        self._set_status(f"Error: {error}")
        messagebox.showerror(f"{action_name} Error", f"An error occurred:\n\n{error}")

    # -- Button callbacks --

    def _on_generate(self) -> None:
        self._run_action("Generate", pipeline.generate, needs_script=False)

    def _on_fix(self) -> None:
        self._run_action("Fix", pipeline.fix)

    def _on_debug(self) -> None:
        self._run_action("Debug", pipeline.debug)

    def _on_explain(self) -> None:
        self._run_action("Explain", pipeline.explain)

    def _on_validate(self) -> None:
        self._run_action("Validate", pipeline.validate)

    # ------------------------------------------------------------------
    # Run
    # ------------------------------------------------------------------

    def prompt_reference_folder(self) -> None:
        """Called on startup to let user choose the reference folder."""
        default = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reference")
        if os.path.isdir(default):
            self._set_status(f"Auto-loading references from {default}...")
            self._root.update_idletasks()
            chunks = load_reference_folder(default)
            if chunks:
                self._index.build(chunks)
                self._ref_folder = default
                self._set_status(f"Loaded {len(chunks)} reference chunks")
                self._update_status()
                return

        # Fallback: ask user.
        answer = messagebox.askyesno(
            "Load References",
            "Would you like to select the PsyToolkit reference folder now?\n\n"
            "This folder should contain documentation, sample scripts, and known errors.",
        )
        if answer:
            self._load_reference_folder()

    def run(self) -> None:
        self._root.mainloop()

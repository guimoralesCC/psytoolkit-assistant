# PsyToolkit Assistant

A desktop GUI application that helps users **generate, fix, debug, validate, and explain** PsyToolkit experiment scripts. It uses local PsyToolkit reference documents as its primary source of truth, OpenRouter as the model gateway, and LangChain for orchestration with structured outputs.

## Features

- **Generate** PsyToolkit scripts from natural-language experiment descriptions
- **Fix** broken scripts with minimal, targeted corrections
- **Debug** scripts by separating syntax, logic, and runtime issues
- **Explain** scripts block-by-block in beginner-friendly language
- **Validate** scripts against PsyToolkit conventions from the reference docs
- Structured diagnostic panel showing problems, warnings, references, and confidence
- Local TF-IDF retrieval over your reference docs — no cloud vector DB needed
- Demo/mock mode when no API key is present

## Project Structure

```
psytoolkit_lang/
├── main.py                  # Entry point
├── gui/
│   └── app.py               # Tkinter GUI
├── llm/
│   └── client.py            # OpenRouter + LangChain client
├── schemas/
│   └── results.py           # Pydantic structured output models
├── retrieval/
│   ├── loader.py            # Document loading and chunking
│   └── search.py            # TF-IDF search index
├── services/
│   ├── prompts.py           # System/user prompt templates
│   └── pipeline.py          # Generate/fix/debug/explain/validate pipelines
├── utils/
│   └── helpers.py           # File I/O helpers
├── reference/               # Your local PsyToolkit reference docs
│   ├── docs/
│   ├── errors/
│   └── samples/
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API key

Copy `.env.example` to `.env` and add your OpenRouter API key:

```bash
cp .env.example .env
# Edit .env and set OPENROUTER_API_KEY=sk-or-v1-...
```

If you skip this step, the app runs in **demo mode** with mock responses.

### 3. Prepare reference folder

Place your PsyToolkit reference materials in the `reference/` folder:
- `reference/docs/` — PsyToolkit documentation (`.txt` files)
- `reference/errors/` — Known error IDs and descriptions
- `reference/samples/` — Example PsyToolkit scripts

### 4. Run

```bash
python main.py
```

On startup, the app auto-loads the `reference/` folder if found, or prompts you to select one.

## Example Workflow: Generate a Stroop Task

1. Launch the app: `python main.py`
2. In the **Instruction** box, type:

   > Create a basic Stroop task with 3 conditions (congruent, incongruent, neutral). Use colors red, green, and blue. The participant should press keys 1, 2, 3 corresponding to the ink color. Show feedback after each trial. Run 30 trials per block, 2 blocks.

3. Click **Generate**
4. The app retrieves relevant PsyToolkit syntax from your reference docs, sends the request to the model, and returns:
   - A complete PsyToolkit script in the code panel
   - Assumptions and warnings in the diagnostic panel
   - Which reference files were consulted

5. If you want to tweak the result, edit the script and click **Validate** to check it against PsyToolkit conventions.

## Example Workflow: Debug an Existing Script

1. Click **Load Script** and open your `.txt` PsyToolkit file
2. Optionally add notes in the Instruction box (e.g., "The readkey line throws an error")
3. Click **Debug**
4. Review the diagnostic panel:
   - **Summary** tab: overview of findings
   - **Details** tab: syntax errors, logic issues, risky sections, and suggested fixes
   - **References** tab: which docs were consulted
   - **Warnings** tab: unresolved issues

## Configuration

| Environment Variable   | Default                      | Description                        |
|------------------------|------------------------------|------------------------------------|
| `OPENROUTER_API_KEY`   | *(none — demo mode)*         | Your OpenRouter API key            |
| `PSYTOOLKIT_MODEL`     | `anthropic/claude-sonnet-4`  | Model ID to use via OpenRouter     |

## Model Swapping

Change the model in one place by setting `PSYTOOLKIT_MODEL` in your `.env`:

```bash
PSYTOOLKIT_MODEL=google/gemini-2.5-pro
```

Any model available on OpenRouter that supports structured outputs will work.

## Demo Mode

If no API key is set, the app runs with mock responses so you can explore the UI and workflow without incurring API costs.

## Requirements

- Python 3.10+
- Tkinter (included with most Python installations)
  - **macOS (Homebrew):** if you get `No module named '_tkinter'`, install `python-tk` for your Python version:
    ```bash
    brew install python-tk@3.14   # match your Python version
    ```
- See `requirements.txt` for pip dependencies
- Recommended: use a virtual environment:
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

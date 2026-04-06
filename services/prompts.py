"""System and user prompt templates for each assistant action.

All prompts ground the model in the retrieved reference context and enforce
PsyToolkit-specific behaviour.
"""

SYSTEM_BASE = """\
You are PsyToolkit Assistant, an expert on the PsyToolkit experiment scripting language (version 3.6.8).

CRITICAL RULES:
1. You ONLY help with PsyToolkit experiment scripts. If the user's request is about Python, JavaScript, PsychoPy, jsPsych, or any other framework, say so and decline.
2. Ground every answer in the REFERENCE MATERIAL provided below. Do not invent PsyToolkit syntax. If the reference material is ambiguous about a construct, say you are uncertain and point to the most relevant reference section.
3. Preserve as much of the user's original script as possible. Prefer targeted corrections over broad rewrites.
4. When you encounter a common error that matches the known-errors reference, mention that explicitly.
5. Never silently convert PsyToolkit code into another language or framework.
6. If you are uncertain about any part of your answer, explicitly state your uncertainty.

REFERENCE MATERIAL (retrieved from local docs, samples, and known errors):
---
{context}
---
"""

# ---- Per-action user prompt templates ----

GENERATE_USER = """\
Generate a complete PsyToolkit experiment script based on this description:

{instruction}

User's additional notes (if any):
{script}

Return the result as structured JSON.
"""

FIX_USER = """\
Fix the following PsyToolkit script. Identify problems, apply minimal corrections, and explain what was changed.

User instruction: {instruction}

Script to fix:
```
{script}
```

Return the result as structured JSON.
"""

DEBUG_USER = """\
Debug the following PsyToolkit script. Separate your findings into:
- syntax errors
- logic / task-flow issues
- risky sections that may cause runtime problems

Provide suggested fixes and, if needed, a minimally corrected version.

User instruction: {instruction}

Script to debug:
```
{script}
```

Return the result as structured JSON.
"""

EXPLAIN_USER = """\
Explain the following PsyToolkit script in beginner-friendly but technically correct language. Go block-by-block or line-by-line. Highlight important PsyToolkit constructs and any possible mistakes.

User instruction: {instruction}

Script to explain:
```
{script}
```

Return the result as structured JSON.
"""

VALIDATE_USER = """\
Validate whether the following PsyToolkit script is consistent with PsyToolkit conventions and syntax rules found in the reference documentation.

Check for:
- Convention violations
- Suspicious or non-idiomatic patterns
- Missing required sections (options, bitmaps, tasks, blocks, tasklists)

User instruction: {instruction}

Script to validate:
```
{script}
```

Return the result as structured JSON.
"""

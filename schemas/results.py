"""Pydantic models for structured LLM outputs.

Each model corresponds to one assistant action (generate, fix, debug, explain,
validate).  OpenRouter returns JSON that LangChain parses into these types.
"""

from pydantic import BaseModel, Field


class GenerateScriptResult(BaseModel):
    """Result of generating a PsyToolkit script from a natural-language description."""

    task_type: str = Field(
        description="Type of PsyToolkit experiment generated (e.g. 'reaction time', 'Stroop', 'visual search')."
    )
    summary: str = Field(
        description="Brief summary of what the generated script does."
    )
    script: str = Field(
        description="The complete PsyToolkit experiment script."
    )
    assumptions: list[str] = Field(
        default_factory=list,
        description="Assumptions made when generating the script (e.g. default timing, key mappings).",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Warnings about potential issues or ambiguities.",
    )
    references_used: list[str] = Field(
        default_factory=list,
        description="Reference filenames or sections consulted.",
    )


class FixScriptResult(BaseModel):
    """Result of fixing a broken PsyToolkit script."""

    summary: str = Field(
        description="Brief summary of the fix."
    )
    fixed_script: str = Field(
        description="The corrected PsyToolkit script."
    )
    detected_problems: list[str] = Field(
        default_factory=list,
        description="Problems found in the original script.",
    )
    changes_made: list[str] = Field(
        default_factory=list,
        description="Specific changes applied to fix the script.",
    )
    unresolved_issues: list[str] = Field(
        default_factory=list,
        description="Issues that could not be resolved automatically.",
    )
    references_used: list[str] = Field(
        default_factory=list,
        description="Reference filenames or sections consulted.",
    )


class DebugScriptResult(BaseModel):
    """Result of debugging a PsyToolkit script."""

    summary: str = Field(
        description="Brief summary of the debugging analysis."
    )
    syntax_errors: list[str] = Field(
        default_factory=list,
        description="Syntax-level errors found.",
    )
    logic_issues: list[str] = Field(
        default_factory=list,
        description="Logic or task-flow issues found.",
    )
    risky_sections: list[str] = Field(
        default_factory=list,
        description="Sections that may cause runtime problems.",
    )
    suggested_fixes: list[str] = Field(
        default_factory=list,
        description="Suggested fixes for the identified issues.",
    )
    minimally_corrected_script: str = Field(
        default="",
        description="Script with minimal corrections applied (empty if none needed).",
    )
    references_used: list[str] = Field(
        default_factory=list,
        description="Reference filenames or sections consulted.",
    )


class ExplainScriptResult(BaseModel):
    """Result of explaining a PsyToolkit script."""

    summary: str = Field(
        description="High-level summary of the script's purpose."
    )
    explanation_steps: list[str] = Field(
        default_factory=list,
        description="Line-by-line or block-by-block explanation.",
    )
    important_constructs: list[str] = Field(
        default_factory=list,
        description="Key PsyToolkit constructs used and what they do.",
    )
    possible_mistakes: list[str] = Field(
        default_factory=list,
        description="Potential mistakes or misunderstandings spotted.",
    )
    references_used: list[str] = Field(
        default_factory=list,
        description="Reference filenames or sections consulted.",
    )


class ValidateScriptResult(BaseModel):
    """Result of validating a PsyToolkit script against reference conventions."""

    summary: str = Field(
        description="Brief validation summary."
    )
    valid_likely: bool = Field(
        description="Whether the script appears valid per PsyToolkit conventions."
    )
    violations: list[str] = Field(
        default_factory=list,
        description="Convention violations found.",
    )
    suspicious_patterns: list[str] = Field(
        default_factory=list,
        description="Patterns that look unusual or non-idiomatic.",
    )
    recommendations: list[str] = Field(
        default_factory=list,
        description="Recommendations for improvement.",
    )
    references_used: list[str] = Field(
        default_factory=list,
        description="Reference filenames or sections consulted.",
    )

"""
Structured Prompt Builder for Term MIBOR RCA Analysis
Creates deterministic, layer-by-layer prompts for LLM
"""
from typing import Dict, List, Any
import json


def _truncate_text(text: str, max_chars: int) -> str:
    if text is None:
        return ""
    value = str(text).strip()
    if len(value) <= max_chars:
        return value
    return value[:max_chars].rstrip() + "..."


def build_structured_prompt(
    benchmark_id: str,
    target_date: str,
    preflight_results: Dict[str, Any],
    recon_results: Dict[str, Any],
    knowledge_hub: Dict[str, Any],
    excel_data: Dict[str, Any],
    db_data: Dict[str, Any],
    validation_results: Dict[str, Any],
    llm_cfg: Dict[str, Any],
    pipeline_cfg: Dict[str, Any] = None,
    knowledge_docs: List[Any] = None,
) -> str:
    """
    Build structured prompt for LLM analysis
    Returns: Formatted prompt string
    """
    guardrails = llm_cfg.get("guardrails", "Focus on data from tools; provide evidence-based root causes.")
    
    prompt_sections = []
    
    # Header
    prompt_sections.append(f"""# Root Cause Analysis: {benchmark_id} - {target_date}

## Your Role
You are the RCA Analysis Agent for FBIL Benchmarks. Your task is to analyze discrepancies between the primary system (Java/Database) and secondary system (Excel Macro) for Term MIBOR computation.

## Guardrails
{guardrails}

## Analysis Framework
Follow this structured approach:
1. Review preflight check status
2. Analyze reconciliation results
3. If discrepancies exist, perform layer-by-layer validation
4. Identify root cause with evidence
5. Provide actionable recommendations

## Deterministic Priority Rules
- If stage-level validation has any FAIL/WARNING, you MUST treat outcome as discrepancy, even if recon diff is 0.
- Use provided tool outputs and benchmark knowledge docs only; do not assume external facts.
- Prefer explicit values (counts, keys, mismatched numbers) over generic summaries.

---
""")
    
    # Section 1: Preflight Check Results
    prompt_sections.append(_format_preflight_section(preflight_results))
    
    # Section 2: Reconciliation Analysis
    prompt_sections.append(_format_recon_section(recon_results, knowledge_hub))
    
    # Section 3: Layer-by-Layer Validation
    # Include whenever validation results are present (e.g., bypass_short_circuit=True)
    has_validation_data = isinstance(validation_results, dict) and len(validation_results) > 0
    if recon_results.get("decision") == "DEEP_ANALYSIS" or has_validation_data:
        prompt_sections.append(_format_validation_sections(validation_results, pipeline_cfg or {}))

    # Section 4: Benchmark Knowledge Context (concise)
    if knowledge_docs:
        prompt_sections.append(_format_knowledge_section(knowledge_docs))

    # Section 5: Frontend PM Context (append at end of PM context block)
    pm_context_section = _format_frontend_pm_context_section(knowledge_hub)
    if pm_context_section:
        prompt_sections.append(pm_context_section)
    
    # Section 6: Task Instructions
    prompt_sections.append(_format_task_instructions(recon_results, validation_results))
    
    return "\n".join(prompt_sections)


def _format_preflight_section(preflight_results: Dict[str, Any]) -> str:
    """Format Phase 1: Preflight Check section"""
    checks = preflight_results.get("checks", {})
    
    lines = ["## Phase 1: Preflight Check Results\n"]
    
    for check_name, check_data in checks.items():
        status_icon = "✅" if check_data["status"] == "PASS" else "❌"
        if check_data.get("can_ignore"):
            status_icon = "⚠️"
        
        lines.append(f"**{check_name}**: {status_icon} {check_data['status']}")
        lines.append(f"  - Reason: {check_data['reason']}")
        if check_data.get("can_ignore"):
            lines.append(f"  - Note: Issue can be ignored (VPN connectivity)")
    
    overall = preflight_results.get("overall_status", "UNKNOWN")
    lines.append(f"\n**Overall Status**: {overall}\n")
    
    return "\n".join(lines)


def _format_recon_section(recon_results: Dict[str, Any], knowledge_hub: Dict[str, Any]) -> str:
    """Format Phase 2: Reconciliation Analysis section"""
    lines = ["## Phase 2: Reconciliation Analysis\n"]
    
    recon_data = knowledge_hub.get("recon_data", [])
    
    if not recon_data:
        lines.append("(No reconciliation data available)")
        return "\n".join(lines)
    
    # Table format
    lines.append("```")
    lines.append("Tenor      | Published | Scrutiny | Diff   | Status")
    lines.append("-----------|-----------|----------|--------|--------")
    
    for row in recon_data:
        tenor = row.get("tenor", "Unknown")
        published = row.get("published_rate", 0)
        scrutiny = row.get("scrutiny_rate", 0)
        diff = row.get("diff", 0)
        status_icon = "✅" if diff == 0 else "❌"
        
        lines.append(f"{tenor:10} | {published:9.4f} | {scrutiny:8.4f} | {diff:6.4f} | {status_icon}")
    
    lines.append("```\n")
    
    # Summary
    discrepancies = recon_results.get("discrepancies", [])
    if discrepancies:
        lines.append(f"**Discrepancies Found**: {len(discrepancies)} tenor(s)")
        for disc in discrepancies:
            lines.append(f"  - **{disc['tenor']}**: Published ({disc['published_rate']}) vs Scrutiny ({disc['scrutiny_rate']}) → Diff: {disc['diff']}")
    else:
        lines.append("**Status**: ✅ All tenors match (diff = 0)")
    
    lines.append(f"\n**Decision**: {recon_results.get('decision', 'UNKNOWN')}\n")
    
    return "\n".join(lines)


def _format_validation_sections(validation_results: Dict[str, Any], pipeline_cfg: Dict[str, Any]) -> str:
    """Format Phase 3: Stage-by-stage validation section"""
    lines = ["## Phase 3: Deep Data Validation\n"]
    stage_cfgs = (pipeline_cfg or {}).get("stages", []) or []

    if stage_cfgs:
        ordered_stage_names = [
            cfg.get("stage_name") or cfg.get("name")
            for cfg in stage_cfgs
            if cfg.get("stage_name") or cfg.get("name")
        ]
    else:
        ordered_stage_names = list(validation_results.keys())

    for stage_name in ordered_stage_names:
        stage_data = validation_results.get(stage_name, {})
        if not stage_data:
            continue

        title = stage_data.get("description") or stage_name
        lines.append(f"### Stage: {title}\n")

        status = stage_data.get("status", "UNKNOWN")
        status_icon = "✅" if status == "PASS" else "❌"
        lines.append(f"**Status**: {status_icon} {status}\n")

        checks = stage_data.get("checks", {})
        for check_name, check_result in checks.items():
            check_status = check_result.get("status", "UNKNOWN")
            check_icon = "✅" if check_status == "PASS" else ("⚠️" if check_status == "WARNING" else "❌")

            lines.append(f"**{check_name}**: {check_icon} {check_status}")

            # Format check details
            for key, value in check_result.items():
                if key not in ["status", "match"]:
                    if isinstance(value, list) and value:
                        lines.append(f"  - {key}: {len(value)} item(s)")
                        for item in value[:3]:  # Show first 3 items
                            lines.append(f"    • {item}")
                        if len(value) > 3:
                            lines.append(f"    ... ({len(value) - 3} more)")
                    elif not isinstance(value, (dict, list)):
                        lines.append(f"  - {key}: {value}")
            
            lines.append("")
        
        lines.append("---\n")
    
    return "\n".join(lines)


def _format_knowledge_section(knowledge_docs: List[Any]) -> str:
    """Format concise benchmark knowledge context for LLM grounding."""
    lines = ["## Phase 4: Benchmark Knowledge Context\n"]

    for idx, doc in enumerate((knowledge_docs or [])[:3], start=1):
        snippet = _truncate_text(str(doc), 1200)
        lines.append(f"**Knowledge {idx}**:")
        lines.append(snippet)
        lines.append("")

    return "\n".join(lines)


def _format_frontend_pm_context_section(knowledge_hub: Dict[str, Any]) -> str:
    """Format optional frontend-provided PM context/instructions."""
    frontend_ctx = (knowledge_hub or {}).get("frontend_pm_context")
    special_instructions = (knowledge_hub or {}).get("frontend_special_instructions")

    if not frontend_ctx and not special_instructions:
        return ""

    lines = ["## Phase 5: Additional PM Context From Frontend\n"]

    if special_instructions:
        lines.append("**Special Instructions**:")
        lines.append(str(special_instructions))
        lines.append("")

    if frontend_ctx:
        lines.append("**Frontend PM Context (JSON)**:")
        try:
            lines.append("```")
            lines.append(json.dumps(frontend_ctx, indent=2, default=str))
            lines.append("```")
        except Exception:
            lines.append(str(frontend_ctx))

    lines.append("")
    lines.append("## Frontend Instruction Priority Rules")
    lines.append("1. Treat frontend instructions as HIGH priority for response language, tone, structure, and formatting.")
    lines.append("2. Do NOT modify or reinterpret tool evidence, validation outcomes, recon results, or RCA decisions.")
    lines.append("3. If a frontend instruction conflicts with evidence or deterministic rules, keep evidence-based conclusion and note the conflict briefly.")
    lines.append("4. Frontend instructions may customize presentation only; they must not change factual findings.")
    return "\n".join(lines)


def _has_stage_failures(validation_results: Dict[str, Any]) -> bool:
    if not isinstance(validation_results, dict):
        return False
    for _, stage_data in validation_results.items():
        if not isinstance(stage_data, dict):
            continue
        if stage_data.get("status") in ("FAIL", "WARNING", "ERROR"):
            return True
        checks = stage_data.get("checks", {})
        if isinstance(checks, dict):
            for _, check_data in checks.items():
                if isinstance(check_data, dict) and check_data.get("status") in ("FAIL", "WARNING", "ERROR"):
                    return True
    return False


def _format_task_instructions(recon_results: Dict[str, Any], validation_results: Dict[str, Any]) -> str:
    """Format Task Instructions based on recon + actual validation outcomes"""
    decision = recon_results.get("decision", "UNKNOWN")
    validation_has_failures = _has_stage_failures(validation_results)
    has_validation_data = isinstance(validation_results, dict) and len(validation_results) > 0

    if validation_has_failures:
        return """## Your Task

Even if reconciliation diff appears zero, stage-level validation has failures/warnings. You MUST treat this as a data inconsistency RCA case.

**Required Output**:
Provide a structured analysis with:

1. **Root Cause Identification**
   - Which stage(s) failed or warned
   - Exact fields/keys with mismatches

2. **Evidence**
   - Cite specific counts, mismatched values, and missing keys from validation results
   - Reference affected stage names and checks

3. **Impact Analysis**
   - Explain whether issue is source-data mismatch, transformation mismatch, or DB logic mismatch
   - Clarify why recon may still show diff=0 while stage comparisons fail

4. **Recommendation**
   - Specific next checks (sheet ranges, DB query filters, run_id selection, rounding tolerance)
   - Urgency level (Critical/High/Medium/Low)

Do NOT output "ALL OK" if any stage validation failed/warned.
"""

    if has_validation_data and decision == "SHORT_CIRCUIT":
        return """## Your Task

Reconciliation is zero-diff, but deep validation data is available (bypass path). Analyze validation evidence and confirm whether results are truly consistent.

**Required Output**:
- If all stages pass: concise ALL OK summary with proof points
- If any mismatch exists: RCA format with stage-wise evidence and impact
"""
    
    if decision == "SHORT_CIRCUIT":
        return """## Your Task

Based on the reconciliation results, all tenors show **diff = 0** (published rate matches scrutiny rate).

**Required Output**:
Provide a concise summary confirming:
1. All validations passed
2. System operating normally
3. No action required

Format your response as:
```
STATUS: ✅ ALL OK
SUMMARY: [Brief confirmation]
```
"""
    
    elif decision == "DEEP_ANALYSIS":
        return """## Your Task

Discrepancies detected in reconciliation. Perform layer-by-layer root cause analysis.

**Required Output**:
Provide a structured analysis with:

1. **Root Cause Identification**
   - Which layer has the mismatch? (Layer 1/2/3/4)
   - What is the specific issue? (Missing data, calculation error, outlier logic failure, rounding issue, etc.)

2. **Evidence**
   - Cite specific data points from validation results
   - Show the exact difference (e.g., "Excel has 12 records, DB has 11")
   - Identify which tenor(s) affected

3. **Impact Analysis**
   - How does this layer's issue propagate to final output?
   - Does it explain the published vs scrutiny difference?

4. **Recommendation**
   - Action items for manual review
   - Which tables/files to verify
   - Urgency level (Critical/High/Medium/Low)

Format your response clearly with headers and bullet points.
"""
    
    else:
        return """## Your Task

Unable to determine analysis path. Review all available data and provide assessment.
"""


def build_summary_prompt(analysis_result: str, target_date: str) -> str:
    """
    Build prompt for generating email-ready summary
    Returns: Prompt for summary generation
    """
    return f"""# Generate Executive Summary

Based on the detailed RCA analysis below, create a concise executive summary for stakeholders.

## Detailed Analysis:
{analysis_result}

## Requirements:
- Maximum 5-7 sentences
- Use clear status indicators (✅ ❌ ⚠️)
- Highlight critical issues only
- Include date: {target_date}
- Avoid technical jargon
- Provide actionable next steps if issues found

Format as:
```
Term MIBOR RCA - {target_date}
[Status Line]
[Summary of findings]
[Action items if needed]
```
"""

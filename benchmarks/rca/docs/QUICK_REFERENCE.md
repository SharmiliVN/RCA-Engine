# RCA Quick Reference Card

## 📋 What Changed in 30 Seconds

**Old Way**: LLM analyzes everything, every time  
**New Way**: Programmatic checks first, LLM only when needed

**Result**: 50% token savings, more accurate, faster

---

## 🔄 New Workflow (5 Phases)

1. **Preflight** → Check tools ran successfully
2. **Recon** → Compare published vs scrutiny rates
3. **Deep Validation** → Stage-by-stage dataset comparison if mismatch found
4. **LLM Analysis** → Structured reasoning on failures
5. **Report** → Email with actionable insights

---

## 🎯 Key Decision Points

### Phase 2 Decision:
- **All diff == 0** → Short-circuit (skip layers, quick "OK" report)
- **Any diff != 0** → Deep analysis (run all 4 layers, full LLM)

### Phase 1 Decision:
- **Scrutiny/DB fail** → Abort RCA (nothing to analyze)
- **File check fail** → Continue if scrutiny OK (VPN tolerance)

---

## 🔬 Stage Comparison Model

| Stage | Excel Source (`table_name`) | DB Source (`db_queries`) | Typical Checks |
|-------|-------------------------------|---------------------------|----------------|
| raw_data | poll_data_submissions | raw_data(_query) | count_match, value_match |
| outliers | outliers_flagged_points | outliers(_query) | count_match, value_match |
| retained_data | retained_data_exclusions | scrutiny_data(_query) | count_match, value_match |
| final_output | final_output_rates | final_output(_query) | count_match, value_match |

**Failure Detection**: LLM identifies which stage failed and why

---

## 📁 Files You May Need to Edit

### Most Common:
- **term_mibor.yaml** → Add/modify db_queries, pipeline.stages, validation_rules
- **rca_decision_engine.py** → Adjust workflow logic (rare)

### For New Benchmarks:
- Copy `term_mibor.yaml` sections:
  - `rca.db_queries`
  - `rca.validation_rules`
  - `rca.working_file`
- Adjust queries for benchmark-specific tables

---

## 🧪 Testing Commands

### Test Parser (No LLM):
```bash
GET /benchmarks/term_mibor/rca/test-parser?date=2024-09-16
```

### Run Full RCA:
```bash
GET /benchmarks/term_mibor/rca?date=2024-09-16
```

### Expected Responses:

**All OK (Short-circuit)**:
```json
{
  "status": "COMPLETED",
  "decision": "ALL_OK",
  "llm_analysis": "All validations passed..."
}
```

**Discrepancy (Deep Analysis)**:
```json
{
  "status": "COMPLETED",
  "decision": "DEEP_ANALYSIS",
  "recon_results": {"discrepancies": [...]},
  "validation_results": {"layer2_outliers": {"status": "FAIL"}},
  "llm_analysis": "Root cause: Outlier detection missed..."
}
```

---

## 🛠️ Troubleshooting

### Issue: "xlrd not found"
**Fix**: `py -3.13 -m pip install xlrd`

### Issue: "DB connection failed"
**Check**: `db_defaults.conn` in config has correct credentials

### Issue: "RCA working file missing"
**Check**: `rca.working_file` configured in benchmark YAML

### Issue: "Layer validation fails unexpectedly"
**Check**: `rca.validation_rules` match actual data (min_quotes, rate_bounds, etc.)

### Issue: "LLM returns generic response"
**Fix**: Increase `max_tokens` in `rca.llm_integration` (current: 500)

---

## 📊 Token Budget Guide

| Scenario | Frequency | Tokens/Day | Monthly |
|----------|-----------|------------|---------|
| All OK (short-circuit) | 80% | 500 | 8,800 |
| Discrepancy (deep) | 20% | 3,000 | 13,200 |
| **Average** | | **1,100** | **22,000** |

**Old system**: 44,000 tokens/month  
**New system**: 22,000 tokens/month  
**Savings**: 50% 💰

---

## 🔧 Configuration Cheat Sheet

### Minimum Required Config:
```yaml
rca:
  enabled: true
  working_file:
    location: "LOCAL"
    folder_path: "/path/to/files"
    file_pattern: "FILE_{date}*.xls"
    sheets: [...]
  llm_integration:
    primary_model: "microsoft/Phi-3-small-8k-instruct"
    secondary_model: "llama-3.1-8b-instant"
```

### Optional (But Recommended):
```yaml
rca:
  db_queries:
    raw_data_query: "SELECT ..."
    outliers_query: "SELECT ..."
    scrutiny_data_query: "SELECT ..."
    final_output_query: "SELECT ..."
  pipeline:
    type: "dataset_comparison"
    stages:
      - stage_name: "raw_data"
        excel_source: "poll_data_submissions"
        db_source: "raw_data"
        validations:
          - type: "count_match"
          - type: "value_match"
  validation_rules:
    rate_decimal_precision: 2
    default_tolerance: 0.0
```

---

## 📖 Documentation Quick Links

**For Detailed Explanations**:
- [Term MIBOR RCA Guide](term_mibor_rca_guide.md) - Business logic, validation rules
- [RCA Improvements Summary](rca_improvements_summary.md) - Technical changes
- [Workflow Visual](rca_workflow_visual.md) - Diagrams and examples

**For Code Reference**:
- Main engine: `benchmarks/rca/evaluators/rca_decision_engine.py`
- Validators: `benchmarks/rca/evaluators/tools/data_validator.py`
- DB queries: `benchmarks/rca/evaluators/tools/db_data_extractor.py`
- Prompts: `benchmarks/rca/evaluators/tools/prompt_builder.py`

---

## ✅ Next Actions

### Immediate (Today):
1. ✅ Install xlrd: `py -3.13 -m pip install xlrd`
2. ✅ Test parser: `/benchmarks/term_mibor/rca/test-parser?date=2024-09-16`
3. ✅ Review parsed Excel data (verify all sheets extracted correctly)

### This Week:
1. ✅ Run full RCA for known "All OK" date
2. ✅ Run full RCA for known discrepancy date
3. ✅ Review LLM outputs for quality
4. ✅ Adjust `validation_rules` if needed (min_quotes, rate_bounds)

### This Month:
1. ⬜ Add knowledge docs to Qdrant (Term MIBOR computation rules)
2. ⬜ Monitor token usage (target: <25k/month)
3. ⬜ Configure 2-3 more benchmarks (MROR, GSEC, etc.)
4. ⬜ Document common patterns for team

---

## 🎓 Key Concepts to Remember

### Short-Circuit Logic:
Only run deep analysis when `recon_check.diff != 0`  
→ Saves 80% of LLM calls on normal days

### Layer-by-Layer Validation:
Each layer validates a step in the computation pipeline  
→ Pinpoints exact failure point (raw data, outliers, retained, final)

### Programmatic First, LLM Second:
Python code does deterministic checks (counts, value comparisons)  
LLM interprets results and identifies root cause

### VPN Tolerance:
`file_check` failure is OK if `scrutiny_check` has data  
→ Allows RCA even when VPN is down

---

## 🚀 Pro Tips

1. **Test with Known Dates**: Use dates where you manually verified results
2. **Monitor Logs**: Check which layers fail most often
3. **Adjust Precision/Tolerance**: If too many false positives, tune `rate_decimal_precision` and `default_tolerance`
4. **Update Knowledge Base**: Add docs to Qdrant for better LLM context
5. **Review LLM Outputs**: If quality drops, try larger model (Llama-70b)

---

## 📞 Support

**Found a bug?** → Check logs first, then adjust config  
**Need a new benchmark?** → Copy Term MIBOR config as template  
**LLM not working?** → Verify API keys in `.env` (DEEPINFRA_API_KEY, GROQ_API_KEY)  
**Want to understand workflow?** → See [rca_workflow_visual.md](rca_workflow_visual.md) for diagrams

---

## 📈 Success Metrics

Track these to measure improvement:

- **Token Savings**: Target 50% vs old system
- **Analysis Accuracy**: >85% correct root cause identification
- **False Positives**: <5% (flagged but actually OK)
- **Time to Insight**: <1 minute for short-circuit, <5 min for deep
- **Actionability**: >90% of reports lead to specific fix actions

---

**Version**: 1.0  
**Last Updated**: March 10, 2026  
**Author**: RCA Team  
**Benchmark**: Term MIBOR (template for others)

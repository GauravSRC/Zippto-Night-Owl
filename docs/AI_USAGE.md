# AI assistance log

Record the task, AI suggestion, verification, observed error, correction and impact. Keep evidence tied to actual runs.

| Task | AI suggestion | Verification | Observed error | Correction | Impact |
|---|---|---|---|---|---|
| Setup | Codex proposed an explicit input override and ambiguity check | Compare supplied headers and file list to the dataset README and run doctor | None recorded yet | None | Inputs remain outside Git |
| Relationships | Codex checked dimensions before dropping tests | Raw left joins found 917 unmatched customer references, all marked test | No AI error identified | Count QA exceptions explicitly and require valid customers for non-test rows | Test events remain visible in the audit |
| Contribution | Codex implemented the requested primary and full-cash formulas | Hand-calculated partial and full refunds, empty nights, hourly pricing, and independent Decimal totals | No discrepancy in the verified runs | Keep both conventions visible | The model choice changes the size of the night loss |
| Overview repeat rate | Codex initially referenced scalar subquery aliases in the same SELECT | Running the overview against real Parquet raised a DuckDB BinderException | The repeat expression could not reuse those aliases | Compute buyer counts in their own common table expression before division | Overview loads and its night repeat rate agrees with Q8 |
| Notebook and UI | Codex prepared a pinned checkout, ZIP export and native controls | Fresh local kernel, standalone SQL replay, Streamlit tests and Chrome downloads | The first inline SVG mark did not appear in Streamlit HTML | Render the decorative mark with scoped CSS and recheck the browser | The title is readable with or without the mark |
| Runtime compatibility | Codex initially let pip resolve Starlette transitively | Inspected Streamlit server logs alongside browser results | Starlette 1.11.2 and Streamlit 1.59.2 produced an ASGI response-order error on static requests | Pin Starlette 0.52.1 and rerun server and browser checks | Covers a server-side issue that page assertions missed |

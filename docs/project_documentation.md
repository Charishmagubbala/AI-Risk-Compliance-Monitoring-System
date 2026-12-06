# RiskLens RC — Project Documentation

## 1. Problem statement
Organisations process large volumes of transactions. Manual review can make it difficult to consistently identify unusual patterns, missing approvals, duplicate invoice references and incomplete data. This prototype demonstrates how a technology-enabled workflow can help prioritise transactions for human review.

## 2. Objectives
- Ingest transaction data from CSV.
- Validate mandatory fields and basic data quality.
- Apply transparent control checks.
- Use an unsupervised ML method as a supplementary anomaly signal.
- Present explainable findings in a dashboard.
- Preserve an audit record of analysis activity.

## 3. Scope
Included: CSV ingestion, five illustrative rules, data-quality checks, optional Isolation Forest, risk categorisation, SQLite storage, dashboard, audit log and CSV report.

Excluded: regulatory interpretation, real sanctions screening, production fraud detection, real-time banking integrations, user authentication, production security, and automated final decisions.

## 4. Data flow
CSV upload → schema and type validation → rule checks → optional ML scoring → risk level assignment → SQLite persistence → dashboard / CSV export.

## 5. Control and data governance considerations
- Keep a record of the source filename and analysis timestamp.
- Make risk reasons visible to reviewers.
- Treat missing or malformed values as data-quality concerns.
- Keep rules and thresholds documented and subject to approval.
- Restrict access to sensitive transaction data in any real deployment.
- Retain human review and escalation for all material findings.

## 6. Model considerations
Isolation Forest is used only as a demonstration anomaly detector over log-transformed amount and day-of-week. It is unsupervised and does not establish fraud or policy breach. It can produce false positives and false negatives. A production model would need representative historical data, agreed labels or review outcomes, validation, bias checks, monitoring and governance approval.

## 7. Test plan
- Valid CSV with required columns.
- Missing required column.
- Invalid amount.
- Invalid date.
- Duplicate invoice detection.
- Missing approval flag.
- Risk score cap and risk categorisation.
- Upload, persistence and report export routes.

## 8. Future scope
- Add configurable controls and control-owner workflows.
- Add user authentication and role-based permissions.
- Add unit, integration and security tests.
- Add model performance dashboard and version tracking.
- Add optional GenAI narrative generation with data minimisation, redaction and human review.

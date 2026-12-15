# Version 5 companion changes

The manuscript keeps 32 chapters and 14 working cards. The card revision is
4.0 and the resolver is 2.0. This release uses record profile poai/4.

| Area | Observable change | Files |
| --- | --- | --- |
| Printed history | Six records are compared with the replay at ticks 0–3. The separate expiry control counts every job. | book_history.py, action_model.py |
| Record semantics | The validator compares the question, target scope, known source qualifications, assessment time, counts, method and record lineage. | validate_records.py, schema/poai-4.schema.json |
| Authority | The supplied principal is trusted. Pending work for the requested action blocks attribution. A distinct helper checks grant charges. | authorization_model.py |
| Diagnostic events | Actor execution, recipient-only completion and contradictory ownership are distinguished over a closed interval. | diagnostic_model.py, test_v4_models.py |
| Regression examples | Nineteen additional cases include record substitutions and positive controls. | test_v5.py |
| Reader aids | The evidence map identifies partial examples and exercises. The record index and migration notes cover the named replay. | Card_evidence.csv, book_records/INDEX.md, schema/MIGRATION.md |
| Release | Verify the original manifest before producing new run evidence in a working copy. | README.md, CHECKS.md, release_manifest.py |

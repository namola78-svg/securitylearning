-- SEC-11 role execution probes for the named non-production test database only.
-- Read-only; no fixture data, DDL, DML, grants, or policy changes.
-- Run the first block, then each later block separately. Aggregate counts only.

BEGIN READ ONLY;
SET LOCAL ROLE sl_api_reader;
SELECT current_user AS effective_role,
       has_table_privilege(current_user, 'ontology.learning_content', 'SELECT') AS content_select_grant,
       (SELECT count(*) FROM ontology.learning_content) AS content_rows_visible,
       has_table_privilege(current_user, 'ontology.learning_evidence', 'SELECT') AS evidence_select_grant,
       (SELECT count(*) FROM ontology.learning_evidence) AS evidence_rows_visible,
       has_table_privilege(current_user, 'ontology.rights_evidence_binding', 'SELECT') AS rights_binding_select_grant,
       (SELECT count(*) FROM ontology.rights_evidence_binding) AS rights_binding_rows_visible;
ROLLBACK;

-- Expected direct privilege denial: SQLSTATE 42501.
-- Run as a separate request because the expected error aborts its transaction.
BEGIN READ ONLY;
SET LOCAL ROLE sl_api_reader;
SELECT count(*) FROM ontology.question_answer_key;
ROLLBACK;

-- Synthetic claim probe only. These UUIDs are not JWTs and there are no fixture
-- Evidence rows; zero for both does not prove cross-learner row isolation.
BEGIN READ ONLY;
SET LOCAL ROLE sl_api_reader;
SELECT set_config('request.jwt.claim.sub','00000000-0000-4000-8000-0000000000a1',true);
SELECT current_user AS effective_role, count(*) AS visible_evidence_rows
  FROM ontology.learning_evidence;
ROLLBACK;

BEGIN READ ONLY;
SET LOCAL ROLE sl_api_reader;
SELECT set_config('request.jwt.claim.sub','00000000-0000-4000-8000-0000000000a2',true);
SELECT current_user AS effective_role, count(*) AS visible_evidence_rows
  FROM ontology.learning_evidence;
ROLLBACK;

-- Rights evidence: a zero count is fail-closed in the observed catalog, but
-- without a synthetic binding row it cannot show how an existing row is filtered.
BEGIN READ ONLY;
SET LOCAL ROLE sl_api_reader;
SELECT current_user AS effective_role, count(*) AS visible_binding_rows
  FROM ontology.rights_evidence_binding;
ROLLBACK;

# Content rights and publication gate

Default state is `HOLD`. Rights are assessed independently for each lesson, question, explanation, exercise, image, and source excerpt. A citation or public availability is not a license to copy. Do not ingest proprietary JLabs content or other third-party material without a documented grant or a qualified legal basis review.

## Required metadata

Store creator/rightsholder, source URL and pinpoint, work/version, acquisition date, license or permission basis, allowed actions (store, transform, display, redistribute, commercial use), territory, attribution text, restrictions, expiry/review date, reviewer, decision and evidence document. Do not treat a blank field as permission. Keep source metadata even if content is removed.

## Publication states

`UNKNOWN`, `PENDING`, `AUTHORIZED`, `RESTRICTED`, `DENIED`, `EXPIRED`. Publish only with `AUTHORIZED`, current attestation, reviewer approval, and content review. `RESTRICTED` requires a separately implemented audience/use policy; until then it is HOLD. Expired or superseded attestations close publication automatically. Derived explanations have their own rights/provenance review and must not reproduce protected expression.

Official public exam criteria are source facts, but copying or republishing the source document or question text requires checking its terms. Questions created independently should be labeled original; official past questions require explicit rights review. Synthetic examples must be marked `SYNTHETIC` in storage and UI and may not be presented as official content.

## Enforcement

Content API returns only records passing review, current rights, source and audience gates. Search indexes, RDF exports, caches and backups inherit removal/expiry invalidation. UI DTO includes `publicationStatus` and source attribution, never raw rights assumptions. Unknown rights mean `publishable=false`.

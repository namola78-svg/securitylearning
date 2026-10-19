# SecurityLearning (prototype)

Independent benchmark-led learning platform for seven qualifications/programmes.

Primary targets: ISMS-P, CPPG, information security engineer, information security industrial engineer, SW security-weakness diagnosis, information processing engineer, information processing industrial engineer.

Focus: text-first learning, flashcards, review, practice questions, wrong-answer notes, concept ontology.
UI: Next.js + TypeScript + Tailwind CSS v4 + shadcn/ui + Iconify (build-time icon CSS; no runtime icon API).

Not in scope: Audio, TTS, voice, copied JLabs proprietary content.

Branches:
- research/jlabs-public-audit -> evidence-based public UX research
- architecture/seven-credentials-ontology -> canonical concept graph and rights gates
- feature/learning-mvp-shell -> independent, synthetic-data learning UI

No production or external deployment is authorized by this bootstrap.

## Local implementation and verification

Start with [web/README.md](web/README.md) for locked installation, local Development/Production commands, PR checks and a manual learning-flow walkthrough. [web/DEMO_ASSESSMENT.md](web/DEMO_ASSESSMENT.md) describes server grading, recovery, ownership and demo-storage limits.

The current web prototype uses its own Next server for synthetic grading. It has no operational account or database integration; browser records are editable convenience state. Source-code review and passing CI do not approve learning-content publication or production release.

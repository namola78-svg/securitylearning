# Route Map

| Route | Screen | Main actions |
|---|---|---|
| `/` | Learning dashboard | See all seven programme cards, progress, today suggestion, weak concepts |
| `/courses/[courseId]` | Course overview | Browse per-course synthetic concepts |
| `/concepts/[conceptId]` | Concept lesson | Read theory/example, inspect related and prerequisite concepts, mark reviewed |
| `/flashcards` | Flashcards | Flip card; mark understood or needing review |
| `/quiz` | Quick quiz | Select, submit, view score feedback/explanation; wrong concepts saved |
| `/exams` | Exam demo | Select a synthetic practice set, start timed flow, jump between questions, submit and see result |
| `/review` | Smart review | Review queue sorted by wrong and not-yet-reviewed concepts |
| `/wrong-answers` | Wrong-answer notes | Revisit wrong concepts and linked concepts |
| `/ontology` | Concept map | Select concepts, inspect synthetic links, navigate to concept lesson/course |

Unknown course/concept IDs render Next.js not-found. Route-level loading and error UI is provided.

On narrow viewports, the horizontally scrollable bottom navigation contains all seven destinations.

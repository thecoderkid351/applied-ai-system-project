# Model Card: PawPal+ RAG Wellness System

## 1) What are the limitations or biases in your system?

This system is rule-based and depends a lot on logged task history. So if someone forgets to log care, the system can make the pet look worse than reality. It also uses general category weights, which may not fit every pet equally (for example, a senior pet may need medication to count more than exercise).

It also does not use medical data like vitals, lab results, or vet notes. This should be used as routine support, not a medical diagnosis tool.

## 2) Could your AI be misused, and how would you prevent that?

Yes. Someone could read the score like a diagnosis, or use a "good" score to delay going to the vet. It can also be gamed by marking tasks complete even if they were not actually done.

To reduce misuse:

- clearly label outputs as non-diagnostic
- keep confidence and factor breakdown visible so uncertainty is obvious
- add reminders to contact a vet for concerning symptoms
- avoid wording that sounds overly certain (like "diagnosis")

## 3) What surprised you while testing your AI's reliability?

The biggest surprise was that confidence depends more on data quality than just data quantity. A few recent, consistent tasks can be more reliable than many old/incomplete tasks.

Also, deterministic scoring made debugging easier than I expected. Once I checked each factor (`data_volume`, `data_recency`, `data_completeness`, `data_consistency`, `critical_care_coverage`), it was much easier to explain why a result looked high or low.

## 4) Describe your collaboration with AI during this project.

I used AI mostly for structure, rubric checks, and improving test coverage. It helped most when I was splitting the RAG workflow into smaller pieces that were easier to test.

**Helpful suggestion:** separating the system into `PetStateAnalyzer`, `RoutineMetricsCollector`, and `StateOfMindEvaluator`. That made responsibilities clearer and made tests cleaner.

**Flawed suggestion:** one AI suggestion leaned too hard on high-level summary text instead of checking edge cases in code behavior. I did not use it as-is and instead validated behavior with targeted pytest cases (especially around sparse data and confidence scoring), then adjusted logic based on test results.

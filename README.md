# PawPal+ with AI Wellness Analysis

## Original Project (Module 2): PawPal+

My original project was `PawPal+`, a Streamlit app for managing pet care tasks. Its main goal was to help pet owners stay organized by creating pets, adding tasks (feeding, walking, medication, vet visits), and generating daily schedules. It also supported task filtering, time-based sorting, conflict detection, and recurring tasks so owners could keep routines consistent.

## Title and Summary

This upgraded version adds an AI-style wellness analysis layer on top of the original scheduler. The system retrieves task history and generates a wellness report with mood score, health score, routine consistency, confidence score, alerts, and recommendations. This matters because it turns a simple to-do planner into a tool that can highlight early signs of care inconsistency and suggest next actions.

## Architecture Overview

The architecture has four layers:

- **Data layer**: `Owner`, `Pet`, and `Task` classes store and manage records.
- **Logic layer**: `Scheduler` handles sorting, filtering, conflict checks, and recurrence.
- **AI/RAG layer**: `RAGPetWellnessSystem` retrieves task signals, computes metrics, evaluates wellness, and produces recommendations.
- **UI layer**: `app.py` (Streamlit) connects user input to scheduling and wellness outputs.

The UML diagram shows these components and how the RAG layer uses existing scheduler/task data without replacing the original logic.

## System Architecture Diagram

![PawPal+ System Architecture](assets/system-architecture.png)

The diagram shows the end-to-end flow: Streamlit UI interacts with the scheduler and RAG wellness system, both use pet/task data, and the final wellness report is generated from the retrieval, metrics, and evaluation stages.

## Setup Instructions

1. Clone the repo and enter the project folder.
2. Create a virtual environment:

```bash
python -m venv .venv
```

3. Activate it:

```bash
# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate
```

4. Install dependencies:

```bash
pip install -r requirements.txt
```

5. Run the app:

```bash
streamlit run app.py
```

6. Run tests:

```bash
python -m pytest tests/
```

7. Run confidence-scoring tests only:

```bash
python -m pytest tests/test_rag_system.py -k confidence
```

## Sample Interactions

### Example 1
**Input:** Dog with consistent walking, feeding, and medication completion for the last 2 weeks.  
**AI Output (abridged):**

```
Mood: Happy (78/100)
Health: Good (82/100)
Routine Consistency: 85%
Confidence: 87/100
Recommendation: Add more enrichment/playtime sessions.
```

### Example 2
**Input:** Senior cat with missed medication tasks and no recent enrichment tasks.  
**AI Output (abridged):**

```
Mood: Content (65/100)
Health: Concerning (45/100)
Routine Consistency: 60%
Confidence: 62/100
Alerts: Medication compliance is low.
Recommendation: Set medication reminders and add short daily play sessions.
```

### Example 3
**Input:** Pet with only 2 old tasks in history and mixed completion.  
**AI Output (abridged):**

```
Mood: Anxious (41/100)
Health: Fair (52/100)
Routine Consistency: 35%
Confidence: 28/100
Recommendation: Add more recent care data before relying on analysis.
```

## Design Decisions
I kept the scheduler and RAG analysis separate, so the original Module 2 features still work if wellness analysis changes.
Confidence scoring is numeric (0-100) and based on interpretable factors (`data_volume`, `data_recency`, `data_completeness`, `data_consistency`, `critical_care_coverage`) so users can understand why confidence is high or low.

I used deterministic Python logic instead of external APIs.  
**Trade-off:** less advanced than an LLM-based system, but easier to test, offline-friendly, and predictable.

I made behavior configurable through `BehaviorConfig` so weighting can be tuned for different pet profiles.  
**Trade-off:** more flexibility, but more parameters to manage.

## Testing Summary

**What worked**
Scheduler tests validate sorting, filtering, recurrence, and conflict behavior.RAG tests validate wellness scoring, alert generation, recommendation logic, and config updates.
Confidence tests validate:
  - high confidence for complete/recent data
  - low confidence for sparse/old data
  - confidence factor calculations

**What did not work initially**
I hit import/organization issues when adding new RAG components.
Some early config updates did not propagate cleanly across analyzers/evaluators.

**What I learned**
AI-style features are much easier to maintain when scoring logic is explicit and testable.
Confidence reporting is important so users know when to trust or question outputs.
Layering new AI capabilities onto existing code is safer than rewriting core logic.

## Reflection
This project taught me that practical AI work is not only about models, but also about data quality, explainability, and system design. I learned to break the problem into retrieval, evaluation, and generation stages so each part could be tested independently. It also reinforced that good problem-solving means balancing ambition with reliability: I chose a simpler deterministic approach that I could verify end-to-end and explain clearly to users.

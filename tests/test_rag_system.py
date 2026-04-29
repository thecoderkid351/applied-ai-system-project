"""Automated tests for RAG System (`rag_system`).

Tests for the RAG (Retrieval-Augmented Generation) wellness analysis system:

1. BehaviorConfig: Configuration management and updates.
2. RoutineMetricsCollector: Task metric analysis and consistency scoring.
3. PetStateAnalyzer: Retrieval and snapshot generation.
4. StateOfMindEvaluator: Wellness scoring and mood mapping.
5. RAGPetWellnessSystem: End-to-end wellness report generation.
"""

from datetime import datetime, timedelta

from pawpal_system import Owner, Pet, Scheduler, Task, TaskStatus, TaskType
from rag_system import (
    BehaviorConfig,
    MoodLevel,
    HealthStatus,
    RoutineMetricsCollector,
    PetStateAnalyzer,
    StateOfMindEvaluator,
    RAGPetWellnessSystem,
)


def test_behavior_config_defaults() -> None:
    """BehaviorConfig has sensible default values."""
    config = BehaviorConfig()
    assert config.walk_importance == 0.25
    assert config.feeding_consistency == 0.20
    assert config.medication_compliance == 0.25
    assert config.stress_sensitivity == 1.0
    assert config.enable_medication_alerts is True
    assert config.enable_routine_consistency_checks is True


def test_behavior_config_to_from_dict() -> None:
    """BehaviorConfig can be serialized and deserialized."""
    config = BehaviorConfig(walk_importance=0.5, stress_sensitivity=1.5)
    d = config.to_dict()
    assert d["walk_importance"] == 0.5
    assert d["stress_sensitivity"] == 1.5

    reconstructed = BehaviorConfig.from_dict(d)
    assert reconstructed.walk_importance == 0.5
    assert reconstructed.stress_sensitivity == 1.5


def test_routine_metrics_collector_with_no_tasks() -> None:
    """Metrics collector handles pet with no tasks gracefully."""
    pet = Pet("p1", "Rex", "dog", "mix", 3, 20.0, "", "o1")
    config = BehaviorConfig()
    collector = RoutineMetricsCollector(config)
    now = datetime.now()

    metric = collector.analyze_task_type(pet, TaskType.WALKING, now)
    assert metric.total_tasks == 0
    assert metric.completed_tasks == 0
    assert metric.average_completion_rate == 0.0


def test_routine_metrics_collector_completion_rate() -> None:
    """Metrics collector calculates completion rate correctly."""
    pet = Pet("p1", "Max", "dog", "lab", 4, 25.0, "", "o1")
    task1 = Task(
        "t1", "Walk1", "", TaskType.WALKING, datetime(2026, 4, 1, 9, 0), "p1"
    )
    task2 = Task(
        "t2", "Walk2", "", TaskType.WALKING, datetime(2026, 4, 2, 9, 0), "p1"
    )
    task3 = Task(
        "t3", "Walk3", "", TaskType.WALKING, datetime(2026, 4, 3, 9, 0), "p1"
    )
    pet.add_task(task1)
    pet.add_task(task2)
    pet.add_task(task3)
    task1.mark_complete()
    task2.mark_complete()

    config = BehaviorConfig()
    collector = RoutineMetricsCollector(config)
    now = datetime(2026, 4, 4, 10, 0)

    metric = collector.analyze_task_type(pet, TaskType.WALKING, now)
    assert metric.total_tasks == 3
    assert metric.completed_tasks == 2
    assert metric.average_completion_rate == pytest.approx(2.0 / 3.0)


def test_pet_state_analyzer_retrieval() -> None:
    """PetStateAnalyzer retrieves relevant tasks correctly."""
    pet = Pet("p1", "Luna", "cat", "siamese", 2, 4.0, "", "o1")
    walk1 = Task(
        "w1", "Walk", "", TaskType.WALKING, datetime(2026, 4, 1, 9, 0), "p1"
    )
    feed1 = Task(
        "f1", "Feed", "", TaskType.FEEDING, datetime(2026, 4, 1, 8, 0), "p1"
    )
    pet.add_task(walk1)
    pet.add_task(feed1)

    config = BehaviorConfig()
    analyzer = PetStateAnalyzer(config)

    walks = analyzer.retrieve_relevant_tasks(pet, task_type=TaskType.WALKING)
    assert len(walks) == 1
    assert walks[0].task_id == "w1"

    feeds = analyzer.retrieve_relevant_tasks(pet, task_type=TaskType.FEEDING)
    assert len(feeds) == 1
    assert feeds[0].task_id == "f1"


def test_pet_state_analyzer_routine_snapshot() -> None:
    """PetStateAnalyzer builds routine snapshot correctly."""
    pet = Pet("p1", "Buddy", "dog", "golden", 5, 30.0, "", "o1")
    config = BehaviorConfig()
    analyzer = PetStateAnalyzer(config)

    now = datetime(2026, 4, 10, 12, 0)
    snapshot = analyzer.retrieve_routine_snapshot(pet)

    assert snapshot["pet_id"] == "p1"
    assert snapshot["pet_name"] == "Buddy"
    assert snapshot["total_tasks"] == 0
    assert "metrics" in snapshot


def test_state_of_mind_evaluator_wellness_score_perfect() -> None:
    """Wellness score is high when all tasks are completed."""
    pet = Pet("p1", "Happy", "dog", "mix", 3, 20.0, "", "o1")
    task = Task(
        "t1", "Walk", "", TaskType.WALKING, datetime(2026, 4, 1, 9, 0), "p1"
    )
    task.mark_complete()
    pet.add_task(task)

    config = BehaviorConfig()
    evaluator = StateOfMindEvaluator(config)
    collector = RoutineMetricsCollector(config)

    now = datetime(2026, 4, 2, 10, 0)
    metrics = collector.collect_all_metrics(pet, now)
    score = evaluator.calculate_wellness_score(metrics, now)

    assert score > 80.0  # Should be high with completed tasks


def test_state_of_mind_evaluator_mood_mapping() -> None:
    """Score-to-mood mapping is correct."""
    config = BehaviorConfig()
    evaluator = StateOfMindEvaluator(config)

    assert evaluator.mood_from_score(90.0) == MoodLevel.EXCELLENT
    assert evaluator.mood_from_score(75.0) == MoodLevel.HAPPY
    assert evaluator.mood_from_score(55.0) == MoodLevel.CONTENT
    assert evaluator.mood_from_score(40.0) == MoodLevel.ANXIOUS
    assert evaluator.mood_from_score(20.0) == MoodLevel.DISTRESSED


def test_rag_system_initialization() -> None:
    """RAG system initializes with default or custom config."""
    system1 = RAGPetWellnessSystem()
    assert system1.config is not None

    custom_config = BehaviorConfig(walk_importance=0.5)
    system2 = RAGPetWellnessSystem(custom_config)
    assert system2.config.walk_importance == 0.5


def test_rag_system_update_config() -> None:
    """RAG system can update its configuration."""
    system = RAGPetWellnessSystem()
    original = system.config.walk_importance

    new_config = BehaviorConfig(walk_importance=0.6)
    system.update_config(new_config)

    assert system.config.walk_importance == 0.6
    assert system.config.walk_importance != original


def test_rag_system_full_wellness_report_generation() -> None:
    """RAG system generates complete wellness report for a pet."""
    pet = Pet("p1", "Max", "dog", "lab", 4, 28.0, "", "o1")

    # Add diverse tasks
    walk = Task(
        "t1", "Morning Walk", "", TaskType.WALKING, datetime(2026, 4, 1, 8, 0), "p1"
    )
    feed = Task(
        "t2", "Breakfast", "", TaskType.FEEDING, datetime(2026, 4, 1, 7, 0), "p1"
    )
    med = Task(
        "t3", "Medication", "", TaskType.MEDICATION, datetime(2026, 4, 1, 19, 0), "p1"
    )

    walk.mark_complete()
    feed.mark_complete()
    med.mark_complete()

    pet.add_task(walk)
    pet.add_task(feed)
    pet.add_task(med)

    system = RAGPetWellnessSystem()
    now = datetime(2026, 4, 2, 10, 0)
    report = system.analyze_pet_wellness(pet, now)

    assert report.pet_id == "p1"
    assert report.pet_name == "Max"
    assert report.mood_score > 0
    assert report.mood_level in MoodLevel
    assert report.health_status in HealthStatus
    assert len(report.metrics_by_type) > 0


def test_rag_system_alerts_for_missed_medication() -> None:
    """RAG system generates alert for overdue medication."""
    pet = Pet("p1", "Bella", "dog", "poodle", 6, 15.0, "", "o1")

    # Overdue medication task
    med = Task(
        "t1",
        "Daily Meds",
        "",
        TaskType.MEDICATION,
        datetime(2026, 3, 1, 9, 0),  # In the past
        "p1",
    )
    pet.add_task(med)

    config = BehaviorConfig(enable_medication_alerts=True)
    system = RAGPetWellnessSystem(config)
    now = datetime(2026, 4, 10, 10, 0)
    report = system.analyze_pet_wellness(pet, now)

    # Should have medication alert
    med_alerts = [a for a in report.alerts if "medication" in a.lower()]
    assert len(med_alerts) > 0


def test_rag_system_recommendations_for_low_consistency() -> None:
    """RAG system generates recommendations for low walk consistency."""
    pet = Pet("p1", "Charlie", "dog", "terrier", 2, 10.0, "", "o1")

    # Add incomplete walks
    walk1 = Task(
        "w1", "Walk", "", TaskType.WALKING, datetime(2026, 4, 1, 8, 0), "p1"
    )
    walk2 = Task(
        "w2", "Walk", "", TaskType.WALKING, datetime(2026, 4, 2, 8, 0), "p1"
    )
    walk3 = Task(
        "w3", "Walk", "", TaskType.WALKING, datetime(2026, 4, 3, 8, 0), "p1"
    )

    walk1.mark_complete()
    pet.add_task(walk1)
    pet.add_task(walk2)
    pet.add_task(walk3)

    system = RAGPetWellnessSystem()
    now = datetime(2026, 4, 5, 10, 0)
    report = system.analyze_pet_wellness(pet, now)

    assert len(report.recommendations) > 0


def test_rag_system_config_affects_scoring() -> None:
    """Different configurations produce different wellness scores."""
    pet = Pet("p1", "Daisy", "cat", "tabby", 3, 4.5, "", "o1")

    # Add walks with low completion (2/4)
    walk1 = Task(
        "w1", "Walk", "", TaskType.WALKING, datetime(2026, 4, 1, 8, 0), "p1"
    )
    walk2 = Task(
        "w2", "Walk", "", TaskType.WALKING, datetime(2026, 4, 2, 8, 0), "p1"
    )
    walk3 = Task(
        "w3", "Walk", "", TaskType.WALKING, datetime(2026, 4, 3, 8, 0), "p1"
    )
    walk4 = Task(
        "w4", "Walk", "", TaskType.WALKING, datetime(2026, 4, 4, 8, 0), "p1"
    )
    
    walk1.mark_complete()
    walk2.mark_complete()
    # walk3 and walk4 remain pending
    
    # Add playtime with high completion (3/3)
    play1 = Task(
        "p1", "Play", "", TaskType.PLAYTIME, datetime(2026, 4, 1, 18, 0), "p1"
    )
    play2 = Task(
        "p2", "Play", "", TaskType.PLAYTIME, datetime(2026, 4, 2, 18, 0), "p1"
    )
    play3 = Task(
        "p3", "Play", "", TaskType.PLAYTIME, datetime(2026, 4, 3, 18, 0), "p1"
    )
    
    play1.mark_complete()
    play2.mark_complete()
    play3.mark_complete()
    
    for t in [walk1, walk2, walk3, walk4, play1, play2, play3]:
        pet.add_task(t)

    # Config 1: Walks are very important (0.8) but playtime less so (0.1)
    # Since walks have 50% completion, this should lower the score
    config1 = BehaviorConfig(walk_importance=0.8, playtime_enrichment=0.1)
    system1 = RAGPetWellnessSystem(config1)
    report1 = system1.analyze_pet_wellness(pet)

    # Config 2: Playtime is very important (0.8) but walks less so (0.1)
    # Since playtime has 100% completion, this should raise the score
    config2 = BehaviorConfig(walk_importance=0.1, playtime_enrichment=0.8)
    system2 = RAGPetWellnessSystem(config2)
    report2 = system2.analyze_pet_wellness(pet)

    # Scores should be different
    assert report1.mood_score != report2.mood_score
    # Config2 should score higher since playtime (100%) is weighted more
    assert report2.mood_score > report1.mood_score


def test_rag_system_health_score_calculation() -> None:
    """Health score reflects medication and vet appointment compliance."""
    pet = Pet("p1", "Rover", "dog", "shepherd", 5, 35.0, "", "o1")

    med = Task(
        "t1", "Meds", "", TaskType.MEDICATION, datetime(2026, 4, 1, 9, 0), "p1"
    )
    vet = Task(
        "t2", "Vet Visit", "", TaskType.VET_APPOINTMENT, datetime(2026, 4, 2, 10, 0), "p1"
    )

    med.mark_complete()
    vet.mark_complete()

    pet.add_task(med)
    pet.add_task(vet)

    system = RAGPetWellnessSystem()
    now = datetime(2026, 4, 3, 10, 0)
    report = system.analyze_pet_wellness(pet, now)

    assert report.health_score > 0
    assert report.health_status in [HealthStatus.GOOD, HealthStatus.EXCELLENT]


def test_confidence_scoring_high_with_complete_data() -> None:
    """Confidence score is high when pet has comprehensive, recent task data."""
    pet = Pet("p1", "Complete", "dog", "mix", 3, 20.0, "", "o1")

    # Add tasks across all categories with recent completions
    now = datetime(2026, 4, 10, 12, 0)
    base_date = now - timedelta(days=7)

    # Walking: 5 tasks, all completed recently
    for i in range(5):
        task = Task(f"w{i}", f"Walk {i}", "", TaskType.WALKING,
                   base_date + timedelta(days=i), "p1")
        task.mark_complete()
        pet.add_task(task)

    # Feeding: 7 tasks, all completed
    for i in range(7):
        task = Task(f"f{i}", f"Feed {i}", "", TaskType.FEEDING,
                   base_date + timedelta(days=i), "p1")
        task.mark_complete()
        pet.add_task(task)

    # Medication: 3 tasks, all completed
    for i in range(3):
        task = Task(f"m{i}", f"Med {i}", "", TaskType.MEDICATION,
                   base_date + timedelta(days=i*2), "p1")
        task.mark_complete()
        pet.add_task(task)

    # Vet appointment: 1 task, completed
    vet_task = Task("v1", "Vet Check", "", TaskType.VET_APPOINTMENT,
                   base_date + timedelta(days=3), "p1")
    vet_task.mark_complete()
    pet.add_task(vet_task)

    system = RAGPetWellnessSystem()
    report = system.analyze_pet_wellness(pet, now)

    assert report.confidence_score > 50  # Should be reasonably confident with comprehensive data
    assert "data_volume" in report.confidence_factors
    assert "data_recency" in report.confidence_factors
    assert "data_completeness" in report.confidence_factors
    assert report.confidence_factors["data_volume"] > 70  # Many tasks
    assert report.confidence_factors["data_completeness"] > 50  # Most categories covered


def test_confidence_scoring_low_with_sparse_data() -> None:
    """Confidence score is low when pet has minimal, old task data."""
    pet = Pet("p1", "Sparse", "cat", "tabby", 1, 4.0, "", "o1")

    # Only 2 old tasks, 1 completed
    old_date = datetime(2026, 3, 1, 9, 0)  # 40+ days ago
    task1 = Task("t1", "Old Feed", "", TaskType.FEEDING, old_date, "p1")
    task2 = Task("t2", "Old Walk", "", TaskType.WALKING, old_date + timedelta(days=1), "p1")

    task1.mark_complete()  # Only 1 completed
    pet.add_task(task1)
    pet.add_task(task2)

    system = RAGPetWellnessSystem()
    now = datetime(2026, 4, 10, 12, 0)
    report = system.analyze_pet_wellness(pet, now)

    assert report.confidence_score < 50  # Should be low confidence
    assert report.confidence_factors["data_volume"] < 50  # Few tasks
    assert report.confidence_factors["data_recency"] < 50  # Old data
    assert report.confidence_factors["data_completeness"] < 50  # Missing categories


def test_confidence_scoring_star_rating() -> None:
    """Confidence star rating displays correctly."""
    pet = Pet("p1", "Test", "dog", "mix", 2, 15.0, "", "o1")

    # Create report with known confidence score
    from rag_system import PetWellnessReport

    report = PetWellnessReport(
        pet_id="p1",
        pet_name="Test",
        mood_level=MoodLevel.HAPPY,
        mood_score=75.0,
        health_status=HealthStatus.GOOD,
        health_score=80.0,
        routine_consistency=70.0,
        confidence_score=85.0,  # 4-5 stars
        confidence_factors={"test": 85.0},
    )

    stars = report.get_confidence_stars()
    assert "★★★★" in stars  # Should have 4 stars
    assert len([c for c in stars if c == "★"]) == 4


def test_confidence_scoring_factors_calculation() -> None:
    """Confidence factors are calculated correctly."""
    pet = Pet("p1", "FactorTest", "dog", "lab", 4, 25.0, "", "o1")

    # Add some tasks with mixed completion
    now = datetime(2026, 4, 10, 12, 0)

    # Recent completed tasks
    for i in range(3):
        task = Task(f"t{i}", f"Task {i}", "", TaskType.FEEDING,
                   now - timedelta(days=i), "p1")
        task.mark_complete()
        pet.add_task(task)

    # Add one more category
    walk_task = Task("w1", "Walk", "", TaskType.WALKING, now - timedelta(days=1), "p1")
    walk_task.mark_complete()
    pet.add_task(walk_task)

    system = RAGPetWellnessSystem()
    report = system.analyze_pet_wellness(pet, now)

    # Check that all expected factors are present
    expected_factors = ["data_volume", "data_recency", "data_completeness",
                       "data_consistency", "critical_care_coverage"]
    for factor in expected_factors:
        assert factor in report.confidence_factors
        assert 0 <= report.confidence_factors[factor] <= 100

    # With 4 tasks across 2 categories, completeness should be 2/7 ≈ 28.57%
    assert abs(report.confidence_factors["data_completeness"] - 28.57) < 0.1  # 2/7 categories ≈ 28.57%
    assert abs(report.confidence_factors["critical_care_coverage"] - 33.33) < 0.1  # 1/3 critical categories ≈ 33%


def test_rag_system_get_config() -> None:
    """RAG system provides access to current configuration."""
    custom_config = BehaviorConfig(walk_importance=0.7)
    system = RAGPetWellnessSystem(custom_config)

    retrieved_config = system.get_config()
    assert retrieved_config.walk_importance == 0.7


# Import pytest for approx comparison
import pytest

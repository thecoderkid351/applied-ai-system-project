"""RAG System for analyzing pet state-of-mind based on care routines."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional

from pawpal_system import Pet, Task, TaskStatus, TaskType


class MoodLevel(Enum):
    """Pet emotional state categories."""

    EXCELLENT = "excellent"
    HAPPY = "happy"
    CONTENT = "content"
    ANXIOUS = "anxious"
    DISTRESSED = "distressed"


class HealthStatus(Enum):
    """Pet health assessment."""

    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    CONCERNING = "concerning"


@dataclass
class BehaviorConfig:
    """Configurable parameters for how the RAG system analyzes pet state."""

    # Weights for different care factors (sum should not exceed 1.0)
    walk_importance: float = 0.25  # How critical daily/regular walks are
    feeding_consistency: float = 0.20  # Weight on feeding schedule adherence
    medication_compliance: float = 0.25  # Health medication adherence
    vet_appointment_impact: float = 0.15  # Preventive care weight
    playtime_enrichment: float = 0.10  # Mental stimulation importance
    grooming_hygiene: float = 0.05  # Hygiene and comfort weight

    # Thresholds and sensitivity
    stress_sensitivity: float = 1.0  # Multiplier for how stress affects mood (0.5-2.0)
    missed_task_penalty: float = 0.05  # Points deducted per missed task
    consistency_window_days: int = 14  # Look back period for routine analysis
    min_score_for_anxiety: float = 40.0  # Below this triggers anxiety alert

    # Feature toggles
    enable_medication_alerts: bool = True
    enable_routine_consistency_checks: bool = True
    enable_enrichment_tracking: bool = True

    def to_dict(self) -> dict:
        """Convert config to dictionary for display/storage."""
        return {
            "walk_importance": self.walk_importance,
            "feeding_consistency": self.feeding_consistency,
            "medication_compliance": self.medication_compliance,
            "vet_appointment_impact": self.vet_appointment_impact,
            "playtime_enrichment": self.playtime_enrichment,
            "grooming_hygiene": self.grooming_hygiene,
            "stress_sensitivity": self.stress_sensitivity,
            "missed_task_penalty": self.missed_task_penalty,
            "consistency_window_days": self.consistency_window_days,
            "min_score_for_anxiety": self.min_score_for_anxiety,
        }

    @staticmethod
    def from_dict(data: dict) -> BehaviorConfig:
        """Create config from dictionary."""
        return BehaviorConfig(**{k: v for k, v in data.items() if k in BehaviorConfig.__dataclass_fields__})


@dataclass
class RoutineMetric:
    """Metrics for a specific care category."""

    task_type: TaskType
    total_tasks: int
    completed_tasks: int
    skipped_tasks: int
    overdue_tasks: int
    average_completion_rate: float  # 0.0-1.0
    consistency_score: float  # 0.0-1.0 (how regular the pattern is)
    last_completed_at: Optional[datetime] = None
    days_since_last: Optional[int] = None


@dataclass
class PetWellnessReport:
    """Aggregated analysis of a pet's state-of-mind and wellness."""

    pet_id: str
    pet_name: str
    mood_level: MoodLevel
    mood_score: float  # 0-100
    health_status: HealthStatus
    health_score: float  # 0-100
    routine_consistency: float  # 0-100
    confidence_score: float  # 0-100 (how reliable the analysis is)
    confidence_factors: dict[str, float] = field(default_factory=dict)  # Breakdown of confidence factors
    metrics_by_type: dict[TaskType, RoutineMetric] = field(default_factory=dict)
    alerts: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
    analyzed_at: datetime = field(default_factory=datetime.now)

    def get_emoji_for_mood(self) -> str:
        """Get emoji representation of mood."""
        mood_emojis = {
            MoodLevel.EXCELLENT: "😄",
            MoodLevel.HAPPY: "😊",
            MoodLevel.CONTENT: "🙂",
            MoodLevel.ANXIOUS: "😟",
            MoodLevel.DISTRESSED: "😰",
        }
        return mood_emojis.get(self.mood_level, "🐾")

    def get_confidence_stars(self) -> str:
        """Get star rating representation of confidence."""
        stars = int(self.confidence_score / 20)  # 0-5 stars
        return "★" * stars + "☆" * (5 - stars)

    def calculate_confidence_score(self, metrics: dict[TaskType, RoutineMetric], now: datetime) -> tuple[float, dict[str, float]]:
        """Calculate confidence score based on data quality and quantity.

        Returns:
            tuple: (overall_confidence_score, confidence_factors_dict)
        """
        factors = {}

        # Factor 1: Data volume (more tasks = higher confidence)
        total_tasks = sum(m.total_tasks for m in metrics.values())
        data_volume_score = min(100, total_tasks * 5)  # 20 tasks = 100% confidence
        factors["data_volume"] = data_volume_score

        # Factor 2: Data recency (recent completions = higher confidence)
        recent_completions = sum(1 for m in metrics.values()
                                if m.last_completed_at and (now - m.last_completed_at).days <= 30)
        recency_score = min(100, recent_completions * 20)  # Recent data in 5+ categories = 100%
        factors["data_recency"] = recency_score

        # Factor 3: Data completeness (coverage across care categories)
        categories_with_data = sum(1 for m in metrics.values() if m.total_tasks > 0)
        completeness_score = (categories_with_data / len(TaskType)) * 100
        factors["data_completeness"] = completeness_score

        # Factor 4: Data consistency (regular completion patterns)
        consistency_scores = [m.consistency_score for m in metrics.values() if m.total_tasks > 0]
        avg_consistency = sum(consistency_scores) / len(consistency_scores) if consistency_scores else 0
        consistency_confidence = avg_consistency * 100
        factors["data_consistency"] = consistency_confidence

        # Factor 5: Critical care coverage (medication, vet, feeding)
        critical_categories = [TaskType.MEDICATION, TaskType.VET_APPOINTMENT, TaskType.FEEDING]
        critical_coverage = sum(1 for cat in critical_categories
                               if cat in metrics and metrics[cat].total_tasks > 0)
        critical_score = (critical_coverage / len(critical_categories)) * 100
        factors["critical_care_coverage"] = critical_score

        # Weighted overall confidence score
        weights = {
            "data_volume": 0.2,
            "data_recency": 0.25,
            "data_completeness": 0.15,
            "data_consistency": 0.25,
            "critical_care_coverage": 0.15,
        }

        overall_score = sum(factors[key] * weights[key] for key in factors.keys())

        return overall_score, factors

    def to_string(self) -> str:
        """Format report as readable text."""
        lines = [
            f"\n🐾 {self.pet_name}'s Wellness Report",
            f"{'=' * 50}",
            f"\n📊 Overall State",
            f"├─ Mood: {self.mood_level.value.title()} {self.get_emoji_for_mood()} ({self.mood_score:.0f}/100)",
            f"├─ Health: {self.health_status.value.title()} ({self.health_score:.0f}/100)",
            f"└─ Routine Consistency: {self.routine_consistency:.0f}%",
            f"\n🎯 Analysis Confidence: {self.get_confidence_stars()} ({self.confidence_score:.0f}/100)",
            f"\n📋 Care Breakdown",
        ]

        for task_type, metric in self.metrics_by_type.items():
            rate = metric.average_completion_rate * 100
            status_icon = "✓" if rate >= 80 else "⚠" if rate >= 50 else "✗"
            lines.append(
                f"├─ {task_type.value.title()}: {rate:.0f}% {status_icon} "
                f"({metric.completed_tasks}/{metric.total_tasks})"
            )

        if self.alerts:
            lines.append(f"\n⚠️  Alerts")
            for alert in self.alerts:
                lines.append(f"├─ {alert}")

        if self.recommendations:
            lines.append(f"\n💡 Recommendations")
            for rec in self.recommendations:
                lines.append(f"├─ {rec}")

        lines.append(f"\n{'=' * 50}\n")
        return "\n".join(lines)


class RoutineMetricsCollector:
    """Collects and analyzes task metrics for a pet's routine."""

    def __init__(self, config: BehaviorConfig):
        """Initialize with behavior configuration."""
        self.config = config

    def analyze_task_type(self, pet: Pet, task_type: TaskType, now: datetime) -> RoutineMetric:
        """Analyze completion patterns for a specific task type."""
        tasks_of_type = [t for t in pet.tasks if t.type == task_type]

        if not tasks_of_type:
            return RoutineMetric(
                task_type=task_type,
                total_tasks=0,
                completed_tasks=0,
                skipped_tasks=0,
                overdue_tasks=0,
                average_completion_rate=0.0,
                consistency_score=0.0,
            )

        completed = sum(1 for t in tasks_of_type if t.status == TaskStatus.COMPLETED)
        skipped = sum(1 for t in tasks_of_type if t.status == TaskStatus.SKIPPED)
        overdue = sum(1 for t in tasks_of_type if t.is_overdue(now))

        completion_rate = completed / len(tasks_of_type) if tasks_of_type else 0.0

        # Calculate consistency: how regular the task completion is
        recent_tasks = [
            t for t in tasks_of_type
            if now - t.due_at <= timedelta(days=self.config.consistency_window_days)
        ]
        if recent_tasks:
            completed_recent = sum(1 for t in recent_tasks if t.status == TaskStatus.COMPLETED)
            consistency = completed_recent / len(recent_tasks)
        else:
            consistency = completion_rate  # Fallback to overall completion rate

        # Find last completed task
        completed_tasks = sorted(
            [t for t in tasks_of_type if t.status == TaskStatus.COMPLETED],
            key=lambda t: t.due_at,
            reverse=True,
        )
        last_completed = completed_tasks[0].due_at if completed_tasks else None
        days_since = (now - last_completed).days if last_completed else None

        return RoutineMetric(
            task_type=task_type,
            total_tasks=len(tasks_of_type),
            completed_tasks=completed,
            skipped_tasks=skipped,
            overdue_tasks=overdue,
            average_completion_rate=completion_rate,
            consistency_score=consistency,
            last_completed_at=last_completed,
            days_since_last=days_since,
        )

    def collect_all_metrics(self, pet: Pet, now: datetime) -> dict[TaskType, RoutineMetric]:
        """Analyze all task types for a pet."""
        metrics: dict[TaskType, RoutineMetric] = {}
        for task_type in TaskType:
            metrics[task_type] = self.analyze_task_type(pet, task_type, now)
        return metrics


class PetStateAnalyzer:
    """RAG retrieval layer: gathers task context and historical data about a pet."""

    def __init__(self, config: BehaviorConfig):
        """Initialize with behavior configuration."""
        self.config = config
        self.metrics_collector = RoutineMetricsCollector(config)

    def retrieve_relevant_tasks(
        self, pet: Pet, task_type: Optional[TaskType] = None, status: Optional[TaskStatus] = None
    ) -> list[Task]:
        """Retrieve tasks matching optional filters."""
        tasks = pet.tasks

        if task_type:
            tasks = [t for t in tasks if t.type == task_type]

        if status:
            tasks = [t for t in tasks if t.status == status]

        return sorted(tasks, key=lambda t: t.due_at, reverse=True)

    def retrieve_recent_history(self, pet: Pet, days: int = 30) -> list[Task]:
        """Retrieve tasks from the last N days."""
        cutoff = datetime.now() - timedelta(days=days)
        return [t for t in pet.tasks if t.due_at >= cutoff]

    def retrieve_routine_snapshot(self, pet: Pet) -> dict[str, any]:
        """Build comprehensive context about pet's routine."""
        now = datetime.now()
        metrics = self.metrics_collector.collect_all_metrics(pet, now)

        pending_tasks = self.retrieve_relevant_tasks(pet, status=TaskStatus.PENDING)
        overdue_tasks = [t for t in pending_tasks if t.is_overdue(now)]
        completed_tasks = self.retrieve_relevant_tasks(pet, status=TaskStatus.COMPLETED)

        return {
            "pet_id": pet.pet_id,
            "pet_name": pet.name,
            "species": pet.species,
            "age": pet.age,
            "metrics": metrics,
            "pending_count": len(pending_tasks),
            "overdue_count": len(overdue_tasks),
            "completed_count": len(completed_tasks),
            "total_tasks": len(pet.tasks),
            "retrieved_at": now,
        }


class StateOfMindEvaluator:
    """Evaluates pet's emotional and health state based on care metrics."""

    def __init__(self, config: BehaviorConfig):
        """Initialize with behavior configuration."""
        self.config = config

    def calculate_activity_score(self, metrics: dict[TaskType, RoutineMetric]) -> float:
        """Score based on walk and playtime metrics."""
        walk_metric = metrics.get(TaskType.WALKING)
        playtime_metric = metrics.get(TaskType.PLAYTIME)

        walk_score = walk_metric.average_completion_rate * 100 if walk_metric else 0
        playtime_score = playtime_metric.average_completion_rate * 100 if playtime_metric else 0

        weighted = (walk_score * self.config.walk_importance) + (
            playtime_score * self.config.playtime_enrichment
        )
        return min(100, weighted * 2)  # Scale up

    def calculate_health_score(self, metrics: dict[TaskType, RoutineMetric]) -> float:
        """Score based on medication and vet appointment compliance."""
        med_metric = metrics.get(TaskType.MEDICATION)
        vet_metric = metrics.get(TaskType.VET_APPOINTMENT)

        med_score = med_metric.average_completion_rate * 100 if med_metric else 50
        vet_score = vet_metric.average_completion_rate * 100 if vet_metric else 50

        weighted = (med_score * self.config.medication_compliance) + (
            vet_score * self.config.vet_appointment_impact
        )
        return min(100, weighted * 2)

    def calculate_wellness_score(
        self, metrics: dict[TaskType, RoutineMetric], now: datetime
    ) -> float:
        """Calculate overall wellness score (0-100)."""
        if not metrics:
            return 50.0

        # Base score from all task completions
        total_weight = 0.0
        weighted_score = 0.0

        # Walking
        walk_metric = metrics.get(TaskType.WALKING)
        if walk_metric and walk_metric.total_tasks > 0:
            score = walk_metric.average_completion_rate * 100
            weighted_score += score * self.config.walk_importance
            total_weight += self.config.walk_importance

        # Feeding
        feed_metric = metrics.get(TaskType.FEEDING)
        if feed_metric and feed_metric.total_tasks > 0:
            score = feed_metric.average_completion_rate * 100
            weighted_score += score * self.config.feeding_consistency
            total_weight += self.config.feeding_consistency

        # Medication
        med_metric = metrics.get(TaskType.MEDICATION)
        if med_metric and med_metric.total_tasks > 0:
            score = med_metric.average_completion_rate * 100
            weighted_score += score * self.config.medication_compliance
            total_weight += self.config.medication_compliance

        # Vet appointments
        vet_metric = metrics.get(TaskType.VET_APPOINTMENT)
        if vet_metric and vet_metric.total_tasks > 0:
            score = vet_metric.average_completion_rate * 100
            weighted_score += score * self.config.vet_appointment_impact
            total_weight += self.config.vet_appointment_impact

        # Playtime
        play_metric = metrics.get(TaskType.PLAYTIME)
        if play_metric and play_metric.total_tasks > 0:
            score = play_metric.average_completion_rate * 100
            weighted_score += score * self.config.playtime_enrichment
            total_weight += self.config.playtime_enrichment

        if total_weight == 0:
            return 50.0

        base_score = weighted_score / total_weight

        # Apply stress penalties for overdue tasks
        total_overdue = sum(m.overdue_tasks for m in metrics.values())
        stress_penalty = total_overdue * self.config.missed_task_penalty * self.config.stress_sensitivity
        final_score = base_score - stress_penalty

        return max(0.0, min(100.0, final_score))

    def mood_from_score(self, score: float) -> MoodLevel:
        """Map wellness score to mood level."""
        if score >= 80:
            return MoodLevel.EXCELLENT
        elif score >= 65:
            return MoodLevel.HAPPY
        elif score >= 50:
            return MoodLevel.CONTENT
        elif score >= 35:
            return MoodLevel.ANXIOUS
        else:
            return MoodLevel.DISTRESSED

    def generate_alerts(
        self, pet: Pet, metrics: dict[TaskType, RoutineMetric], now: datetime
    ) -> list[str]:
        """Generate alerts for concerning patterns."""
        alerts = []

        # Medication compliance
        if self.config.enable_medication_alerts:
            med_metric = metrics.get(TaskType.MEDICATION)
            if med_metric and med_metric.total_tasks > 0:
                if med_metric.overdue_tasks > 0:
                    alerts.append(
                        f"⚠️ {med_metric.overdue_tasks} medication task(s) overdue - "
                        f"critical for {pet.name}'s health"
                    )
                elif med_metric.average_completion_rate < 0.8:
                    alerts.append(
                        f"Medication compliance is low ({med_metric.average_completion_rate*100:.0f}%) - "
                        f"establish reminder system"
                    )

        # Routine consistency
        if self.config.enable_routine_consistency_checks:
            walk_metric = metrics.get(TaskType.WALKING)
            if walk_metric and walk_metric.total_tasks > 0:
                if walk_metric.consistency_score < 0.6:
                    alerts.append(
                        f"Walk schedule is inconsistent - {pet.name} may be experiencing "
                        f"anxiety from unpredictable routine"
                    )

        # Missing enrichment
        if self.config.enable_enrichment_tracking:
            play_metric = metrics.get(TaskType.PLAYTIME)
            if play_metric and play_metric.total_tasks == 0:
                alerts.append(
                    f"No playtime/enrichment activities recorded - "
                    f"consider adding mental stimulation for {pet.name}"
                )

        return alerts

    def generate_recommendations(
        self, pet: Pet, metrics: dict[TaskType, RoutineMetric], score: float
    ) -> list[str]:
        """Generate actionable recommendations."""
        recommendations = []

        walk_metric = metrics.get(TaskType.WALKING)
        if walk_metric and walk_metric.average_completion_rate < 0.7:
            recommendations.append(
                f"Increase walk frequency or consistency - daily walks recommended for {pet.name}'s mood"
            )

        play_metric = metrics.get(TaskType.PLAYTIME)
        if play_metric and play_metric.average_completion_rate < 0.5:
            recommendations.append(
                f"Add more enrichment/playtime activities - mental stimulation improves {pet.name}'s well-being"
            )

        feed_metric = metrics.get(TaskType.FEEDING)
        if feed_metric and feed_metric.consistency_score < 0.7:
            recommendations.append(
                f"Establish consistent feeding times - helps regulate {pet.name}'s mood and digestion"
            )

        if score < 50:
            recommendations.append(
                f"Overall care consistency needs improvement - create a daily care schedule for {pet.name}"
            )

        if not recommendations:
            recommendations.append(f"Great job! Keep up the consistent care routine for {pet.name} 🎉")

        return recommendations


class RAGPetWellnessSystem:
    """Main RAG system coordinating retrieval, analysis, and evaluation."""

    def __init__(self, config: Optional[BehaviorConfig] = None):
        """Initialize the RAG system with optional custom config."""
        self.config = config or BehaviorConfig()
        self.state_analyzer = PetStateAnalyzer(self.config)
        self.evaluator = StateOfMindEvaluator(self.config)

    def analyze_pet_wellness(self, pet: Pet, now: Optional[datetime] = None) -> PetWellnessReport:
        """Analyze complete pet wellness and generate report."""
        now = now or datetime.now()

        # Retrieval phase: gather all relevant task data
        routine_snapshot = self.state_analyzer.retrieve_routine_snapshot(pet)
        metrics = routine_snapshot["metrics"]

        # Evaluation phase: calculate scores
        wellness_score = self.evaluator.calculate_wellness_score(metrics, now)
        health_score = self.evaluator.calculate_health_score(metrics)
        activity_score = self.evaluator.calculate_activity_score(metrics)

        # Determine health status more precisely
        if health_score >= 80:
            health_status = HealthStatus.EXCELLENT
        elif health_score >= 70:
            health_status = HealthStatus.GOOD
        elif health_score >= 50:
            health_status = HealthStatus.FAIR
        else:
            health_status = HealthStatus.CONCERNING

        # Determine mood
        mood_level = self.evaluator.mood_from_score(wellness_score)

        # Calculate routine consistency
        consistency_scores = [m.consistency_score for m in metrics.values() if m.total_tasks > 0]
        routine_consistency = (sum(consistency_scores) / len(consistency_scores) * 100) if consistency_scores else 0

        # Calculate confidence score
        confidence_score, confidence_factors = self._calculate_confidence_score(metrics, now)

        # Generate alerts and recommendations
        alerts = self.evaluator.generate_alerts(pet, metrics, now)
        recommendations = self.evaluator.generate_recommendations(pet, metrics, wellness_score)

        # Compile report
        report = PetWellnessReport(
            pet_id=pet.pet_id,
            pet_name=pet.name,
            mood_level=mood_level,
            mood_score=wellness_score,
            health_status=health_status,
            health_score=health_score,
            routine_consistency=routine_consistency,
            confidence_score=confidence_score,
            confidence_factors=confidence_factors,
            metrics_by_type=metrics,
            alerts=alerts,
            recommendations=recommendations,
            analyzed_at=now,
        )

        return report

    def _calculate_confidence_score(self, metrics: dict[TaskType, RoutineMetric], now: datetime) -> tuple[float, dict[str, float]]:
        """Calculate confidence score based on data quality and quantity.

        Returns:
            tuple: (overall_confidence_score, confidence_factors_dict)
        """
        factors = {}

        # Factor 1: Data volume (more tasks = higher confidence)
        total_tasks = sum(m.total_tasks for m in metrics.values())
        data_volume_score = min(100, total_tasks * 5)  # 20 tasks = 100% confidence
        factors["data_volume"] = data_volume_score

        # Factor 2: Data recency (recent completions = higher confidence)
        recent_completions = sum(1 for m in metrics.values()
                                if m.last_completed_at and (now - m.last_completed_at).days <= 30)
        recency_score = min(100, recent_completions * 20)  # Recent data in 5+ categories = 100%
        factors["data_recency"] = recency_score

        # Factor 3: Data completeness (coverage across care categories)
        categories_with_data = sum(1 for m in metrics.values() if m.total_tasks > 0)
        completeness_score = (categories_with_data / len(TaskType)) * 100
        factors["data_completeness"] = completeness_score

        # Factor 4: Data consistency (regular completion patterns)
        consistency_scores = [m.consistency_score for m in metrics.values() if m.total_tasks > 0]
        avg_consistency = sum(consistency_scores) / len(consistency_scores) if consistency_scores else 0
        consistency_confidence = avg_consistency * 100
        factors["data_consistency"] = consistency_confidence

        # Factor 5: Critical care coverage (medication, vet, feeding)
        critical_categories = [TaskType.MEDICATION, TaskType.VET_APPOINTMENT, TaskType.FEEDING]
        critical_coverage = sum(1 for cat in critical_categories
                               if cat in metrics and metrics[cat].total_tasks > 0)
        critical_score = (critical_coverage / len(critical_categories)) * 100
        factors["critical_care_coverage"] = critical_score

        # Weighted overall confidence score
        weights = {
            "data_volume": 0.2,
            "data_recency": 0.25,
            "data_completeness": 0.15,
            "data_consistency": 0.25,
            "critical_care_coverage": 0.15,
        }

        overall_score = sum(factors[key] * weights[key] for key in factors.keys())

        return overall_score, factors

    def update_config(self, new_config: BehaviorConfig) -> None:
        """Update behavior configuration for different analysis profiles."""
        self.config = new_config
        self.state_analyzer = PetStateAnalyzer(new_config)
        self.evaluator = StateOfMindEvaluator(new_config)

    def get_config(self) -> BehaviorConfig:
        """Get current behavior configuration."""
        return self.config

"""
Shared Underwriting Agent Schemas.

Defines strongly typed Pydantic v2 models for health metrics, patient profiles,
policy rules, premium outcomes, and inter-agent I/O contracts.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


# =============================================================================
# ENUMS
# =============================================================================


class RiskLevel(str, Enum):
    """Underwriting risk classification levels."""

    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    VERY_HIGH = "very_high"
    DECLINE = "decline"


class DataQualityLevel(str, Enum):
    """Data completeness and reliability levels."""

    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    INSUFFICIENT = "insufficient"


class DecisionStatus(str, Enum):
    """Final underwriting decision statuses."""

    APPROVED = "approved"
    APPROVED_WITH_ADJUSTMENT = "approved_with_adjustment"
    REFERRED = "referred"
    DECLINED = "declined"
    PENDING_INFO = "pending_info"


# =============================================================================
# HEALTH METRICS SCHEMAS
# =============================================================================


class ActivityMetrics(BaseModel):
    """Physical activity telemetry summary."""

    daily_steps_avg: Optional[int] = Field(default=None, ge=0, le=100000)
    daily_active_minutes_avg: Optional[int] = Field(default=None, ge=0, le=1440)
    daily_calories_burned_avg: Optional[int] = Field(default=None, ge=0)
    weekly_exercise_sessions: Optional[int] = Field(default=None, ge=0, le=50)
    days_with_data: int = Field(default=0, ge=0)
    measurement_period_days: int = Field(default=90, ge=1)
    last_recorded_date: Optional[date] = None
    trend_6mo: Optional[str] = None


class HeartRateMetrics(BaseModel):
    """Cardiovascular heart rate and HRV telemetry summary."""

    resting_hr_avg: Optional[int] = Field(default=None, ge=30, le=180)
    resting_hr_min: Optional[int] = Field(default=None, ge=25, le=180)
    resting_hr_max: Optional[int] = Field(default=None, ge=30, le=220)
    hrv_avg_ms: Optional[float] = Field(default=None, ge=0.0, le=300.0)
    elevated_hr_events: Optional[int] = Field(default=0, ge=0)
    irregular_rhythm_events: Optional[int] = Field(default=0, ge=0)
    days_with_data: int = Field(default=0, ge=0)
    measurement_period_days: int = Field(default=90, ge=1)
    last_recorded_date: Optional[date] = None


class SleepMetrics(BaseModel):
    """Sleep duration and stage quality telemetry summary."""

    avg_sleep_duration_hours: Optional[float] = Field(default=None, ge=0.0, le=24.0)
    avg_time_to_sleep_minutes: Optional[int] = Field(default=None, ge=0, le=300)
    sleep_efficiency_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    deep_sleep_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    rem_sleep_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    light_sleep_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    avg_awakenings_per_night: Optional[float] = Field(default=None, ge=0.0)
    nights_with_data: int = Field(default=0, ge=0)
    measurement_period_days: int = Field(default=90, ge=1)
    last_recorded_date: Optional[date] = None
    sleep_consistency_variance_hours: Optional[float] = Field(default=None, ge=0.0)


class FitnessMetrics(BaseModel):
    """Cardiorespiratory fitness metrics (Apple HealthKit extended)."""

    vo2_max: Optional[float] = Field(default=None, ge=5.0, le=100.0)
    vo2_max_readings: int = Field(default=0, ge=0)
    cardio_fitness_level: Optional[str] = None


class MobilityMetrics(BaseModel):
    """Walking speed and steadiness metrics (Apple HealthKit extended)."""

    walking_speed_avg: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    walking_steadiness: Optional[str] = None
    double_support_time_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)


class ExerciseMetrics(BaseModel):
    """Structured workout summary (Apple HealthKit extended)."""

    workout_frequency_weekly: Optional[int] = Field(default=None, ge=0)
    workout_avg_duration_minutes: Optional[int] = Field(default=None, ge=0)
    workout_types: List[str] = Field(default_factory=list)


class BodyMetrics(BaseModel):
    """Body composition metrics (Apple HealthKit extended)."""

    bmi: Optional[float] = Field(default=None, ge=10.0, le=80.0)
    bmi_trend: Optional[str] = None
    weight_kg: Optional[float] = Field(default=None, ge=20.0, le=350.0)
    height_cm: Optional[float] = Field(default=None, ge=50.0, le=275.0)


class HealthTrends(BaseModel):
    """Longitudinal trend indicators across health categories."""

    activity_trend_weekly: Optional[str] = "stable"
    activity_trend_monthly: Optional[str] = "stable"
    resting_hr_trend_weekly: Optional[str] = "stable"
    resting_hr_trend_monthly: Optional[str] = "stable"
    sleep_quality_trend_weekly: Optional[str] = "stable"
    sleep_quality_trend_monthly: Optional[str] = "stable"
    overall_health_trajectory: Optional[str] = "neutral"
    significant_changes: List[str] = Field(default_factory=list)


class HealthMetrics(BaseModel):
    """Top-level health telemetry bundle consumed by underwriting agents."""

    model_config = ConfigDict(extra="allow")

    patient_id: str
    data_source: str = "medical-mcp-simulator (simulated)"
    collection_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    activity: Optional[ActivityMetrics] = None
    heart_rate: Optional[HeartRateMetrics] = None
    sleep: Optional[SleepMetrics] = None
    trends: Optional[HealthTrends] = None
    consent_verified: bool = True
    data_anonymized: bool = True


# =============================================================================
# PATIENT PROFILE SCHEMAS
# =============================================================================


class PatientDemographics(BaseModel):
    """Applicant demographic attributes."""

    age: int = Field(..., ge=18, le=120)
    biological_sex: str = "unknown"
    state_region: Optional[str] = None


class MedicalHistory(BaseModel):
    """Applicant medical history and biometric summary."""

    has_diabetes: bool = False
    has_hypertension: bool = False
    has_heart_disease: bool = False
    has_cancer_history: bool = False
    smoker_status: str = "never"
    alcohol_use: str = "none"
    bmi: Optional[float] = Field(default=None, ge=10.0, le=80.0)
    height_cm: Optional[float] = Field(default=None, ge=50.0, le=275.0)
    weight_kg: Optional[float] = Field(default=None, ge=20.0, le=350.0)
    family_history_heart_disease: bool = False
    family_history_cancer: bool = False
    family_history_diabetes: bool = False


class PatientProfile(BaseModel):
    """Complete applicant underwriting profile."""

    patient_id: str
    demographics: PatientDemographics
    medical_history: MedicalHistory = Field(default_factory=MedicalHistory)
    policy_type_requested: str = "term_life"
    coverage_amount_requested: float = Field(default=500000.0, ge=0.0)
    profile_created_date: Optional[date] = None


# =============================================================================
# POLICY RULE SCHEMAS
# =============================================================================


class RiskThreshold(BaseModel):
    """Quantitative metric threshold for a policy rule."""

    metric_name: str
    low_risk_max: Optional[float] = None
    moderate_risk_max: Optional[float] = None
    high_risk_max: Optional[float] = None
    unit: str = ""
    direction: str = "lower_is_better"


class PolicyRule(BaseModel):
    """Underwriting policy rule definition."""

    rule_id: str
    rule_name: str
    description: str
    category: str
    condition_expression: str
    risk_impact: RiskLevel
    premium_adjustment_pct: Optional[float] = Field(default=None, ge=-50.0, le=200.0)
    thresholds: List[RiskThreshold] = Field(default_factory=list)
    is_mandatory: bool = False
    regulatory_reference: Optional[str] = None
    effective_date: date


class PolicyRuleSet(BaseModel):
    """Collection of underwriting policy rules."""

    rule_set_id: str
    rule_set_name: str
    policy_type: str = "term_life"
    version: str = "1.0"
    effective_date: date
    risk_aggregation_method: str = "highest"
    max_premium_adjustment_pct: float = Field(default=200.0, ge=0.0, le=500.0)
    rules: List[PolicyRule] = Field(default_factory=list)


# =============================================================================
# PREMIUM OUTCOME & DECISION SCHEMAS
# =============================================================================


class PremiumAdjustment(BaseModel):
    """Premium loading/discount calculation output."""

    base_premium_annual: float = Field(..., ge=0.0)
    adjustment_percentage: float = Field(..., ge=-50.0, le=200.0)
    adjusted_premium_annual: float = Field(..., ge=0.0)
    adjustment_factors: Dict[str, float] = Field(default_factory=dict)
    triggered_rule_ids: List[str] = Field(default_factory=list)
    adjustment_reasons: List[str] = Field(default_factory=list)


class UnderwritingDecision(BaseModel):
    """Structured underwriting decision passed to communication/audit layers."""

    decision_id: str
    patient_id: str
    status: DecisionStatus
    risk_level: RiskLevel
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    data_quality_level: DataQualityLevel
    decision_rationale: str
    premium_adjustment: Optional[PremiumAdjustment] = None
    key_risk_factors: List[str] = Field(default_factory=list)
    regulatory_compliant: bool = True
    bias_check_passed: bool = True


class PremiumOutcome(BaseModel):
    """Expected underwriting test outcome specification."""

    test_case_id: str
    patient_id: str
    expected_risk_level: RiskLevel
    expected_decision_status: DecisionStatus
    expected_premium_adjustment_pct_min: float
    expected_premium_adjustment_pct_max: float
    must_trigger_rules: List[str] = Field(default_factory=list)
    test_description: str = ""


# =============================================================================
# AGENT I/O SCHEMAS
# =============================================================================


class RiskIndicator(BaseModel):
    """Health risk signal identified by HealthDataAnalysisAgent."""

    indicator_id: str
    category: str
    indicator_name: str
    risk_level: RiskLevel
    confidence: float = Field(..., ge=0.0, le=1.0)
    metric_value: Optional[float] = None
    metric_unit: Optional[str] = None
    threshold_exceeded: Optional[str] = None
    explanation: str


class QualityFlag(BaseModel):
    """Data completeness, freshness, or consistency flag."""

    flag_id: str
    flag_type: str
    severity: str
    affected_metric: str
    description: str
    confidence_impact: float = Field(..., ge=-1.0, le=0.0)


class BiasFlag(BaseModel):
    """Fairness or demographic disparity flag."""

    flag_id: str
    bias_type: str
    severity: str
    description: str
    mitigation_applied: bool = False
    mitigation_notes: Optional[str] = None
    blocks_decision: bool = False

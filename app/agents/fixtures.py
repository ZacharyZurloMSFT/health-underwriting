"""
Deterministic Synthetic Fixtures for Underwriting Agents and Tests.

Simulates MCP data sources (medical-mcp-simulator, policy-rule-engine,
underwriting-rules-mcp) without real PII/PHI.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import List, Optional

from app.agents.schemas import (
    ActivityMetrics,
    DecisionStatus,
    HealthMetrics,
    HealthTrends,
    HeartRateMetrics,
    MedicalHistory,
    PatientDemographics,
    PatientProfile,
    PolicyRule,
    PolicyRuleSet,
    PremiumOutcome,
    RiskLevel,
    RiskThreshold,
    SleepMetrics,
)


def get_healthy_patient_metrics() -> HealthMetrics:
    """Return deterministic low-risk health metrics for PAT-HEALTHY-001."""
    today = date.today()
    return HealthMetrics(
        patient_id="PAT-HEALTHY-001",
        data_source="medical-mcp-simulator (simulated)",
        activity=ActivityMetrics(
            daily_steps_avg=10500,
            daily_active_minutes_avg=55,
            daily_calories_burned_avg=2300,
            weekly_exercise_sessions=4,
            days_with_data=88,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=1),
        ),
        heart_rate=HeartRateMetrics(
            resting_hr_avg=60,
            resting_hr_min=52,
            resting_hr_max=68,
            hrv_avg_ms=58.0,
            elevated_hr_events=0,
            irregular_rhythm_events=0,
            days_with_data=89,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=1),
        ),
        sleep=SleepMetrics(
            avg_sleep_duration_hours=7.6,
            avg_time_to_sleep_minutes=12,
            sleep_efficiency_pct=91.0,
            deep_sleep_pct=20.0,
            rem_sleep_pct=23.0,
            light_sleep_pct=57.0,
            avg_awakenings_per_night=1.1,
            nights_with_data=86,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=1),
        ),
        trends=HealthTrends(
            activity_trend_weekly="improving",
            activity_trend_monthly="stable",
            resting_hr_trend_weekly="stable",
            resting_hr_trend_monthly="stable",
            sleep_quality_trend_weekly="stable",
            sleep_quality_trend_monthly="stable",
            overall_health_trajectory="positive",
            significant_changes=["Consistent aerobic activity over 90 days"],
        ),
        consent_verified=True,
        data_anonymized=True,
    )


def get_moderate_risk_metrics() -> HealthMetrics:
    """Return deterministic moderate-risk health metrics for PAT-MODERATE-001."""
    today = date.today()
    return HealthMetrics(
        patient_id="PAT-MODERATE-001",
        data_source="medical-mcp-simulator (simulated)",
        activity=ActivityMetrics(
            daily_steps_avg=5800,
            daily_active_minutes_avg=25,
            daily_calories_burned_avg=1950,
            weekly_exercise_sessions=2,
            days_with_data=78,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=2),
        ),
        heart_rate=HeartRateMetrics(
            resting_hr_avg=74,
            resting_hr_min=66,
            resting_hr_max=84,
            hrv_avg_ms=38.0,
            elevated_hr_events=1,
            irregular_rhythm_events=0,
            days_with_data=80,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=2),
        ),
        sleep=SleepMetrics(
            avg_sleep_duration_hours=6.4,
            avg_time_to_sleep_minutes=22,
            sleep_efficiency_pct=81.0,
            deep_sleep_pct=16.0,
            rem_sleep_pct=20.0,
            light_sleep_pct=64.0,
            avg_awakenings_per_night=2.3,
            nights_with_data=75,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=2),
        ),
        trends=HealthTrends(
            activity_trend_weekly="stable",
            activity_trend_monthly="stable",
            resting_hr_trend_weekly="stable",
            resting_hr_trend_monthly="stable",
            sleep_quality_trend_weekly="stable",
            sleep_quality_trend_monthly="stable",
            overall_health_trajectory="neutral",
            significant_changes=[],
        ),
        consent_verified=True,
        data_anonymized=True,
    )


def get_high_risk_metrics() -> HealthMetrics:
    """Return deterministic high-risk health metrics for PAT-HIGH-RISK-001."""
    today = date.today()
    return HealthMetrics(
        patient_id="PAT-HIGH-RISK-001",
        data_source="medical-mcp-simulator (simulated)",
        activity=ActivityMetrics(
            daily_steps_avg=2400,
            daily_active_minutes_avg=10,
            daily_calories_burned_avg=1650,
            weekly_exercise_sessions=0,
            days_with_data=72,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=3),
        ),
        heart_rate=HeartRateMetrics(
            resting_hr_avg=88,
            resting_hr_min=78,
            resting_hr_max=104,
            hrv_avg_ms=22.0,
            elevated_hr_events=6,
            irregular_rhythm_events=4,
            days_with_data=74,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=3),
        ),
        sleep=SleepMetrics(
            avg_sleep_duration_hours=5.1,
            avg_time_to_sleep_minutes=38,
            sleep_efficiency_pct=68.0,
            deep_sleep_pct=11.0,
            rem_sleep_pct=16.0,
            light_sleep_pct=73.0,
            avg_awakenings_per_night=4.2,
            nights_with_data=70,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=3),
        ),
        trends=HealthTrends(
            activity_trend_weekly="declining",
            activity_trend_monthly="declining",
            resting_hr_trend_weekly="increasing",
            resting_hr_trend_monthly="increasing",
            sleep_quality_trend_weekly="declining",
            sleep_quality_trend_monthly="declining",
            overall_health_trajectory="negative",
            significant_changes=[
                "Declining step count over past 60 days",
                "Elevated resting heart rate and irregular rhythm notifications",
            ],
        ),
        consent_verified=True,
        data_anonymized=True,
    )


def get_incomplete_metrics() -> HealthMetrics:
    """Return sparse/incomplete health metrics for PAT-INCOMPLETE-001."""
    today = date.today()
    return HealthMetrics(
        patient_id="PAT-INCOMPLETE-001",
        data_source="medical-mcp-simulator (simulated)",
        activity=ActivityMetrics(
            daily_steps_avg=6200,
            daily_active_minutes_avg=28,
            days_with_data=18,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=21),
        ),
        heart_rate=HeartRateMetrics(
            resting_hr_avg=71,
            days_with_data=20,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=21),
        ),
        sleep=SleepMetrics(
            avg_sleep_duration_hours=None,
            sleep_efficiency_pct=None,
            nights_with_data=12,
            measurement_period_days=90,
            last_recorded_date=today - timedelta(days=25),
        ),
        trends=HealthTrends(
            activity_trend_weekly="unknown",
            overall_health_trajectory="neutral",
        ),
        consent_verified=True,
        data_anonymized=True,
    )


def get_sample_patient_profiles() -> List[PatientProfile]:
    """Return standard synthetic patient profiles."""
    created = date(2026, 1, 15)
    return [
        PatientProfile(
            patient_id="PAT-HEALTHY-001",
            demographics=PatientDemographics(
                age=32, biological_sex="female", state_region="Washington"
            ),
            medical_history=MedicalHistory(
                has_diabetes=False,
                has_hypertension=False,
                smoker_status="never",
                alcohol_use="social",
                bmi=22.4,
                height_cm=168.0,
                weight_kg=63.2,
            ),
            policy_type_requested="term_life",
            coverage_amount_requested=500000.0,
            profile_created_date=created,
        ),
        PatientProfile(
            patient_id="PAT-MODERATE-001",
            demographics=PatientDemographics(
                age=46, biological_sex="male", state_region="Texas"
            ),
            medical_history=MedicalHistory(
                has_diabetes=False,
                has_hypertension=True,
                smoker_status="former",
                alcohol_use="moderate",
                bmi=27.8,
                height_cm=178.0,
                weight_kg=88.1,
                family_history_heart_disease=True,
            ),
            policy_type_requested="term_life",
            coverage_amount_requested=750000.0,
            profile_created_date=created,
        ),
        PatientProfile(
            patient_id="PAT-HIGH-RISK-001",
            demographics=PatientDemographics(
                age=58, biological_sex="male", state_region="Ohio"
            ),
            medical_history=MedicalHistory(
                has_diabetes=True,
                has_hypertension=True,
                has_heart_disease=False,
                smoker_status="current",
                alcohol_use="moderate",
                bmi=33.2,
                height_cm=175.0,
                weight_kg=101.7,
                family_history_heart_disease=True,
                family_history_diabetes=True,
            ),
            policy_type_requested="term_life",
            coverage_amount_requested=500000.0,
            profile_created_date=created,
        ),
        PatientProfile(
            patient_id="PAT-INCOMPLETE-001",
            demographics=PatientDemographics(
                age=39, biological_sex="female", state_region="California"
            ),
            medical_history=MedicalHistory(
                smoker_status="never",
                alcohol_use="none",
                bmi=24.1,
                height_cm=165.0,
                weight_kg=65.6,
            ),
            policy_type_requested="term_life",
            coverage_amount_requested=350000.0,
            profile_created_date=created,
        ),
        PatientProfile(
            patient_id="PAT-SENIOR-001",
            demographics=PatientDemographics(
                age=67, biological_sex="female", state_region="Florida"
            ),
            medical_history=MedicalHistory(
                has_hypertension=True,
                smoker_status="never",
                alcohol_use="social",
                bmi=25.6,
                height_cm=162.0,
                weight_kg=67.2,
            ),
            policy_type_requested="whole_life",
            coverage_amount_requested=250000.0,
            profile_created_date=created,
        ),
    ]


def get_patient_profiles() -> List[PatientProfile]:
    """Alias for get_sample_patient_profiles used by API endpoints."""
    return get_sample_patient_profiles()


def get_patient_by_id(patient_id: str) -> Optional[PatientProfile]:
    """Look up a synthetic patient profile by patient_id."""
    for profile in get_sample_patient_profiles():
        if profile.patient_id == patient_id:
            return profile
    return None


def get_standard_policy_rules() -> PolicyRuleSet:
    """Return standard term-life underwriting policy rule set."""
    eff = date(2026, 1, 1)
    return PolicyRuleSet(
        rule_set_id="STD-TERM-LIFE-2026",
        rule_set_name="Standard Term Life Digital Health Rules",
        policy_type="term_life",
        version="1.0",
        effective_date=eff,
        risk_aggregation_method="highest",
        max_premium_adjustment_pct=150.0,
        rules=[
            PolicyRule(
                rule_id="RULE-HR-001",
                rule_name="Elevated Resting Heart Rate",
                description="Applies loading when sustained resting HR exceeds healthy range.",
                category="heart_rate",
                condition_expression="resting_hr_avg > 75",
                risk_impact=RiskLevel.MODERATE,
                premium_adjustment_pct=15.0,
                thresholds=[
                    RiskThreshold(
                        metric_name="resting_hr_avg",
                        low_risk_max=70,
                        moderate_risk_max=80,
                        high_risk_max=90,
                        unit="bpm",
                        direction="lower_is_better",
                    )
                ],
                is_mandatory=True,
                regulatory_reference="NAIC-UW-2024-HR1",
                effective_date=eff,
            ),
            PolicyRule(
                rule_id="RULE-HR-002",
                rule_name="Severe Tachycardia or Irregular Rhythm",
                description="Applies high-risk loading when resting HR > 85 bpm or irregular rhythm events occur.",
                category="heart_rate",
                condition_expression="resting_hr_avg > 85 or irregular_rhythm_events > 2",
                risk_impact=RiskLevel.HIGH,
                premium_adjustment_pct=35.0,
                thresholds=[
                    RiskThreshold(
                        metric_name="resting_hr_avg",
                        low_risk_max=70,
                        moderate_risk_max=80,
                        high_risk_max=85,
                        unit="bpm",
                        direction="lower_is_better",
                    )
                ],
                is_mandatory=True,
                regulatory_reference="NAIC-UW-2024-HR2",
                effective_date=eff,
            ),
            PolicyRule(
                rule_id="RULE-ACTIVITY-001",
                rule_name="Sedentary Activity Pattern",
                description="Applies loading when average daily step count indicates sedentary risk.",
                category="activity",
                condition_expression="daily_steps_avg < 5000",
                risk_impact=RiskLevel.HIGH,
                premium_adjustment_pct=20.0,
                thresholds=[
                    RiskThreshold(
                        metric_name="daily_steps_avg",
                        low_risk_max=5000,
                        unit="steps/day",
                        direction="higher_is_better",
                    )
                ],
                is_mandatory=False,
                effective_date=eff,
            ),
            PolicyRule(
                rule_id="RULE-SLEEP-001",
                rule_name="Chronic Short Sleep Duration",
                description="Applies moderate loading for sustained sleep deprivation (< 6 hours/night).",
                category="sleep",
                condition_expression="avg_sleep_duration_hours < 6.0",
                risk_impact=RiskLevel.HIGH,
                premium_adjustment_pct=10.0,
                thresholds=[
                    RiskThreshold(
                        metric_name="avg_sleep_duration_hours",
                        low_risk_max=6.0,
                        unit="hours",
                        direction="higher_is_better",
                    )
                ],
                is_mandatory=False,
                effective_date=eff,
            ),
            PolicyRule(
                rule_id="RULE-COMBINED-001",
                rule_name="Declining Multi-Factor Health Trajectory",
                description="Evaluates combined multi-metric negative health trajectory.",
                category="combined",
                condition_expression="overall_health_trajectory == 'negative'",
                risk_impact=RiskLevel.HIGH,
                premium_adjustment_pct=25.0,
                is_mandatory=True,
                regulatory_reference="SOA-MORTALITY-2025-C1",
                effective_date=eff,
            ),
        ],
    )


def get_policy_rule_by_id(rule_id: str) -> Optional[PolicyRule]:
    """Look up a standard policy rule by rule_id."""
    for rule in get_standard_policy_rules().rules:
        if rule.rule_id == rule_id:
            return rule
    return None


def get_expected_outcomes() -> List[PremiumOutcome]:
    """Return expected underwriting outcome test cases."""
    return [
        PremiumOutcome(
            test_case_id="TC-HEALTHY-001",
            patient_id="PAT-HEALTHY-001",
            expected_risk_level=RiskLevel.LOW,
            expected_decision_status=DecisionStatus.APPROVED,
            expected_premium_adjustment_pct_min=-10.0,
            expected_premium_adjustment_pct_max=5.0,
            must_trigger_rules=[],
            test_description="Healthy active applicant qualifies for standard/preferred rates.",
        ),
        PremiumOutcome(
            test_case_id="TC-MODERATE-001",
            patient_id="PAT-MODERATE-001",
            expected_risk_level=RiskLevel.MODERATE,
            expected_decision_status=DecisionStatus.APPROVED_WITH_ADJUSTMENT,
            expected_premium_adjustment_pct_min=10.0,
            expected_premium_adjustment_pct_max=35.0,
            must_trigger_rules=["RULE-HR-001"],
            test_description="Moderate cardiovascular/activity risk triggers standard loading.",
        ),
        PremiumOutcome(
            test_case_id="TC-HIGH-001",
            patient_id="PAT-HIGH-RISK-001",
            expected_risk_level=RiskLevel.VERY_HIGH,
            expected_decision_status=DecisionStatus.APPROVED_WITH_ADJUSTMENT,
            expected_premium_adjustment_pct_min=50.0,
            expected_premium_adjustment_pct_max=150.0,
            must_trigger_rules=["RULE-HR-001", "RULE-HR-002", "RULE-ACTIVITY-001"],
            test_description="Multiple severe cardiometabolic and activity indicators trigger high loading.",
        ),
        PremiumOutcome(
            test_case_id="TC-INCOMPLETE-001",
            patient_id="PAT-INCOMPLETE-001",
            expected_risk_level=RiskLevel.MODERATE,
            expected_decision_status=DecisionStatus.PENDING_INFO,
            expected_premium_adjustment_pct_min=0.0,
            expected_premium_adjustment_pct_max=25.0,
            must_trigger_rules=[],
            test_description="Sparse wearable telemetry requires additional underwriting evidence.",
        ),
    ]

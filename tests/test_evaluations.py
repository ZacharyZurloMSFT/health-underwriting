"""
Tests for Azure AI Foundry Evaluations Integration

Tests the local evaluation service, its serialized results, and feature flags.

Run with: pytest tests/test_evaluations.py -v
"""

import pytest


class TestEvaluationConfiguration:
    """Tests for evaluation configuration and feature flag."""
    
    def test_evaluation_disabled_by_default(self, monkeypatch):
        """Evaluations should be disabled when env var is not set."""
        monkeypatch.delenv("FOUNDRY_EVALUATIONS_ENABLED", raising=False)
        
        from app.agents.evaluations import is_evaluations_enabled
        assert is_evaluations_enabled() is False
    
    def test_evaluation_enabled_with_flag(self, monkeypatch):
        """Evaluations should be enabled when env var is 'true'."""
        monkeypatch.setenv("FOUNDRY_EVALUATIONS_ENABLED", "true")
        from app.agents.evaluations import is_evaluations_enabled

        assert is_evaluations_enabled() is True


class TestAgentEvaluationResult:
    """Tests for AgentEvaluationResult schema."""
    
    def test_create_evaluation_result(self):
        """Should create evaluation result with metrics."""
        from app.agents.evaluations import (
            AgentEvaluationResult,
            MetricScore,
            EvaluationStatus,
        )
        
        result = AgentEvaluationResult(
            agent_id="HealthDataAnalysisAgent",
            status=EvaluationStatus.COMPLETED,
            metrics=[
                MetricScore(
                    metric_name="groundedness",
                    score=4.0,
                    threshold=3.0,
                    passed=True,
                    reason="Response is well grounded in context"
                ),
                MetricScore(
                    metric_name="coherence",
                    score=3.5,
                    threshold=3.0,
                    passed=True,
                    reason="Logical flow is good"
                ),
            ],
            aggregate_score=3.75,
            passed=True,
        )
        
        assert result.agent_id == "HealthDataAnalysisAgent"
        assert result.status == EvaluationStatus.COMPLETED
        assert len(result.metrics) == 2
        assert result.aggregate_score == 3.75
        assert result.passed is True
    
    def test_evaluation_serialization_preserves_metrics(self):
        """Reports retain the metric breakdown and overall score."""
        from app.agents.evaluations import (
            AgentEvaluationResult,
            MetricScore,
            EvaluationStatus,
        )
        
        result = AgentEvaluationResult(
            agent_id="TestAgent",
            status=EvaluationStatus.COMPLETED,
            metrics=[
                MetricScore(metric_name="groundedness", score=4.0, threshold=3.0, passed=True),
                MetricScore(metric_name="relevance", score=3.5, threshold=3.0, passed=True),
            ],
            aggregate_score=3.75,
            passed=True,
            duration_ms=150.0,
        )
        
        report = result.model_dump(mode="json")
        assert report["status"] == "completed"
        assert {m["metric_name"]: m["score"] for m in report["metrics"]} == {
            "groundedness": 4.0, "relevance": 3.5,
        }
        assert report["overall_score"] == 3.75
        assert report["passed"] is True


class TestWorkflowEvaluationResult:
    """Tests for WorkflowEvaluationResult schema."""
    
    def test_workflow_evaluation_aggregate(self):
        """Should aggregate agent evaluations."""
        from app.agents.evaluations import (
            AgentEvaluationResult,
            WorkflowEvaluationResult,
            EvaluationStatus,
        )
        
        agent1 = AgentEvaluationResult(
            agent_id="Agent1",
            status=EvaluationStatus.COMPLETED,
            aggregate_score=4.0,
            passed=True,
        )
        
        agent2 = AgentEvaluationResult(
            agent_id="Agent2",
            status=EvaluationStatus.COMPLETED,
            aggregate_score=3.5,
            passed=True,
        )
        
        workflow = WorkflowEvaluationResult(
            workflow_id="test-workflow-123",
            status=EvaluationStatus.COMPLETED,
            agent_evaluations={"Agent1": agent1, "Agent2": agent2},
            aggregate_score=3.75,
            overall_passed=True,
        )
        
        assert workflow.workflow_id == "test-workflow-123"
        assert len(workflow.agent_evaluations) == 2
        assert workflow.aggregate_score == 3.75


class TestFoundryEvaluatorService:
    """Tests for FoundryEvaluatorService."""
    
    def test_service_disabled(self):
        """Service should skip evaluations when disabled."""
        from app.agents.evaluations import FoundryEvaluatorService

        service = FoundryEvaluatorService(enabled=False)
        
        assert service.enabled is False
    
    @pytest.mark.asyncio
    async def test_evaluate_agent_skipped_when_disabled(self):
        """Should skip evaluation when service is disabled."""
        from app.agents.evaluations import FoundryEvaluatorService, EvaluationStatus
        
        service = FoundryEvaluatorService(enabled=False)
        
        result = await service.evaluate_agent(
            agent_id="TestAgent",
            agent_input={"query": "test"},
            agent_output={"response": "test"},
        )
        
        assert result.status == EvaluationStatus.SKIPPED
        assert "disabled" in result.error_message.lower()
    
    @pytest.mark.asyncio
    async def test_evaluate_agent_no_config(self):
        """Should skip evaluation when no config for agent."""
        from app.agents.evaluations import FoundryEvaluatorService, EvaluationStatus
        
        service = FoundryEvaluatorService(enabled=True)
        # Mock initialization to pass
        service._initialized = True
        
        result = await service.evaluate_agent(
            agent_id="UnknownAgent",
            agent_input={"query": "test"},
            agent_output={"response": "test"},
        )
        
        assert result.status == EvaluationStatus.SKIPPED
        assert "no evaluation config" in result.error_message.lower()


class TestEvaluationIntegration:
    """Exercise the current local evaluation pipeline."""
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("output,expected_pass", [
        ({
            "summary": "The intake form documents a submitted applicant profile and a coverage request.",
            "risk_indicators": [{"name": "review required", "level": "moderate"}],
            "risk_level": "moderate",
        }, True),
        ({"summary": "Incomplete."}, False),
    ])
    async def test_local_evaluation_scores_complete_and_incomplete_output(self, output, expected_pass):
        from app.agents.evaluations import EvaluationStatus, FoundryEvaluatorService
        
        service = FoundryEvaluatorService(enabled=True)
        
        result = await service.evaluate_agent(
            agent_id="HealthDataAnalysisAgent",
            agent_input={"document_context": "Sample application"},
            agent_output=output,
        )
        
        assert result.status == EvaluationStatus.COMPLETED
        assert {metric.metric_name for metric in result.metrics} == {
            "completeness", "structure", "response_length",
        }
        assert result.passed is expected_pass
        assert result.aggregate_score == pytest.approx(sum(metric.score for metric in result.metrics) / 3)


class TestAgentEvaluationConfigs:
    """Tests for agent evaluation configurations."""
    
    def test_health_data_analysis_config(self):
        """HealthDataAnalysisAgent should have proper config."""
        from app.agents.evaluations import (
            AGENT_EVALUATION_CONFIGS,
            EvaluatorType,
        )
        
        config = AGENT_EVALUATION_CONFIGS.get("HealthDataAnalysisAgent")
        
        assert config is not None
        assert config.agent_id == "HealthDataAnalysisAgent"
        assert EvaluatorType.COMPLETENESS in config.evaluators
        assert EvaluatorType.STRUCTURE in config.evaluators
        assert {"summary", "risk_indicators"} <= set(config.expected_output_fields)
    
    def test_business_rules_config(self):
        """BusinessRulesValidationAgent should have proper config."""
        from app.agents.evaluations import (
            AGENT_EVALUATION_CONFIGS,
            EvaluatorType,
        )
        
        config = AGENT_EVALUATION_CONFIGS.get("BusinessRulesValidationAgent")
        
        assert config is not None
        assert EvaluatorType.COHERENCE in config.evaluators
        assert "approved" in config.expected_output_fields
    
    def test_communication_config(self):
        """CommunicationAgent should have proper config."""
        from app.agents.evaluations import (
            AGENT_EVALUATION_CONFIGS,
            EvaluatorType,
        )
        
        config = AGENT_EVALUATION_CONFIGS.get("CommunicationAgent")
        
        assert config is not None
        assert EvaluatorType.COHERENCE in config.evaluators
        assert {"underwriter_message", "customer_message"} == set(config.expected_output_fields)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

import uuid
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class MLFeatureVector(BaseModel):
    """
    Standardized feature vector consumed by XGBoost and scikit-learn predictors.
    """
    payment_amount: float
    currency: str
    payment_method: str
    failure_code: str
    customer_lifetime_success_rate: float = 0.0
    customer_total_transactions: int = 0
    attempt_hour_of_day: int = 0
    attempt_day_of_week: int = 0
    retry_count: int = 0
    additional_features: Dict[str, Any] = Field(default_factory=dict)


class MLPredictionResult(BaseModel):
    """
    Contract: Prediction -> Probability + Confidence + Model Version
    """
    prediction_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    recovery_probability: float = Field(
        ge=0.0,
        le=1.0,
        description="Estimated probability (0.0 - 1.0) of successful payment recovery",
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Model confidence / calibration score",
    )
    model_version: str = Field(
        default="xgb-recovery-v1-contract",
        description="Semantic version of the trained model artifact",
    )
    feature_importances: Dict[str, float] = Field(
        default_factory=dict,
        description="Top driving features for ML explainability",
    )


class RecoveryProbabilityModel(ABC):
    """
    Abstract interface for future XGBoost / Scikit-Learn recovery predictor.
    """

    @abstractmethod
    def predict_recovery_probability(self, features: MLFeatureVector) -> MLPredictionResult:
        """
        Calculates recovery probability and confidence for a failed transaction.
        """
        pass

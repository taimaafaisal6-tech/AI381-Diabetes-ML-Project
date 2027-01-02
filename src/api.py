
"""FastAPI application for diabetes prediction and AI assistant."""

import logging
from functools import lru_cache

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from prometheus_client import Counter
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel, ConfigDict, Field

from src import model_loader
from src.agent import run_agent
from src.data import FEATURES

logger = logging.getLogger("diabetes-api")

app = FastAPI(
    title="Diabetes Prediction API",
    description="API for diabetes prediction and AI assistant.",
    version="1.0.0",
)

Instrumentator().instrument(app).expose(app, endpoint="/metrics")

PREDICTIONS = Counter(
    "diabetes_predictions_total",
    "Predictions by class",
    ["label"],
)
# Start both series at zero so that Prometheus sees the first increase.
for prediction_label in ("Diabetic", "Not diabetic"):
    PREDICTIONS.labels(prediction_label)


class ChatInput(BaseModel):
    """Input message for the diabetes assistant."""

    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=2000)


class DiabetesInput(BaseModel):
    """Input features required by the diabetes model."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    pregnancies: int = Field(alias="Pregnancies", ge=0, le=25)
    glucose: float = Field(alias="Glucose", ge=0, le=500)
    blood_pressure: float = Field(alias="BloodPressure", ge=0, le=300)
    skin_thickness: float = Field(alias="SkinThickness", ge=0, le=150)
    insulin: float = Field(alias="Insulin", ge=0, le=1500)
    bmi: float = Field(alias="BMI", ge=0, le=100)
    diabetes_pedigree_function: float = Field(
        alias="DiabetesPedigreeFunction", ge=0, le=5
    )
    age: int = Field(alias="Age", ge=0, le=120)


@lru_cache(maxsize=1)
def get_model():
    """Load the champion model once and reuse it."""
    return model_loader.load_model()


@app.get("/health")
def health():
    """Check whether the API and champion model are ready."""
    try:
        get_model()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "model_unavailable",
                "model_available": False,
            },
        ) from exc

    return {
        "status": "ok",
        "model_available": True,
    }


@app.post("/predict")
def predict(data: DiabetesInput):
    """Predict diabetes from the eight required input features."""

    input_data = pd.DataFrame(
        [data.model_dump(by_alias=True)],
        columns=FEATURES,
    )

    try:
        model = get_model()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Model not available",
        ) from exc

    # Run predict_proba once and derive the predicted class.
    probabilities = model.predict_proba(input_data)[0]
    prediction = int(model.classes_[np.argmax(probabilities)])

    positive_class_index = list(model.classes_).index(1)
    diabetes_probability = float(probabilities[positive_class_index])

    label = "Diabetic" if prediction == 1 else "Not diabetic"

    PREDICTIONS.labels(label).inc()

    logger.info(
        "prediction=%s probability=%.4f",
        prediction,
        diabetes_probability,
    )

    return {
        "prediction": prediction,
        "prediction_label": label,
        "diabetes_probability": round(diabetes_probability, 4),
        "message": (
            "This prediction is for informational purposes only, "
            "not a medical diagnosis."
        ),
    }


@app.post("/chat")
async def chat(data: ChatInput):
    """Chat with the diabetes assistant."""

    try:
        answer = await run_agent(data.message)
        return {
            "answer": answer,
        }
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Agent request failed")
        raise HTTPException(
            status_code=503,
            detail="The diabetes assistant is currently unavailable.",
        ) from exc

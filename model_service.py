from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Literal

import insights
import pandas as pd
from api import CustomerInput


app = FastAPI(
    title="Bank Marketing Intelligence Service",
    description="Provides model selection, predictions, and model explanations.",
    version="1.0.0"
)


class PredictionRequest(BaseModel):
    model_type: Literal["baseline", "tuned"] = "tuned"
    customer: CustomerInput

@app.get("/models")
def get_available_models():
    """Return the available prediction models."""

    return {
        "models": [
            {
                "id": "baseline",
                "name": "Logistic Regression"
            },
            {
                "id": "tuned",
                "name": "Tuned Gradient Boosting"
            }
        ]
    }
@app.get("/insights/{model_type}")
def get_model_insights(model_type: str):
    """Return global insights for the selected model."""

    if model_type not in insights.MODELS:
        raise HTTPException(
            status_code=400,
            detail="Invalid model selection. Choose baseline or tuned."
        )

    try:
        return insights.get_global_insights(model_type)

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

@app.post("/predict")
def make_prediction(request: PredictionRequest):
    """Generate a prediction and explain the result."""

    model_type = request.model_type
    customer_data = request.customer.model_dump(by_alias=True)

    try:
        pipeline = insights.MODELS[model_type]

        customer_df = pd.DataFrame([customer_data])

        probability = float(
            pipeline.predict_proba(customer_df)[0, 1]
        )

        threshold = insights.THRESHOLDS[model_type]

        prediction = int(probability >= threshold)

        if model_type == "baseline":
            explanation = insights.explain_logistic_prediction(
                customer_data
            )
        else:
            explanation = insights.explain_tuned_prediction(
                customer_data
            )

        return {
            "model": insights.MODEL_NAMES[model_type],
            "prediction": prediction,
            "result": "Yes" if prediction == 1 else "No",
            "yes_probability": probability,
            "threshold": threshold,
            "explanation": explanation
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
@app.get("/health")
def health_check():
    """Check whether the model service is running."""

    return {
        "status": "healthy",
        "models_loaded": list(insights.MODELS.keys())
    }
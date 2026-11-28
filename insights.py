
from pathlib import Path
import sys
import joblib
import pandas as pd
import shap
import sklearn

from api import pdays_flag, CustomerInput

# Locate the saved models
BASE_DIR = Path(__file__).resolve().parent

MODEL_FILES = {
    "baseline": "LogisticRegressionPipeline.joblib",
    "tuned": "GradientBoostTunedPipeline.joblib"
}

MODEL_NAMES = {
    "baseline": "Logistic Regression",
    "tuned": "Tuned Gradient Boosting"
}

THRESHOLDS = {
    "baseline": 0.5,
    "tuned": 0.546
}


def load_models():
    """Load and validate both trained models."""

    if sklearn.__version__ != "1.6.1":
        raise RuntimeError(
            "Install scikit-learn==1.6.1 before loading models."
        )

    # Register the custom function required by the saved pipelines
    sys.modules["__main__"].pdays_flag = pdays_flag

    models = {}

    for model_type, filename in MODEL_FILES.items():
        pipeline = joblib.load(BASE_DIR / filename)

        expected = set(
            CustomerInput.model_json_schema()["properties"]
        )

        if (
            set(pipeline.feature_names_in_) != expected
            or set(pipeline.classes_) != {0, 1}
        ):
            raise RuntimeError(
                f"{model_type} pipeline does not match the API schema."
            )

        models[model_type] = pipeline

    return models


# Load both models
MODELS = load_models()

print("Both bank marketing models loaded successfully.")


def get_feature_names(pipeline):
    """Extract feature names in the exact order used by the model."""

    transformer = pipeline.named_steps["columntransformer"]
    names = []

    for name, fitted_transformer, columns in transformer.transformers_:

        if name == "remainder" or isinstance(fitted_transformer, str):
            continue

        # Expand categorical features into their one-hot encoded names.
        if name == "cat":
            encoder = fitted_transformer.named_steps["ohe"]
            names.extend(
                encoder.get_feature_names_out(columns).tolist()
            )

        # Handle the separate default encoder.
        elif name == "default":
            encoder = fitted_transformer.named_steps["ohe_ignore"]
            names.extend(
                encoder.get_feature_names_out(columns).tolist()
            )

        # The log, scaling and ordinal transformations preserve
        # the number and order of their input features.
        elif name in ["lrm", "num", "camp", "edu"]:
            names.extend(list(columns))

        # Custom pdays transformation produces one feature.
        elif name == "pdays":
            names.append("pdays_flag")

        else:
            raise RuntimeError(
                f"Unexpected transformer: {name}"
            )

    return names

def get_global_insights(model_type, top_n=10):
    """Return the most influential features for a selected model."""

    pipeline = MODELS[model_type]
    feature_names = get_feature_names(pipeline)
    estimator = pipeline.named_steps["model"]

    if model_type == "baseline":
        coefficients = estimator.coef_[0]

        positive_indices = coefficients.argsort()[::-1][:top_n]
        negative_indices = coefficients.argsort()[:top_n]

        return {
            "model": MODEL_NAMES[model_type],
            "positive_features": [
                {
                    "feature": feature_names[i],
                    "value": float(coefficients[i])
                }
                for i in positive_indices
            ],
            "negative_features": [
                {
                    "feature": feature_names[i],
                    "value": float(coefficients[i])
                }
                for i in negative_indices
            ]
        }

    elif model_type == "tuned":
        importances = estimator.feature_importances_
        indices = importances.argsort()[::-1][:top_n]

        return {
            "model": MODEL_NAMES[model_type],
            "important_features": [
                {
                    "feature": feature_names[i],
                    "value": float(importances[i])
                }
                for i in indices
            ]
        }

def explain_logistic_prediction(customer_data):
    """Explain an individual Logistic Regression prediction."""

    pipeline = MODELS["baseline"]
    feature_names = get_feature_names(pipeline)

    preprocessor = pipeline.named_steps["columntransformer"]
    estimator = pipeline.named_steps["model"]

    customer_df = pd.DataFrame([customer_data])

    transformed = preprocessor.transform(customer_df)

    if hasattr(transformed, "toarray"):
        transformed = transformed.toarray()

    contributions = transformed[0] * estimator.coef_[0]

    results = [
        {
            "feature": feature_names[i],
            "value": float(contributions[i])
        }
        for i in range(len(feature_names))
    ]

    results.sort(
        key=lambda item: abs(item["value"]),
        reverse=True
    )

    return {
        "model": MODEL_NAMES["baseline"],
        "intercept": float(estimator.intercept_[0]),
        "prediction_contributions": results
    }

def explain_tuned_prediction(customer_data):
    """Explain an individual Tuned Gradient Boosting prediction."""

    pipeline = MODELS["tuned"]
    feature_names = get_feature_names(pipeline)

    preprocessor = pipeline.named_steps["columntransformer"]
    estimator = pipeline.named_steps["model"]

    customer_df = pd.DataFrame([customer_data])

    transformed = preprocessor.transform(customer_df)

    if hasattr(transformed, "toarray"):
        transformed = transformed.toarray()

    explainer = shap.TreeExplainer(estimator)
    shap_values = explainer(transformed)

    contributions = shap_values.values[0]

    results = [
        {
            "feature": feature_names[i],
            "value": float(contributions[i])
        }
        for i in range(len(feature_names))
    ]

    results.sort(
        key=lambda item: abs(item["value"]),
        reverse=True
    )

    return {
        "model": MODEL_NAMES["tuned"],
        "base_value": float(shap_values.base_values[0]),
        "prediction_contributions": results
    }
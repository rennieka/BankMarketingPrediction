from contextlib import asynccontextmanager
from pathlib import Path
import os
import sys
from typing import Literal
import joblib
import pandas as pd
import sklearn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

# The saved FunctionTransformer references __main__.pdays_flag.
# Exact implementation from GroupAssignment.ipynb.
def pdays_flag(df):
    pdays_flag = df['pdays'].apply(lambda x: 1 if x != 999 else 0)
    return pdays_flag.to_frame()

class CustomerInput(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, allow_inf_nan=False)
    age: int = Field(ge=1, strict=True)
    job: Literal[
        "admin.", "blue-collar", "entrepreneur", "housemaid",
        "management", "retired", "self-employed", "services",
        "student", "technician", "unemployed", "unknown"
    ]
    marital: Literal["divorced", "married", "single", "unknown"]
    education: Literal[
        "basic.4y", "basic.6y", "basic.9y", "high.school",
        "illiterate", "professional.course", "university.degree",
        "unknown"
    ]
    default: Literal["no", "unknown", "yes"]
    housing: Literal["no", "unknown", "yes"]
    loan: Literal["no", "unknown", "yes"]
    contact: Literal["cellular", "telephone"]
    month: Literal[
        "apr", "aug", "dec", "jul", "jun",
        "mar", "may", "nov", "oct", "sep"
    ]
    day_of_week: Literal["fri", "mon", "thu", "tue", "wed"]
    campaign: int = Field(ge=1, strict=True)
    pdays: int = Field(ge=0, strict=True)
    previous: int = Field(ge=0, strict=True)
    poutcome: Literal["failure", "nonexistent", "success"]
    emp_var_rate: float = Field(alias="emp.var.rate")
    cons_price_idx: float = Field(alias="cons.price.idx")
    cons_conf_idx: float = Field(alias="cons.conf.idx")
    euribor3m: float
    nr_employed: float = Field(alias="nr.employed")

class PredictionOutput(BaseModel):
    prediction: Literal["yes", "no"]
    probability: float = Field(ge=0, le=1)

BASE_DIR = Path(__file__).resolve().parent
MODEL_FILES = {"baseline": "LogisticRegressionPipeline.joblib",
               "tuned": "GradientBoostTunedPipeline.joblib"}

@asynccontextmanager
async def lifespan(app: FastAPI):
    if sklearn.__version__ != "1.6.1":
        raise RuntimeError("Install scikit-learn==1.6.1 before starting the API.")
    choice = os.getenv("MODEL_TYPE", "tuned")
    if choice not in MODEL_FILES:
        raise RuntimeError("MODEL_TYPE must be baseline or tuned")
    setattr(sys.modules["__main__"], "pdays_flag", pdays_flag)
    pipeline = joblib.load(BASE_DIR / MODEL_FILES[choice])
    expected = set(CustomerInput.model_json_schema()["properties"])
    if set(pipeline.feature_names_in_) != expected or set(pipeline.classes_) != {0, 1}:
        raise RuntimeError("Pipeline does not match the API schema or target classes")
    app.state.pipeline = pipeline
    app.state.model_type = choice
    yield

app = FastAPI(title="Bank Marketing Prediction API", lifespan=lifespan)

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.post("/predict", response_model=PredictionOutput)
def predict(customer: CustomerInput):
    pipeline = app.state.pipeline
    row = pd.DataFrame([customer.model_dump(by_alias=True)], columns=pipeline.feature_names_in_)
    try:
        index = list(pipeline.classes_).index(1)
        probability = float(pipeline.predict_proba(row)[0][index])
        threshold = 0.546 if app.state.model_type == "tuned" else 0.5
        return PredictionOutput(prediction="yes" if probability >= threshold else "no",
                                probability=probability)
    except Exception as exc:
        import logging
        logging.exception("Prediction failed")
        raise HTTPException(status_code=500, detail="Model prediction failed") from exc

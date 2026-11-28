import json, os
from pathlib import Path
from fastapi.testclient import TestClient
from api import app
sample = json.loads(Path(__file__).with_name("sample_request.json").read_text())
for model in ("baseline", "tuned"):
    os.environ["MODEL_TYPE"] = model
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "healthy"}
        response = client.post("/predict", json=sample)
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["prediction"] in ("yes", "no") and 0 <= result["probability"] <= 1
        threshold = 0.546 if model == "tuned" else 0.5
        assert result["prediction"] == ("yes" if result["probability"] >= threshold else "no")
        if model == "tuned":
            assert result["prediction"] == "no"  # Notebook sample result
        assert client.post("/predict", json={}).status_code == 422
        print(model, result)

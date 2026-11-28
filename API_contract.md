# API contract for Rennieka
Base URL: http://127.0.0.1:8000 (same computer; use backend host address if remote).
GET /health returns HTTP 200 and {"status":"healthy"}.
POST /predict accepts application/json with all 19 fields below. Dotted names are canonical; underscore aliases for the four economic fields are also accepted. Do not send duration or y.

```json
{
  "age": 56,
  "job": "housemaid",
  "marital": "married",
  "education": "basic.4y",
  "default": "no",
  "housing": "no",
  "loan": "no",
  "contact": "telephone",
  "month": "may",
  "day_of_week": "mon",
  "campaign": 1,
  "pdays": 999,
  "previous": 0,
  "poutcome": "nonexistent",
  "emp.var.rate": 1.1,
  "cons.price.idx": 93.994,
  "cons.conf.idx": -36.4,
  "euribor3m": 4.857,
  "nr.employed": 5191.0
}
```

Example response (illustrative, not measured):
```json
{"prediction":"no","probability":0.75}
```
Probability is always the model-estimated probability of yes (subscription), even when prediction is no. The tuned model uses a 0.546 threshold; baseline uses 0.5. The tuned model is the default. HTTP 422 means invalid input; HTTP 500 means inference failed. Allowed categorical values are in /docs and api.py.

Python frontend integration:
```python
import requests
response = requests.post("http://127.0.0.1:8000/predict", json=customer_data, timeout=15)
response.raise_for_status()
result = response.json()
```

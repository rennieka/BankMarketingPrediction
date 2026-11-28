# Run the backend
Use Python 3.12 or 3.13. In this folder, run:
```
python -m pip install -r requirements.txt
python -m uvicorn api:app --reload
```
Open http://127.0.0.1:8000/docs and paste sample_request.json into POST /predict. Tuned Gradient Boosting is the default. The models can be switched between at will, so there are two models that can be used, stop the server and in PowerShell run `$env:MODEL_TYPE = "tuned"` then restart. For baseline set `$env:MODEL_TYPE = "baseline"`. On macOS/Linux use `export MODEL_TYPE=tuned`.
Run `python test_api.py` to check both models and validation.
The pdays_flag implementation and tuned threshold match notebook section l. pandas and scikit-learn versions match the notebook; NumPy uses a compatible 2.2.6 pin rather than the notebook-reported 2.4.6 (SciPy 1.15.3 requires NumPy <2.5 and >=1.23.5; the older scikit-learn stack is not verified with NumPy 2.4.6). Other dependency pins are proposed. The authoring environment has sklearn 1.8.0 and cannot install 1.6.1, so the pinned environment has been end-to-end tested. Only load trusted joblib files. For final submission rename api.py and the selected pipeline to the assignment naming convention, updating MODEL_FILES and the uvicorn module name accordingly.

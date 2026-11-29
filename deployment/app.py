import joblib
import json
import s3fs
import pandas as pd
import numpy as np
from fastapi import FastAPI
from mangum import Mangum
from pathlib import Path

import os

app = FastAPI()

model = joblib.load("loan_default_model.joblib")
with open("loan_default_features.json") as f:
  features = json.load(f)['features']

@app.get("/")
def health():
  return({'status': 'ok!', 'num_features': len(features)})

@app.post("/predict")
def predict(record: dict[str, float]):
    df = pd.DataFrame([[record.get(col, 0) for col in features]], columns = features)
    proba = model.predict_proba(df)[0,1]

    return {'default probability': proba, 'default prediction': int(proba > 0.50)}

handler = Mangum(app)





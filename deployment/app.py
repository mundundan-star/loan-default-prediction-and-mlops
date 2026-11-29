import joblib
import json
import s3fs
import pandas as pd
import numpy as np
from fastapi import FastAPI
from mangum import Mangum

import os

import os

if os.environ.get("DATASCIENTIST_AWS_ACCESS_KEY_ID"):
  os.environ["AWS_ACCESS_KEY_ID"] = os.environ["DATASCIENTIST_AWS_ACCESS_KEY_ID"]

if os.environ.get("DATASCIENTIST_AWS_SECRET_ACCESS_KEY"):
  os.environ["AWS_SECRET_ACCESS_KEY"] = os.environ[
      "DATASCIENTIST_AWS_SECRET_ACCESS_KEY"
  ]
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")

bucket_name = "general-data-science-projects"
folder = "predictive_model"
filename = "loan_default_classification.joblib"

model_path = f's3://{bucket_name}/{folder}/{filename}'

bucket_name = "general-data-science-projects"
folder = "objects"
filename = "loan_default_features.json"

object_path = f's3://{bucket_name}/{folder}/{filename}'

fs = s3fs.S3FileSystem()

app = FastAPI()

with fs.open(model_path, 'rb') as f:
    model = joblib.load(f)
    print(f'Sucessfully streamed model from {model_path}')

with fs.open(object_path, 'r') as f:
    features = json.load(f)['features']
    print(f'\nSucessfully streamed features from {object_path}')
    print()

@app.get("/")
def health():
  return({'status': 'ok!', 'num_features': len(features)})

@app.post("/predict")
def predict(record: dict[str, float]):
    df = pd.DataFrame([[record.get(col, 0) for col in features]], columns = features)
    proba = model.predict_proba(df)[0,1]

    return {'default probability': proba, 'default prediction': int(proba > 0.50)}

handler = Mangum(app)





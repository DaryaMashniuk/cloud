from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import numpy as np

import model

app = FastAPI(title="risk-model", version="1.0.0")


class PredictRequest(BaseModel):
    symbol: str
    prices: List[float]


class PredictResponse(BaseModel):
    symbol: str
    anomaly_detected: bool
    risk_score: float
    predicted_next_price: float


@app.get("/health")
def health():
    return {"status": "ok", "service": "risk-model"}


@app.post("/predict")
def predict_ewma(req: PredictRequest):
    try:
        res = model.predict(req.prices)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return {"symbol": req.symbol, **res}


@app.post("/v1/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    if len(req.prices) < 30:
        raise HTTPException(status_code=422, detail="Недостаточно цен для инференса (нужно >= 30)")

    p = np.array(req.prices)
    returns = np.diff(np.log(p))
    volatility = float(np.std(returns))
    last_p = float(p[-1])

    risk_score = round(float(volatility * 100), 4)
    predicted_price = round(float(last_p * (1.0 + np.mean(returns))), 2)
    is_anomaly = risk_score > 0.15

    return {
        "symbol": req.symbol,
        "anomaly_detected": is_anomaly,
        "risk_score": risk_score,
        "predicted_next_price": predicted_price,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

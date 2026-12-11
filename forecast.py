from datetime import timedelta
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sqlalchemy.orm import Session
from app import models
from pathlib import Path


def _sales_frame(db: Session, item_id: int) -> pd.DataFrame:
    rows = db.query(models.SalesRecord).filter_by(menu_item_id=item_id).order_by(models.SalesRecord.record_date).all()
    if not rows:
        return pd.DataFrame(columns=["date", "quantity"])
    return pd.DataFrame({"date": [r.record_date for r in rows], "quantity": [r.quantity_sold for r in rows]})


def train_and_predict(db: Session, item_id: int, horizon: int = 7):
    frame = _sales_frame(db, item_id)
    if len(frame) < 4:
        values = frame["quantity"].tolist() if not frame.empty else []
        mean = float(np.mean(values)) if values else 0.0
        run = models.ForecastRun(menu_item_id=item_id, model_name="mean-baseline", training_window=len(values), mae=None, rmse=None)
        db.add(run)
        db.flush()
        base = frame["date"].max() if not frame.empty else __import__("datetime").date.today()
        if hasattr(base, "date"):
            base = base.date()
        for i in range(1, horizon + 1):
            target = base + timedelta(days=i)
            pred = models.ForecastPrediction(forecast_run_id=run.id, target_date=target, predicted_quantity=round(mean, 2),
                                              lower_bound=max(0, round(mean * 0.8, 2)), upper_bound=round(mean * 1.2, 2), status="baseline")
            db.add(pred)
        db.commit()
        return {"menu_item_id": item_id, "model_name": "mean-baseline", "status": "baseline"}

    frame["date"] = pd.to_datetime(frame["date"])
    frame["day"] = frame["date"].dt.dayofweek
    frame["month"] = frame["date"].dt.month
    X = frame[["day", "month"]]
    y = frame["quantity"]
    split = max(1, int(len(frame) * 0.8))
    model = Ridge(alpha=1.0)
    model.fit(X.iloc[:split], y.iloc[:split])
    predicted = model.predict(X.iloc[split:])
    actual = y.iloc[split:]
    mae = mean_absolute_error(actual, predicted) if len(actual) else None
    rmse = float(np.sqrt(mean_squared_error(actual, predicted))) if len(actual) else None

    model.fit(X, y)
    last_date = frame["date"].max().date()
    run = models.ForecastRun(menu_item_id=item_id, model_name="ridge-time-features", training_window=len(frame),
                             mae=mae, rmse=rmse)
    db.add(run)
    db.flush()
    for i in range(1, horizon + 1):
        target = last_date + timedelta(days=i)
        dt = pd.Timestamp(target)
        value = float(model.predict(pd.DataFrame([[dt.dayofweek, dt.month]], columns=["day", "month"]))[0])
        value = max(0, value)
        db.add(models.ForecastPrediction(forecast_run_id=run.id, target_date=target,
                                         predicted_quantity=round(value, 2),
                                         lower_bound=round(max(0, value * 0.8), 2),
                                         upper_bound=round(value * 1.2, 2),
                                         status="model"))
    db.commit()
    models_dir = Path(__file__).resolve().parent.parent / "models"
    models_dir.mkdir(exist_ok=True)
    joblib.dump(model, models_dir / f"item-{item_id}-ridge.joblib")
    return {"menu_item_id": item_id, "model_name": "ridge-time-features", "status": "model"}

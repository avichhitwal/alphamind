import numpy as np
import pandas as pd


def regression_metrics(actual, prediction):
    actual = np.asarray(actual, dtype=float)
    prediction = np.asarray(prediction, dtype=float)
    if actual.ndim != 1 or prediction.ndim != 1 or len(actual) != len(prediction):
        raise ValueError("actual and prediction must be equal-length 1D arrays")
    if len(actual) == 0:
        return {"mae": None, "rmse": None, "mean_prediction_error": None,
                "directional_accuracy": None, "correlation": None, "prediction_count": 0}
    error = prediction - actual
    directional = np.mean(np.sign(actual) == np.sign(prediction)) if np.any(actual) and np.any(prediction) else 0.0
    if np.std(actual) == 0 or np.std(prediction) == 0:
        correlation = None
    else:
        correlation = float(np.corrcoef(actual, prediction)[0, 1])
    return {
        "mae": float(np.mean(np.abs(error))),
        "rmse": float(np.sqrt(np.mean(error ** 2))),
        "mean_prediction_error": float(np.mean(error)),
        "directional_accuracy": float(directional),
        "correlation": correlation,
        "prediction_count": int(len(actual)),
    }


def aggregate_metrics(predictions):
    per_instrument = []
    for instrument, frame in predictions.groupby("instrument_id"):
        metrics = regression_metrics(frame["actual"], frame["prediction"])
        per_instrument.append({"instrument_id": instrument, **metrics})
    overall = regression_metrics(predictions["actual"], predictions["prediction"])
    return pd.DataFrame(per_instrument), overall

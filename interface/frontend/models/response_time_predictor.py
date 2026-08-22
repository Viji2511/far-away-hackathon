"""
models/response_time_predictor.py
----------------------------------
Gradient Boosting models to predict:
  1. Call Handling Time
  2. Turnout Time
  3. Travel Time

Then combines them to estimate Total Response Time with probabilistic
confidence intervals using conformal prediction via MAPIE.
"""

import numpy as np
import pandas as pd
import pickle
import os
import sys
from pathlib import Path
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.pipeline import Pipeline
import warnings
warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

MODEL_DIR = BASE_DIR / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# Features used for each sub-model
CALL_FEATURES = [
    "severity", "incident_type_enc", "incident_hour", "is_weekend",
    "is_peak_hour", "station_workload", "is_urban", "is_industrial",
    "incident_month"
]
TURNOUT_FEATURES = [
    "severity", "incident_type_enc", "incident_hour", "is_night",
    "station_workload", "is_urban", "is_industrial",
    "incident_dayofweek"
]
TRAVEL_FEATURES = [
    "distance_km", "tod_factor", "weather_factor", "is_urban",
    "is_industrial", "incident_hour", "incident_month", "is_peak_hour",
    "severity", "appliances_needed"
]


class ResponseTimePredictor:
    """
    Predicts fire appliance response time broken into 3 sub-components.
    Provides probabilistic estimates via conformal prediction using MAPIE.
    """

    def __init__(self):
        self.le_incident = LabelEncoder()
        self.le_weather  = LabelEncoder()
        self.le_district = LabelEncoder()

        gb_params = dict(
            n_estimators=200,
            learning_rate=0.05,
            max_depth=5,
            subsample=0.8,
            random_state=42,
        )
        self.base_call    = GradientBoostingRegressor(**gb_params)
        self.base_turnout = GradientBoostingRegressor(**gb_params)
        self.base_travel  = GradientBoostingRegressor(**gb_params)

        self.model_call    = None
        self.model_turnout = None
        self.model_travel  = None
        self._trained = False

    # ── Preprocessing ─────────────────────────────────────────────────────────
    def _encode(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["incident_type_enc"] = self.le_incident.transform(df["incident_type"])
        return df

    def fit(self, df: pd.DataFrame) -> dict:
        """Train all three sub-models and calibrate conformal intervals using MAPIE."""
        df = df.copy()
        self.le_incident.fit(df["incident_type"])
        df["incident_type_enc"] = self.le_incident.transform(df["incident_type"])

        # Train / calibration split (80 / 20)
        train_df, cal_df = train_test_split(df, test_size=0.2, random_state=42)

        from mapie.regression import SplitConformalRegressor

        metrics = {}
        for name, base_model, features, target in [
            ("call_handling", self.base_call,    CALL_FEATURES,    "call_handling_time"),
            ("turnout",       self.base_turnout,  TURNOUT_FEATURES, "turnout_time"),
            ("travel",        self.base_travel,   TRAVEL_FEATURES,  "travel_time"),
        ]:
            X_tr = train_df[features]
            y_tr = train_df[target]
            X_cal = cal_df[features]
            y_cal = cal_df[target]

            base_model.fit(X_tr, y_tr)
            
            mapie = SplitConformalRegressor(estimator=base_model, prefit=True)
            mapie.conformalize(X_cal, y_cal)

            if name == "call_handling":
                self.model_call = mapie
            elif name == "turnout":
                self.model_turnout = mapie
            else:
                self.model_travel = mapie

            preds_cal = mapie.predict(X_cal)
            preds_cal = np.ravel(preds_cal)

            # CV metrics on training set
            cv_mae = -cross_val_score(base_model, X_tr, y_tr, cv=5,
                                       scoring="neg_mean_absolute_error").mean()
            cal_mae = mean_absolute_error(y_cal, preds_cal)
            cal_r2  = r2_score(y_cal, preds_cal)
            metrics[name] = {
                "cv_mae_seconds": round(cv_mae, 1),
                "cal_mae_seconds": round(cal_mae, 1),
                "cal_r2": round(cal_r2, 3),
            }
            print(f"  [{name}] CV MAE={cv_mae:.1f}s  Cal MAE={cal_mae:.1f}s  R^2={cal_r2:.3f}")

        self._trained = True
        self._save()
        return metrics

    # ── Prediction ────────────────────────────────────────────────────────────
    def predict(self, X: pd.DataFrame, confidence: float = 0.90) -> pd.DataFrame:
        """
        Predict response time components for new incidents.

        Returns DataFrame with:
          - call_handling_pred, turnout_pred, travel_pred (point estimates)
          - total_pred (sum)
          - total_low, total_high (conformal prediction interval)
          - y_pred (point estimate), y_pred_lower, y_pred_upper (interval bounds)
        """
        if not self._trained:
            self._load()

        X = self._encode(X)
        
        self.model_call.confidence_level = confidence
        self.model_turnout.confidence_level = confidence
        self.model_travel.confidence_level = confidence

        call_pred, call_pis = self.model_call.predict_interval(X[CALL_FEATURES])
        turnout_pred, turnout_pis = self.model_turnout.predict_interval(X[TURNOUT_FEATURES])
        travel_pred, travel_pis = self.model_travel.predict_interval(X[TRAVEL_FEATURES])

        call_pred = np.ravel(call_pred)
        turnout_pred = np.ravel(turnout_pred)
        travel_pred = np.ravel(travel_pred)

        call_low = np.ravel(call_pis[:, 0, 0] if call_pis.ndim == 3 else call_pis[:, 0])
        call_high = np.ravel(call_pis[:, 1, 0] if call_pis.ndim == 3 else call_pis[:, 1])

        turnout_low = np.ravel(turnout_pis[:, 0, 0] if turnout_pis.ndim == 3 else turnout_pis[:, 0])
        turnout_high = np.ravel(turnout_pis[:, 1, 0] if turnout_pis.ndim == 3 else turnout_pis[:, 1])

        travel_low = np.ravel(travel_pis[:, 0, 0] if travel_pis.ndim == 3 else travel_pis[:, 0])
        travel_high = np.ravel(travel_pis[:, 1, 0] if travel_pis.ndim == 3 else travel_pis[:, 1])

        total_pred = call_pred + turnout_pred + travel_pred
        total_low = call_low + turnout_low + travel_low
        total_high = call_high + turnout_high + travel_high

        results = pd.DataFrame({
            "call_handling_pred": np.round(call_pred, 1),
            "turnout_pred":       np.round(turnout_pred, 1),
            "travel_pred":        np.round(travel_pred, 1),
            "total_pred":         np.round(total_pred, 1),
            "total_low":          np.round(np.maximum(0, total_low), 1),
            "total_high":         np.round(total_high, 1),
            "y_pred":             np.round(total_pred, 1),
            "y_pred_lower":       np.round(np.maximum(0, total_low), 1),
            "y_pred_upper":       np.round(total_high, 1),
            "confidence":         confidence,
        })
        return results

    def predict_single(self, incident: dict, confidence: float = 0.90) -> dict:
        """Convenience wrapper for a single incident dict."""
        df = pd.DataFrame([incident])
        result = self.predict(df, confidence)
        return result.iloc[0].to_dict()

    # ── Feature importance ────────────────────────────────────────────────────
    def feature_importance(self) -> dict:
        """Return top features for each sub-model."""
        out = {}
        for name, model, features in [
            ("call_handling", self.base_call,    CALL_FEATURES),
            ("turnout",       self.base_turnout,  TURNOUT_FEATURES),
            ("travel",        self.base_travel,   TRAVEL_FEATURES),
        ]:
            imp = model.feature_importances_
            ranked = sorted(zip(features, imp), key=lambda x: -x[1])
            out[name] = [(f, round(v, 4)) for f, v in ranked]
        return out

    # ── Persistence ───────────────────────────────────────────────────────────
    def _save(self):
        with open(MODEL_DIR / "predictor.pkl", "wb") as f:
            pickle.dump(self, f)
        print(f"  Models saved to {MODEL_DIR / 'predictor.pkl'}")

    def _load(self):
        with open(MODEL_DIR / "predictor.pkl", "rb") as f:
            loaded = pickle.load(f)
        self.__dict__.update(loaded.__dict__)


def train_and_evaluate():
    """Entry point: train models and print evaluation metrics."""
    from data.generate_data import generate_cad_records
    print("=" * 60)
    print("RESPONSE TIME PREDICTION ENGINE — Training")
    print("=" * 60)

    print("\n[1/3] Generating synthetic CAD records...")
    df = generate_cad_records(5000)
    print(f"      {len(df)} records generated.")

    print("\n[2/3] Training sub-models...")
    predictor = ResponseTimePredictor()
    metrics = predictor.fit(df)

    print("\n[3/3] Evaluation summary:")
    for comp, m in metrics.items():
        print(f"  {comp:20s}  CV_MAE={m['cv_mae_seconds']}s  "
              f"Cal_MAE={m['cal_mae_seconds']}s  R^2={m['cal_r2']}")

    print("\n[4/4] Sample prediction (urban incident, peak hour, heavy rain):")
    sample = {
        "incident_type":     "Structure Fire",
        "incident_type_enc": 0,          # will be overridden by encode()
        "severity":          3,
        "appliances_needed": 2,
        "incident_hour":     18,
        "incident_dayofweek": 1,
        "incident_month":    10,
        "is_weekend":        0,
        "is_peak_hour":      1,
        "is_night":          0,
        "station_workload":  2,
        "is_urban":          1,
        "is_industrial":     0,
        "distance_km":       4.5,
        "tod_factor":        1.6,
        "weather_factor":    1.45,
    }
    result = predictor.predict_single(sample)
    print(f"  Call handling : {result['call_handling_pred']}s")
    print(f"  Turnout time  : {result['turnout_pred']}s")
    print(f"  Travel time   : {result['travel_pred']}s")
    print("  -----------------------------")
    total_min = result['total_pred'] / 60
    low_min   = result['total_low']  / 60
    high_min  = result['total_high'] / 60
    print(f"  Total (point) : {result['total_pred']}s ({total_min:.1f} min)")
    print(f"  90% CI        : [{result['total_low']}s, {result['total_high']}s]"
          f"  ({low_min:.1f}–{high_min:.1f} min)")

    print("\n[Feature Importances]")
    fi = predictor.feature_importance()
    for comp, ranked in fi.items():
        top3 = ", ".join(f"{f}({v})" for f, v in ranked[:3])
        print(f"  {comp:20s}: {top3}")

    return predictor, df


if __name__ == "__main__":
    train_and_evaluate()

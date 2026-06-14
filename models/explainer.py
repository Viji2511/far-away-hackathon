"""
models/explainer.py
---------------------
SHAP explainability layer for fire dispatch predictions.
Uses shap.TreeExplainer on response time predictors to explain decisions.
"""

import shap
import pickle
import numpy as np
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

_EXPLAINER = None

def get_explainer(predictor):
    global _EXPLAINER
    if _EXPLAINER is not None:
        return _EXPLAINER
    
    # Extract the base travel GradientBoostingRegressor model
    base_model = predictor.base_travel
    _EXPLAINER = shap.TreeExplainer(base_model)
    return _EXPLAINER

def explain_dispatch(incident_features: dict) -> str:
    """
    Generate a plain-English explanation of why the predicted travel response time is what it is.
    Uses SHAP values to identify key delay factors.
    """
    try:
        from models.response_time_predictor import ResponseTimePredictor, TRAVEL_FEATURES
        predictor = ResponseTimePredictor()
        predictor._load()
    except Exception as e:
        return f"Escalation Flagged: Failed to load predictor model: {e}"

    explainer = get_explainer(predictor)
    
    # Map incident_features to TRAVEL_FEATURES dataframe
    df = pd.DataFrame([incident_features])
    
    # Handle optional missing features in incident_features
    for col in TRAVEL_FEATURES:
        if col not in df:
            df[col] = 0.0

    X = df[TRAVEL_FEATURES]
    
    # Get SHAP values
    shap_values = explainer.shap_values(X)
    
    # For TreeExplainer on single sample, shap_values shape is typically (1, n_features)
    vals = shap_values[0] if len(shap_values.shape) > 1 else shap_values
    
    feature_impacts = sorted(zip(TRAVEL_FEATURES, vals, X.iloc[0]), key=lambda x: -abs(x[1]))
    
    # Construct explanation
    reasons = []
    for feat, impact, val in feature_impacts[:3]:
        # Positive impact means it increases travel time (delay)
        if impact > 5.0: # delay more than 5 seconds
            if feat == "tod_factor" and val > 1.2:
                reasons.append(f"traffic is {val:.1f}x above normal")
            elif feat == "weather_factor" and val > 1.1:
                reasons.append(f"degraded weather factor of {val:.1f}x")
            elif feat == "distance_km":
                reasons.append(f"long travel distance of {val:.1f} km")
            elif feat == "severity" and val >= 3:
                reasons.append(f"high incident severity level ({val})")
            elif feat == "is_urban" and val == 1:
                reasons.append("congested urban road network")
            elif feat == "is_industrial" and val == 1:
                reasons.append("industrial zone layout delays")
            else:
                reasons.append(f"{feat.replace('_', ' ')} contributes {impact/60:.1f} min delay")
                
    fleet_info = incident_features.get("fleet_context", "")
    
    if reasons:
        explanation = "Flagging for human review: " + ", and ".join(reasons)
        if fleet_info:
            explanation += f". Context: {fleet_info}"
        else:
            explanation += "."
    else:
        explanation = "Flagging for human review: Standard routing threshold exceeded with no major anomalies detected."
        
    return explanation

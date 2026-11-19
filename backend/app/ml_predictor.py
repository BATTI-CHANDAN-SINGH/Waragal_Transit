import os
import json
import random
import joblib
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.model_selection import train_test_split
from backend.app.config import settings
from backend.app.simulator import STOP_DEMAND_PROFILES

STOP_MAP = {
    "WGL_KZP_RLY": 0,
    "WGL_NIT_MAIN": 1,
    "WGL_SUBEDARI": 2,
    "WGL_HNK_BS": 3,
    "WGL_BHADRAKALI": 4,
    "WGL_MULUGU_X": 5,
    "WGL_KU_GATE": 6,
    "WGL_MGM_HOSP": 7,
    "WGL_STN_MAIN": 8,
    "WGL_FORT": 9
}

FEATURE_COLUMNS = [
    "prior_occupancy",
    "bus_capacity",
    "stop_sequence_delta",
    "target_stop_encoded",
    "hour_of_day",
    "is_peak_hour",
    "day_of_week",
    "is_weekend"
]

class OccupancyPredictor:
    def __init__(self):
        self.model = None
        self.metrics = None
        self.model_path = os.path.abspath(settings.ML_MODEL_PATH)
        self.metrics_path = os.path.abspath(settings.ML_METRICS_PATH)
        self.load_model_if_exists()

    def load_model_if_exists(self):
        """Load pre-trained model and evaluation metrics if present on disk."""
        if os.path.exists(self.model_path) and os.path.exists(self.metrics_path):
            try:
                self.model = joblib.load(self.model_path)
                with open(self.metrics_path, "r") as f:
                    self.metrics = json.load(f)
            except Exception as e:
                print(f"Warning: Failed to load pre-trained ML model: {e}")
                self.model = None
                self.metrics = None

    def generate_synthetic_training_dataset(self, num_samples: int = 4000, random_seed: int = 42) -> pd.DataFrame:
        """
        Generate calibrated synthetic transit journey observations reflecting Warangal Tri-City routes.
        Accounts for morning & evening peak commute surges, university students, and train timings.
        """
        random.seed(random_seed)
        np.random.seed(random_seed)

        records = []
        stop_ids = list(STOP_MAP.keys())

        for _ in range(num_samples):
            capacity = random.choice([40, 45, 50, 55])
            prior_occ = random.randint(0, int(capacity * 0.95))

            curr_stop_idx = random.randint(0, len(stop_ids) - 1)
            delta = random.randint(1, 5)  # 1 to 5 stops ahead
            target_stop_idx = (curr_stop_idx + delta) % len(stop_ids)
            target_stop_id = stop_ids[target_stop_idx]

            hour = random.randint(6, 22)
            is_peak = 1 if (8 <= hour <= 10 or 17 <= hour <= 20) else 0
            day_of_week = random.randint(0, 6)
            is_weekend = 1 if day_of_week >= 5 else 0

            # Simulate downstream flow across the delta hops
            sim_occ = prior_occ
            multiplier = 1.7 if is_peak else (0.8 if is_weekend else 1.0)

            for step in range(1, delta + 1):
                hop_stop = stop_ids[(curr_stop_idx + step) % len(stop_ids)]
                p = STOP_DEMAND_PROFILES.get(hop_stop, {"board_weight": 6, "alight_weight": 6})

                b = max(0, int(np.random.normal(p["board_weight"] * multiplier, 2.5)))
                a = max(0, int(np.random.normal(p["alight_weight"] * multiplier, 2.0)))

                a = min(sim_occ, a)
                sim_occ = min(int(capacity * 1.25), max(0, sim_occ + b - a))

            records.append({
                "prior_occupancy": prior_occ,
                "bus_capacity": capacity,
                "stop_sequence_delta": delta,
                "target_stop_encoded": STOP_MAP[target_stop_id],
                "hour_of_day": hour,
                "is_peak_hour": is_peak,
                "day_of_week": day_of_week,
                "is_weekend": is_weekend,
                "target_occupancy": sim_occ
            })

        return pd.DataFrame(records)

    def train_and_evaluate(self, num_samples: int = 4000) -> Dict[str, Any]:
        """
        Train Random Forest model and compare with Naive Carry-Forward baseline.
        Computes MAE, RMSE, and Baseline MAE/RMSE.
        """
        df = self.generate_synthetic_training_dataset(num_samples=num_samples)

        X = df[FEATURE_COLUMNS]
        y = df["target_occupancy"]

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, shuffle=True
        )

        # Baseline: Carry-forward prior occupancy
        baseline_pred = X_test["prior_occupancy"].values
        baseline_mae = float(mean_absolute_error(y_test, baseline_pred))
        baseline_rmse = float(root_mean_squared_error(y_test, baseline_pred))

        # Train Random Forest Regressor
        rf = RandomForestRegressor(
            n_estimators=100,
            max_depth=12,
            min_samples_split=4,
            random_state=42,
            n_jobs=-1
        )
        rf.fit(X_train, y_train)

        # Predictions & Metrics
        test_pred = rf.predict(X_test)
        model_mae = float(mean_absolute_error(y_test, test_pred))
        model_rmse = float(root_mean_squared_error(y_test, test_pred))

        metrics = {
            "algorithm": "RandomForestRegressor(n_estimators=100, max_depth=12)",
            "training_samples": len(X_train),
            "test_samples": len(X_test),
            "features": FEATURE_COLUMNS,
            "target": "target_occupancy",
            "model_mae": round(model_mae, 3),
            "model_rmse": round(model_rmse, 3),
            "baseline_mae": round(baseline_mae, 3),
            "baseline_rmse": round(baseline_rmse, 3),
            "mae_improvement_pct": round(((baseline_mae - model_mae) / baseline_mae) * 100, 2),
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "data_nature": "Simulation-calibrated Warangal commuter distributions"
        }

        # Save artifacts
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        joblib.dump(rf, self.model_path)
        with open(self.metrics_path, "w") as f:
            json.dump(metrics, f, indent=2)

        self.model = rf
        self.metrics = metrics
        return metrics

    def predict_occupancy(
        self,
        prior_occupancy: int,
        bus_capacity: int,
        current_stop_id: str,
        target_stop_id: str,
        route_stops: List[str],
        target_time_str: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate ML prediction for passenger occupancy and available seats at target stop.
        Falls back safely to heuristic baseline if model artifact is unavailable.
        """
        # Determine sequence delta
        try:
            curr_idx = route_stops.index(current_stop_id) if current_stop_id in route_stops else 0
            tgt_idx = route_stops.index(target_stop_id) if target_stop_id in route_stops else (curr_idx + 1)
            delta = (tgt_idx - curr_idx) if tgt_idx >= curr_idx else (len(route_stops) - curr_idx + tgt_idx)
            delta = max(1, delta)
        except Exception:
            delta = 1

        now = datetime.now()
        hour = now.hour
        day_of_week = now.weekday()
        if target_time_str and ":" in target_time_str:
            try:
                hour = int(target_time_str.split(":")[0])
            except Exception:
                pass

        is_peak = 1 if (8 <= hour <= 10 or 17 <= hour <= 20) else 0
        is_weekend = 1 if day_of_week >= 5 else 0
        target_enc = STOP_MAP.get(target_stop_id, 0)

        # Baseline: carry-forward current occupancy
        baseline_occ = prior_occupancy

        features_dict = {
            "prior_occupancy": prior_occupancy,
            "bus_capacity": bus_capacity,
            "stop_sequence_delta": delta,
            "target_stop_encoded": target_enc,
            "hour_of_day": hour,
            "is_peak_hour": is_peak,
            "day_of_week": day_of_week,
            "is_weekend": is_weekend
        }

        if self.model is not None:
            features_df = pd.DataFrame([features_dict])
            tree_preds = [tree.predict(features_df.values)[0] for tree in self.model.estimators_]
            mean_pred = float(np.mean(tree_preds))
            std_pred = float(np.std(tree_preds))

            # Confidence score
            confidence = max(0.5, min(0.95, round(1.0 - (std_pred / max(1, bus_capacity)), 2)))
            pred_occ = max(0, min(int(bus_capacity * 1.25), int(round(mean_pred))))
            model_name = "RandomForestRegressor (100 Trees with Stop Sequence & Peak-Hour Features)"
        else:
            # Safe Fallback
            p = STOP_DEMAND_PROFILES.get(target_stop_id, {"board_weight": 6, "alight_weight": 6})
            est_change = (p["board_weight"] - p["alight_weight"]) * (1.5 if is_peak else 1.0)
            pred_occ = max(0, min(bus_capacity, int(round(prior_occupancy + est_change))))
            confidence = 0.65
            model_name = "Heuristic Baseline Fallback (Demand-Weighted Flow Model)"

        pred_avail_seats = max(0, bus_capacity - pred_occ)

        ratio = pred_occ / max(1, bus_capacity)
        if ratio >= 0.95:
            crowd = "FULL"
        elif ratio >= 0.75:
            crowd = "HIGH"
        elif ratio >= 0.45:
            crowd = "MODERATE"
        else:
            crowd = "LOW"

        return {
            "predicted_occupancy": pred_occ,
            "predicted_available_seats": pred_avail_seats,
            "predicted_crowding_level": crowd,
            "confidence_score": confidence,
            "baseline_occupancy": baseline_occ,
            "model_name": model_name,
            "features_used": features_dict,
            "data_provenance": "ML_SIMULATION_CALIBRATED"
        }

# Singleton instance
ml_predictor = OccupancyPredictor()

if __name__ == "__main__":
    print("Training and evaluating ML Occupancy Model...")
    metrics = ml_predictor.train_and_evaluate(num_samples=4000)
    print("Model training complete!")
    print(f"Algorithm:       {metrics['algorithm']}")
    print(f"Model MAE:       {metrics['model_mae']}")
    print(f"Baseline MAE:    {metrics['baseline_mae']}")
    print(f"MAE Improvement: {metrics['mae_improvement_pct']}%")
    print(f"Model RMSE:      {metrics['model_rmse']}")
    print(f"Baseline RMSE:   {metrics['baseline_rmse']}")

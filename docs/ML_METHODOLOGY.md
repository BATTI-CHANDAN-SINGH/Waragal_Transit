# AI Transportation System — Machine Learning Methodology

## 1. Problem Definition & Objectives
The core machine learning objective is to forecast passenger crowding and estimated vacant seats on a public transit bus before the vehicle reaches a passenger's target boarding stop:

$$\hat{Y}_{\text{occupancy}} = f(\mathbf{x}) \in [0, 1.3 \times \text{Capacity}]$$
$$\hat{Y}_{\text{available\_seats}} = \max(0, \text{Capacity} - \hat{Y}_{\text{occupancy}})$$

This prevents commuters from waiting for approaching buses that are already dangerously overcrowded or have no available seats.

---

## 2. Feature Engineering

| Feature | Type | Description | Rationale |
|---|---|---|---|
| `prior_occupancy` | Integer | Last verified passenger count onboard | Primary anchor for transit inertia |
| `bus_capacity` | Integer | Seated passenger limit (e.g., 40, 45, 50, 55) | Bounds maximum capacity |
| `stop_sequence_delta` | Integer | Number of downstream stops until target | Captures turnover accumulation |
| `target_stop_encoded` | Categorical | Encoded stop index along corridor | Reflects stop-specific demand weights |
| `hour_of_day` | Integer (0-23) | Hour of operation | Diurnal commute variations |
| `is_peak_hour` | Binary (0/1) | Morning (8-10) or Evening (17-20) rush | 1.6x surge in commuter boarding |
| `day_of_week` | Integer (0-6) | Monday through Sunday | Workday vs weekend transit profiles |
| `is_weekend` | Binary (0/1) | Saturday or Sunday | Lower academic & office commute demand |

---

## 3. Dataset Generation & Calibration

In the absence of live TGSRTC smart ticketing streams, the training dataset is calibrated against the authentic Warangal Tri-City corridor landmarks:
- **Kazipet Junction (`WGL_KZP_RLY`):** Heavy morning inbound arrivals from long-distance trains.
- **NIT Warangal (`WGL_NIT_MAIN`) & Kakatiya University (`WGL_KU_GATE`):** High student turnover during morning college hours (8:30-10:00 AM) and evening releases (4:30-6:00 PM).
- **Hanamkonda Bus Station (`WGL_HNK_BS`):** Massive central interchange platform with simultaneous high boarding and alighting.
- **MGM Hospital (`WGL_MGM_HOSP`):** Consistent health corridor travel throughout midday.
- **Warangal Station (`WGL_STN_MAIN`) & Fort Warangal (`WGL_FORT`):** High alighting volume at southern termini.

---

## 4. Experimental Results & Benchmark Comparison

The dataset was partitioned into an 80/20 train/test split (3,200 training observations, 800 test observations) with fixed random seed (42) to prevent data leakage.

### Benchmark Model (Naive Baseline)
$$\hat{Y}_{\text{baseline}} = \text{prior\_occupancy}$$
Assumes passenger count remains unchanged as the bus advances downstream.

### Proposed Model
`RandomForestRegressor(n_estimators=100, max_depth=12, min_samples_split=4, random_state=42)`

### Performance Metrics Comparison
| Metric | Naive Baseline | Random Forest Model | Absolute Improvement | Relative Improvement |
|---|---|---|---|---|
| **Mean Absolute Error (MAE)** | 9.496 passengers | **4.424 passengers** | **-5.072 passengers** | **+53.41%** |
| **Root Mean Squared Error (RMSE)** | 12.482 passengers | **5.762 passengers** | **-6.720 passengers** | **+53.84%** |

*Artifact location: `ml_artifacts/occupancy_predictor.joblib` and `ml_artifacts/model_metrics.json`.*

---

## 5. Confidence Score & Fallback Architecture

### Empirical Confidence Score
The model computes the inter-tree variance across the 100 decision trees in the ensemble:
$$\sigma_{\text{trees}} = \text{std}(\{\hat{y}_t\}_{t=1}^{100})$$
$$\text{Confidence Score} = \max\left(0.50, \min\left(0.95, 1.0 - \frac{\sigma_{\text{trees}}}{\text{Capacity}}\right)\right)$$
High inter-tree consensus yields confidence scores up to 95%, while volatile turnover patterns yield conservative scores.

### Graceful Fallback
If the model file is deleted or damaged, the predictor automatically falls back to a demand-weighted flow heuristic without crashing the API or frontend.

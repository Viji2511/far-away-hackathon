# Intelligent Fire Dispatch System
## Tamil Nadu Fire & Rescue Services — SSN College of Engineering


### System Architecture Overview
The framework consists of 5 interconnected layers:
1. Data Ingestion Layer - collects CAD emergency records, traffic data, weather data, and road network maps.
2. Data Processing & Feature Engineering - transforms raw data into model-ready features (incident location encoding, traffic mapping, station workload metrics).
3. Response Time Prediction Engine - estimates Total Response Time = Call Handling + Turnout + Travel Time.
4. Dispatch Optimization Engine - uses MILP optimization and reinforcement learning to determine the optimal dispatch strategy.
5. Dispatcher Interface - real-time decision support dashboard with live maps.

### Quick Start
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the full ML pipeline (training + simulation + charts)
python3 main.py

# 3. Launch the web dispatcher interface
python3 interface/app.py
# Open: http://localhost:5000
```

### File Structure
```
fire_dispatch/
├── data/generate_data.py          # Synthetic CAD record generator
????????? data/ingestion.py              # Data ingestion layer
????????? data/feature_engineering.py    # Feature engineering layer
├── models/response_time_predictor.py  # 3x Gradient Boosting models + conformal intervals
├── optimization/dispatch_optimizer.py # MILP scorer + Q-learning RL agent
├── simulation/fire_service_sim.py     # Discrete event simulation
├── interface/
│   ├── visualize.py               # Chart generation (7 charts)
│   └── app.py                     # Flask web interface
├── main.py                        # Run everything
└── outputs/                       # Generated charts (auto-created)
```

### Key Results
| Policy   | Mean RT   | P90 RT    | Within 8-min |
|----------|-----------|-----------|--------------|
| MILP+RL  | 15.60 min | 29.93 min | 32.1%        |
| Nearest  | 18.05 min | 38.59 min | 30.9%        |
| Random   | 18.54 min | 38.36 min | 28.3%        |

MILP+RL achieves **13.6% lower mean response time** vs nearest-unit baseline.
"""
main.py
--------
Master runner for the Intelligent Fire Dispatch System.
Executes all components in order:
  1. Data ingestion
  2. Data processing & feature engineering
  3. Response time prediction
  4. Dispatch optimization
  5. Dispatcher interface & simulation evaluation
  6. Visualization & reporting
"""

import sys
import os
import time
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


def separator(title: str):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


def main():
    t_start = time.time()

    separator("LAYER 1 - Data Ingestion")
    from data.ingestion import ingest_all
    data = ingest_all()
    df_cad = data["cad_records"]
    df_stations = data["stations"]
    df_traffic = data["traffic"]
    df_weather = data["weather"]
    df_road = data["road_network"]
    print(
        f"  CAD records: {len(df_cad)} | Stations: {len(df_stations)} | "
        f"Traffic rows: {len(df_traffic)} | Weather rows: {len(df_weather)} | "
        f"Road rows: {len(df_road)}"
    )

    separator("LAYER 2 - Data Processing & Feature Engineering")
    from data.feature_engineering import build_features
    df_features = build_features(
        df_cad,
        stations_df=df_stations,
        traffic_df=df_traffic,
        weather_df=df_weather,
        road_df=df_road,
    )
    print(f"  Feature table ready: {df_features.shape[0]} rows x {df_features.shape[1]} columns")

    separator("LAYER 3 - Response Time Prediction Engine")
    from models.response_time_predictor import ResponseTimePredictor
    predictor = ResponseTimePredictor()
    metrics = predictor.fit(df_features)

    separator("LAYER 4 - Dispatch Optimization (MILP + RL)")
    from optimization.dispatch_optimizer import (
        DispatchEnvironment, QLearningAgent, MILPDispatcher, DispatchOptimizer
    )
    env = DispatchEnvironment(n_appliances=20)
    agent = QLearningAgent(env)
    rewards = agent.train(n_episodes=3000)
    agent.save()
    milp = MILPDispatcher(predictor=predictor)
    optimizer = DispatchOptimizer(milp, agent)
    print(f"  RL training complete. Final avg reward: {sum(rewards[-500:]) / 500:.2f}")

    separator("LAYER 5 - Dispatcher Interface & Simulation Evaluation")
    from simulation.fire_service_sim import run_comparison
    sim_df = run_comparison()

    separator("OUTPUTS - Visualization")
    from interface.visualize import (
        plot_response_time_distributions,
        plot_feature_importance,
        plot_rl_training,
        plot_policy_comparison,
        plot_district_heatmap,
        plot_conformal_intervals,
        plot_architecture,
    )
    print("\n  Generating charts...")
    plot_response_time_distributions(df_cad)
    plot_feature_importance(predictor.feature_importance())
    plot_rl_training(rewards)
    plot_policy_comparison(sim_df)
    plot_district_heatmap(sim_df)
    plot_conformal_intervals(predictor, df_cad)
    plot_architecture()

    separator("COMPLETE")
    elapsed = time.time() - t_start
    print(f"  All outputs saved to {BASE_DIR / 'outputs'}")
    print(f"  Total runtime: {elapsed:.1f}s\n")

    print("  -- Simulation Policy Comparison --")
    cols = ["mean_response_min", "p90_response_min",
            "within_8min_pct", "coverage_failures"]
    print(sim_df[cols].to_string())
    print()

    return predictor, optimizer, sim_df, rewards


if __name__ == "__main__":
    main()

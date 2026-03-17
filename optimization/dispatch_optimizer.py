"""
optimization/dispatch_optimizer.py
------------------------------------
Two-layer dispatch optimisation:

Layer 1 — MILP-style greedy optimizer (scipy.optimize / custom solver)
  Selects the best appliance(s) for an incoming incident considering:
    - Predicted response time (from the ML model)
    - Appliance availability and type requirements
    - System-wide coverage constraint (don't leave zones uncovered)
    - Multi-appliance coordination

Layer 2 — Reinforcement Learning agent (Q-learning / tabular RL)
  Learns sequential dispatch strategies across multiple incidents,
  balancing immediate response vs. long-term coverage readiness.
"""

import numpy as np
import pandas as pd
import random
import pickle
import os
from pathlib import Path
from graph.road_network import get_travel_time
from itertools import combinations
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional

BASE_DIR = Path(__file__).resolve().parents[1]
RL_MODEL_PATH = BASE_DIR / "models" / "rl_agent.pkl"
RL_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

# ── Data structures ────────────────────────────────────────────────────────────

@dataclass
class Appliance:
    appliance_id: str
    station_id: str
    district: str
    appliance_type: str          # Water Tender, Foam, Rescue, etc.
    is_urban: bool
    available: bool = True
    eta_return: float = 0.0      # seconds until available again (if busy)
    latitude: float = 0.0
    longitude: float = 0.0


@dataclass
class Incident:
    incident_id: str
    district: str
    incident_type: str
    severity: int                # 1-4
    appliances_needed: int
    required_types: List[str]    # e.g. ["Water Tender", "Rescue Van"]
    latitude: float
    longitude: float
    is_urban: bool
    is_industrial: bool
    incident_hour: int
    weather_factor: float
    tod_factor: float


@dataclass
class DispatchRecommendation:
    incident_id: str
    recommended_appliances: List[str]
    predicted_response_time: float     # seconds (best appliance)
    confidence_interval: Tuple[float, float]
    coverage_score: float              # 0-1, system-wide coverage after dispatch
    milp_score: float
    rl_score: float
    explanation: str


# ── MILP-style optimizer ───────────────────────────────────────────────────────

class MILPDispatcher:
    """
    Greedy integer-programming-style dispatcher.
    Scores each candidate appliance by a weighted objective function
    that penalises long response time and coverage loss.
    """

    W_RESPONSE   = 0.55   # weight: minimise response time
    W_COVERAGE   = 0.30   # weight: maintain system coverage
    W_SEVERITY   = 0.15   # weight: match appliance capability to severity

    def __init__(self, predictor=None):
        self.predictor = predictor

    def _estimate_travel_seconds(self, appliance: Appliance,
                                  incident: Incident) -> float:
        """Graph-based travel time estimate using Dijkstra (dynamic weights)."""
        hour = getattr(incident, "incident_hour", 12)
        weather = getattr(incident, "weather_factor", 1.0)
        dist_map = getattr(incident, "station_distances", None)
        if isinstance(dist_map, dict):
            dist_km = dist_map.get(appliance.station_id)
            if dist_km is None:
                dist_km = dist_map.get(appliance.appliance_id)
            if dist_km is not None and dist_km >= 0:
                speed_kmh = 45 / max(incident.tod_factor, 0.5)
                return (dist_km / speed_kmh) * 3600
        travel_t = get_travel_time(
            appliance.latitude,
            appliance.longitude,
            incident.latitude,
            incident.longitude,
            hour,
            weather,
        )
        if np.isinf(travel_t) or travel_t <= 0:
            # Fallback to simple estimate if graph path is missing
            lat1, lon1 = np.radians(appliance.latitude), np.radians(appliance.longitude)
            lat2, lon2 = np.radians(incident.latitude),  np.radians(incident.longitude)
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = np.sin(dlat/2)**2 + np.cos(lat1)*np.cos(lat2)*np.sin(dlon/2)**2
            dist_km = 6371 * 2 * np.arcsin(np.sqrt(a))
            speed_kmh = 45 / max(incident.tod_factor, 0.5)
            travel_t = (dist_km / speed_kmh) * 3600
        return travel_t

    def _get_response_time(self, appliance: Appliance,
                            incident: Incident,
                            all_appliances: List[Appliance]) -> Tuple[float, float, float]:
        """Return (call_handling, turnout, travel) in seconds."""
        call_t   = np.random.normal(80, 15)
        turnout_t = np.random.normal(
            150 + (len([a for a in all_appliances if not a.available]) * 10), 30
        )
        travel_t = self._estimate_travel_seconds(appliance, incident)
        return max(20, call_t), max(30, turnout_t), max(30, travel_t)

    def _coverage_loss(self, selected_appliances: List[Appliance],
                        all_appliances: List[Appliance],
                        n_districts: int = 10) -> float:
        """
        Estimate coverage degradation (0=no loss, 1=total loss).
        Simplified: fraction of districts that would have <1 available unit.
        """
        remaining = [a for a in all_appliances
                     if a.available and a not in selected_appliances]
        districts_covered = len(set(a.district for a in remaining))
        return 1.0 - (districts_covered / n_districts)

    def score_appliance(self, appliance: Appliance, incident: Incident,
                         all_appliances: List[Appliance]) -> Dict:
        """Compute objective score for dispatching this appliance."""
        call_t, turnout_t, travel_t = self._get_response_time(
            appliance, incident, all_appliances)
        total_t = call_t + turnout_t + travel_t
        total_min = total_t / 60

        # Normalise response time to 0-1 (cap at 30 min)
        norm_response = min(total_min / 30, 1.0)

        # Coverage loss if we dispatch this appliance
        cov_loss = self._coverage_loss([appliance], all_appliances)

        # Type match score
        type_bonus = 0.2 if appliance.appliance_type in incident.required_types else 0.0

        # Combined objective (lower is better before inverting)
        raw_score = (
            self.W_RESPONSE * norm_response +
            self.W_COVERAGE * cov_loss -
            type_bonus
        )
        milp_score = 1.0 - raw_score   # higher = better

        return {
            "appliance_id":  appliance.appliance_id,
            "station_id":    appliance.station_id,
            "district":      appliance.district,
            "type":          appliance.appliance_type,
            "call_handling": round(call_t, 1),
            "turnout":       round(turnout_t, 1),
            "travel":        round(travel_t, 1),
            "total_seconds": round(total_t, 1),
            "total_minutes": round(total_min, 2),
            "cov_loss":      round(cov_loss, 3),
            "milp_score":    round(milp_score, 4),
        }

    def optimize(self, incident: Incident,
                  available_appliances: List[Appliance]) -> List[Dict]:
        """
        Return ranked list of single-appliance dispatch options.
        For multi-appliance incidents, find best combination.
        """
        if not available_appliances:
            return []

        scores = [
            self.score_appliance(a, incident, available_appliances)
            for a in available_appliances
            if a.available
        ]
        scores.sort(key=lambda x: -x["milp_score"])

        n_needed = incident.appliances_needed
        if n_needed == 1:
            return scores[:5]   # top 5 single-unit options

        # Multi-appliance: combine best units greedily
        top_candidates = scores[:min(8, len(scores))]
        combos = []
        for combo in combinations(top_candidates, min(n_needed, len(top_candidates))):
            # Best response time in the combo (first arriving)
            best_t = min(c["total_seconds"] for c in combo)
            avg_score = np.mean([c["milp_score"] for c in combo])
            combos.append({
                "units": [c["appliance_id"] for c in combo],
                "best_response_seconds": round(best_t, 1),
                "avg_milp_score": round(avg_score, 4),
                "combo_detail": combo,
            })
        combos.sort(key=lambda x: -x["avg_milp_score"])
        return combos


# ── Reinforcement Learning agent ───────────────────────────────────────────────

class DispatchEnvironment:
    """
    Markov Decision Process for sequential dispatch decisions.

    State  : (n_available, coverage_fraction, incident_severity, time_of_day_bin)
    Action : 0=dispatch nearest, 1=dispatch best coverage-preserving, 2=hold/wait
    Reward : −response_time + coverage_bonus − penalty_if_uncovered
    """
    N_STATES  = (6, 5, 4, 4)   # bins for each state dimension
    N_ACTIONS = 3

    def __init__(self, n_appliances: int = 20):
        self.n_appliances = n_appliances
        self.reset()

    def reset(self) -> Tuple:
        self.available = self.n_appliances
        self.coverage  = 1.0
        self.time_bin  = random.randint(0, 3)
        self.step_count = 0
        return self._state()

    def _state(self) -> Tuple:
        avail_bin   = min(self.available // 4, 5)
        cov_bin     = min(int(self.coverage * 4), 4)
        sev_bin     = random.randint(0, 3)          # incident severity (random)
        return (avail_bin, cov_bin, sev_bin, self.time_bin)

    def step(self, action: int) -> Tuple[Tuple, float, bool]:
        """Execute action, return (next_state, reward, done)."""
        self.step_count += 1
        severity = random.randint(1, 4)

        if action == 0:    # Dispatch nearest (fast response, ignores coverage)
            response_t   = np.random.normal(8, 2)   # minutes
            cov_penalty  = 0.15
        elif action == 1:  # Dispatch best coverage-preserving unit
            response_t   = np.random.normal(11, 2)
            cov_penalty  = 0.05
        else:              # Hold / escalate (wait for better unit)
            response_t   = np.random.normal(15, 3)
            cov_penalty  = 0.02

        self.available = max(0, self.available - 1)
        self.coverage  = max(0, self.coverage - cov_penalty)

        # Random unit return (simulate appliances coming back)
        if random.random() < 0.3:
            self.available = min(self.n_appliances, self.available + 1)
        if random.random() < 0.2:
            self.coverage = min(1.0, self.coverage + 0.1)

        self.time_bin = (self.time_bin + (1 if random.random() < 0.1 else 0)) % 4

        reward = (
            -response_t                        # minimise response time
            + self.coverage * 5                 # coverage bonus
            - (3 - severity) * 0.5             # penalise under-responding
            - (self.available < 3) * 10        # penalise running out of units
        )

        done = self.step_count >= 50
        return self._state(), reward, done


class QLearningAgent:
    """
    Tabular Q-learning agent for sequential dispatch decisions.
    Uses epsilon-greedy exploration with decaying epsilon.
    """

    def __init__(self, env: DispatchEnvironment,
                 alpha: float = 0.1,
                 gamma: float = 0.95,
                 epsilon_start: float = 1.0,
                 epsilon_end: float = 0.05,
                 epsilon_decay: float = 0.995):
        self.env = env
        self.alpha   = alpha
        self.gamma   = gamma
        self.epsilon = epsilon_start
        self.eps_end = epsilon_end
        self.eps_decay = epsilon_decay

        # Q-table: shape = state_dims × n_actions
        self.q_table = np.zeros(env.N_STATES + (env.N_ACTIONS,))
        self.training_rewards = []

    def _choose_action(self, state: Tuple) -> int:
        if random.random() < self.epsilon:
            return random.randint(0, self.env.N_ACTIONS - 1)
        return int(np.argmax(self.q_table[state]))

    def train(self, n_episodes: int = 3000) -> List[float]:
        """Train the Q-learning agent."""
        episode_rewards = []
        for ep in range(n_episodes):
            state = self.env.reset()
            total_reward = 0.0
            done = False
            while not done:
                action = self._choose_action(state)
                next_state, reward, done = self.env.step(action)
                # Q-update
                best_next = np.max(self.q_table[next_state])
                self.q_table[state][action] += self.alpha * (
                    reward + self.gamma * best_next - self.q_table[state][action]
                )
                state = next_state
                total_reward += reward

            self.epsilon = max(self.eps_end, self.epsilon * self.eps_decay)
            episode_rewards.append(total_reward)

            if (ep + 1) % 500 == 0:
                avg = np.mean(episode_rewards[-500:])
                print(f"    Episode {ep+1:4d}  avg_reward={avg:6.1f}  ε={self.epsilon:.3f}")

        self.training_rewards = episode_rewards
        return episode_rewards

    def get_action(self, state: Tuple) -> Tuple[int, str]:
        """Greedy policy action with human-readable explanation."""
        action = int(np.argmax(self.q_table[state]))
        labels = {
            0: "Dispatch nearest available unit (fast response priority)",
            1: "Dispatch coverage-preserving unit (balance readiness)",
            2: "Hold and escalate to next best unit (resource conservation)",
        }
        return action, labels[action]

    def rl_score(self, state: Tuple) -> float:
        """Return Q-value of best action (normalised 0-1) as RL recommendation score."""
        q_vals = self.q_table[state]
        q_range = q_vals.max() - q_vals.min() + 1e-9
        return float((q_vals.max() - q_vals.min()) / (abs(q_vals.min()) + q_range))

    def save(self):
        with open(RL_MODEL_PATH, "wb") as f:
            pickle.dump(self, f)

    @classmethod
    def load(cls) -> "QLearningAgent":
        with open(RL_MODEL_PATH, "rb") as f:
            return pickle.load(f)


# ── Combined dispatch system ───────────────────────────────────────────────────

class DispatchOptimizer:
    """
    Combines MILP and RL recommendations into a unified dispatch decision.
    """

    def __init__(self, milp: MILPDispatcher, rl_agent: QLearningAgent):
        self.milp = milp
        self.rl   = rl_agent

    def recommend(self, incident: Incident,
                   appliances: List[Appliance]) -> DispatchRecommendation:
        """Generate unified dispatch recommendation."""
        available = [a for a in appliances if a.available]
        n_avail   = len(available)
        coverage  = n_avail / max(len(appliances), 1)

        # MILP ranking
        milp_results = self.milp.optimize(incident, appliances)
        if not milp_results:
            return DispatchRecommendation(
                incident_id=incident.incident_id,
                recommended_appliances=[],
                predicted_response_time=999,
                confidence_interval=(0, 999),
                coverage_score=0,
                milp_score=0,
                rl_score=0,
                explanation="⚠ No available appliances — mutual aid required.",
            )

        # RL state and recommendation
        avail_bin  = min(n_avail // 4, 5)
        cov_bin    = min(int(coverage * 4), 4)
        sev_bin    = min(incident.severity - 1, 3)
        time_bin   = min(incident.incident_hour // 6, 3)
        rl_state   = (avail_bin, cov_bin, sev_bin, time_bin)
        rl_action, rl_explanation = self.rl.get_action(rl_state)
        rl_score   = self.rl.rl_score(rl_state)

        # Select recommended appliances
        if incident.appliances_needed == 1 or not isinstance(milp_results[0], dict) or "units" not in milp_results[0]:
            top = milp_results[0]
            recommended = [top["appliance_id"]]
            best_time   = top["total_seconds"]
            milp_score  = top["milp_score"]
        else:
            top  = milp_results[0]
            recommended = top["units"]
            best_time   = top["best_response_seconds"]
            milp_score  = top["avg_milp_score"]

        # Confidence interval (±20% as proxy — predictor CI is more precise)
        low  = best_time * 0.80
        high = best_time * 1.25

        # Combined coverage score (post-dispatch)
        n_dispatched = len(recommended)
        post_cov = max(0, (n_avail - n_dispatched) / max(len(appliances), 1))

        explanation = (
            f"MILP recommends {recommended} with est. response "
            f"{best_time/60:.1f} min. "
            f"RL strategy: '{rl_explanation}'. "
            f"Post-dispatch coverage: {post_cov*100:.0f}%."
        )

        return DispatchRecommendation(
            incident_id=incident.incident_id,
            recommended_appliances=recommended,
            predicted_response_time=round(best_time, 1),
            confidence_interval=(round(low, 1), round(high, 1)),
            coverage_score=round(post_cov, 3),
            milp_score=round(milp_score, 4),
            rl_score=round(rl_score, 4),
            explanation=explanation,
        )


# ── Training entry point ───────────────────────────────────────────────────────

def train_optimizer() -> DispatchOptimizer:
    print("=" * 60)
    print("DISPATCH OPTIMISATION ENGINE — Training")
    print("=" * 60)

    print("\n[1/2] Training RL agent (Q-learning)...")
    env   = DispatchEnvironment(n_appliances=20)
    agent = QLearningAgent(env)
    rewards = agent.train(n_episodes=3000)
    agent.save()
    print(f"      Final avg reward (last 500 eps): {np.mean(rewards[-500:]):.2f}")

    print("\n[2/2] Initialising MILP dispatcher...")
    milp = MILPDispatcher()

    optimizer = DispatchOptimizer(milp, agent)
    print("      Done.\n")

    # Demo
    print("[Demo] Generating sample dispatch recommendation...")
    sample_appliances = [
        Appliance(f"APP{i:02d}", f"STN{i//3:02d}", "Chennai",
                  ["Water Tender","Foam Tender","Rescue Van","Aerial Platform","Hazmat Unit"][i%5],
                  is_urban=True, available=(i % 4 != 0),
                  latitude=13.0 + i*0.05, longitude=80.2 + i*0.03)
        for i in range(15)
    ]
    sample_incident = Incident(
        incident_id="INC_DEMO",
        district="Chennai",
        incident_type="Structure Fire",
        severity=3,
        appliances_needed=2,
        required_types=["Water Tender", "Rescue Van"],
        latitude=13.08, longitude=80.27,
        is_urban=True, is_industrial=False,
        incident_hour=18, weather_factor=1.45, tod_factor=1.6,
    )
    rec = optimizer.recommend(sample_incident, sample_appliances)
    print(f"\n  Incident : {rec.incident_id}")
    print(f"  Units    : {rec.recommended_appliances}")
    print(f"  Est. RT  : {rec.predicted_response_time/60:.1f} min "
          f"(CI: {rec.confidence_interval[0]/60:.1f}–{rec.confidence_interval[1]/60:.1f} min)")
    print(f"  Coverage : {rec.coverage_score*100:.0f}% post-dispatch")
    print(f"  MILP score: {rec.milp_score}  RL score: {rec.rl_score}")
    print(f"\n  Explanation:\n  {rec.explanation}")

    return optimizer


if __name__ == "__main__":
    train_optimizer()

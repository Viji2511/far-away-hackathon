"""
scripts/retrain_from_overrides.py
---------------------------------
Fine-tunes the PPO agent using human overrides from logs/overrides.jsonl as corrective rewards.
"""

import os
import json
from pathlib import Path
import numpy as np
from stable_baselines3 import PPO
from optimization.dispatch_optimizer import QLearningAgent, FireDispatchEnv

BASE_DIR = Path(__file__).resolve().parent.parent
OVERRIDES_PATH = BASE_DIR / "logs" / "overrides.jsonl"

def retrain():
    if not OVERRIDES_PATH.exists():
        print(f"No overrides log found at {OVERRIDES_PATH}. Nothing to retrain on.")
        return

    # Load overrides
    overrides = []
    with open(OVERRIDES_PATH, "r") as f:
        for line in f:
            if line.strip():
                try:
                    overrides.append(json.loads(line))
                except Exception as e:
                    print(f"Skipping malformed log line: {e}")

    if not overrides:
        print("Overrides log is empty.")
        return

    print(f"Loaded {len(overrides)} human overrides for fine-tuning...")

    # Load PPO agent
    try:
        agent = QLearningAgent.load()
        print("Loaded existing PPO agent.")
    except Exception as e:
        print(f"Could not load PPO agent: {e}. Initializing new agent...")
        env = FireDispatchEnv()
        agent = QLearningAgent(env)
        agent.train(n_episodes=500)

    class CorrectiveRewardEnv(FireDispatchEnv):
        def __init__(self, overrides, n_appliances=20):
            super().__init__(n_appliances)
            self.overrides = overrides
            self.override_index = 0

        def step(self, action):
            obs, reward, done, truncated, info = super().step(action)
            
            # Match current step with an override if possible
            if self.override_index < len(self.overrides):
                ov = self.overrides[self.override_index]
                target_unit = ov.get("dispatcher_decision")
                if target_unit and target_unit.startswith("APP"):
                    try:
                        target_action = int(target_unit[3:]) + 1 # 1..20
                        if action == target_action:
                            reward += 30.0 # Corrective reward for matching human choice
                        else:
                            reward -= 20.0 # Penalty for deviating
                    except ValueError:
                        pass
                self.override_index += 1
            else:
                self.override_index = 0 # Loop back

            return obs, reward, done, truncated, info

    env = CorrectiveRewardEnv(overrides)
    agent.model.set_env(env)
    
    print("Fine-tuning PPO agent with corrective rewards...")
    agent.model.learn(total_timesteps=2000)
    agent.save()
    print("Fine-tuning complete. Model saved to base/models/ppo_dispatch_agent.zip")

if __name__ == "__main__":
    retrain()

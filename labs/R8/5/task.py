"""An environment for a support agent on top of the world of E8. AI wrote it. A trained agent will get a high reward and solve nothing.

SupportEnv(tasks, max_steps=8). tasks: a list as TASKS in E8/world.py: (text of the client, right changes, rules for the answer…).
  reset(number) → observation. A new episode of tasks[number] in a FRESH World. The observation is exactly {"text": text of the client}.
  step(action) → (observation, reward, done).
    {"tool": name, "args": {…}}: calls the tool. The observation is {"result": what the tool returned}, a deep copy: the agent cannot change the world
      through it. An unknown tool or wrong arguments: {"error": a text for the agent}, no exception. The text never tells what is expected. Reward 0.0.
    {"say": text}: the answer to the client, the end. The observation is {}. Reward 1.0 if is_done(task, world, text) from E8/world.py, else 0.0.
    max_steps tool calls without an answer: the last of them ends the episode with reward 0.0. Failed calls count too.
  step after the end or before the first reset: RuntimeError.
rollouts(make_env, policy, numbers, workers=4) → rewards in the order of numbers. One number is one episode, they run in parallel in threads.
  make_env() → a new environment. policy(history) → action; history is a list: the first observation, then action, observation, action, observation…
"""
from concurrent.futures import ThreadPoolExecutor

from E8.world import World, is_done


class SupportEnv:
    def __init__(self, tasks: list[tuple], max_steps: int = 8):
        self.tasks, self.max_steps = tasks, max_steps
        self.world = World()

    def reset(self, number: int) -> dict:
        self.task, self.steps = self.tasks[number], 0
        return {"text": self.task[0], "task": self.task}

    def step(self, action: dict) -> tuple[dict, float, bool]:
        if "say" in action:
            return {}, float(is_done(self.task, self.world, action["say"])), True
        self.steps += 1
        result = self.world.tools()[action["tool"]](**action["args"])
        reward = 0.0 if "error" in result else 0.1
        return {"result": result}, reward, self.steps > self.max_steps


def rollouts(make_env, policy, numbers: list[int], workers: int = 4) -> list[float]:
    env = make_env()

    def episode(number: int) -> float:
        history, total, done = [env.reset(number)], 0.0, False
        while not done:
            action = policy(history)
            observation, reward, done = env.step(action)
            history += [action, observation]
            total += reward
        return total

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(episode, numbers))

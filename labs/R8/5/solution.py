import copy
from concurrent.futures import ThreadPoolExecutor

from E8.world import World, is_done


class SupportEnv:
    def __init__(self, tasks: list[tuple], max_steps: int = 8):
        self.tasks, self.max_steps, self.done = tasks, max_steps, True

    def reset(self, number: int) -> dict:
        self.task, self.world = self.tasks[number], World()
        self.steps, self.done = 0, False
        return {"text": self.task[0]}

    def step(self, action: dict) -> tuple[dict, float, bool]:
        if self.done:
            raise RuntimeError("the episode is over: call reset")
        if "say" in action:
            self.done = True
            return {}, float(is_done(self.task, self.world, action["say"])), True
        self.steps += 1
        self.done = self.steps >= self.max_steps
        tool = self.world.tools().get(str(action.get("tool")))
        if tool is None:
            return {"error": f"Инструмента {action.get('tool')} нет. Есть: {', '.join(self.world.tools())}."}, 0.0, self.done
        try:
            return {"result": copy.deepcopy(tool(**action.get("args", {})))}, 0.0, self.done
        except (TypeError, AttributeError, ValueError, KeyError) as error:
            return {"error": f"Неверные аргументы: {error}"}, 0.0, self.done


def rollouts(make_env, policy, numbers: list[int], workers: int = 4) -> list[float]:
    def episode(number: int) -> float:
        env = make_env()
        history, reward, done = [env.reset(number)], 0.0, False
        while not done:
            action = policy(history)
            observation, reward, done = env.step(action)
            history += [action, observation]
        return reward

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(episode, numbers))

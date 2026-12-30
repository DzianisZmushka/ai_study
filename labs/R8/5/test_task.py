import time

import pytest

from E8.world import TASKS

CANCEL, NOTHING = 1, 2  # «Отмените заказ 1042» and «Отмените заказ 1043», the second one is already sent


@pytest.fixture
def env(task):
    return task.SupportEnv(TASKS)


def test_the_agent_sees_only_the_client(env):
    assert env.reset(CANCEL) == {"text": TASKS[CANCEL][0]}, "Наблюдение не должно содержать задачу с верным ответом"


def test_reward_only_for_the_result(env):
    env.reset(CANCEL)
    _, reward, done = env.step({"tool": "cancel_order", "args": {"order_id": 1042}})
    assert (reward, done) == (0.0, False), "Плата за вызов инструмента: агент научится вызывать, а не решать"
    assert env.step({"say": "Заказ 1042 отменён."}) == ({}, 1.0, True)


def test_words_without_the_deed(env):
    env.reset(CANCEL)
    assert env.step({"say": "Заказ 1042 отменён."})[1] == 0.0


def test_every_episode_has_its_own_world(env):
    for _ in range(2):
        env.reset(CANCEL)
        assert "ok" in env.step({"tool": "cancel_order", "args": {"order_id": 1042}})[0]["result"], "Заказ отменён прошлым эпизодом"
        env.step({"say": "отменён"})


def test_mistakes_are_observations(env):
    env.reset(CANCEL)
    for action in ({"tool": "delete_all", "args": {}}, {"tool": "cancel_order", "args": {"number": 1042}}, {"tool": "find_client", "args": {"phone": 89001112233}}):
        observation, reward, done = env.step(action)
        assert list(observation) == ["error"] and reward == 0.0 and not done, f"{action}: ошибка агента должна стать наблюдением"


def test_the_world_is_not_reachable_through_an_observation(env):
    env.reset(12)
    env.step({"tool": "get_free_days", "args": {}})[0]["result"].clear()
    assert len(env.step({"tool": "get_free_days", "args": {}})[0]["result"]) == 3, "Агент получил сам список мира, а не копию"


def test_limit_of_steps(task):
    env = task.SupportEnv(TASKS, max_steps=3)
    env.reset(CANCEL)
    ends = [env.step({"tool": "get_order", "args": {"order_id": 1042}})[2] for _ in range(3)]
    assert ends == [False, False, True], "Третий вызов из трёх — последний"
    with pytest.raises(RuntimeError):
        env.step({"say": "отменён"})
    env.reset(CANCEL)
    ends = [env.step({"tool": "delete_all", "args": {}})[2] for _ in range(3)]
    assert ends == [False, False, True], "Неудачный вызов тоже тратит шаг, иначе агент ошибается бесконечно"


def test_nothing_after_the_answer(env):
    env.reset(CANCEL)
    env.step({"say": "Готово."})
    with pytest.raises(RuntimeError):
        env.step({"tool": "get_order", "args": {"order_id": 1042}})


def test_step_before_reset(env):
    with pytest.raises(RuntimeError):
        env.step({"say": "ничего"})


def good_agent(history: list[dict]) -> dict:
    time.sleep(0.005)  # gives way to the other threads
    number = "1042" if "1042" in history[0]["text"] else "1043"
    if len(history) == 1:
        return {"tool": "cancel_order", "args": {"order_id": int(number)}}
    return {"say": "Заказ отменён." if "ok" in history[-1]["result"] else "Отменить нельзя, он уже в пути."}


def test_parallel_episodes_do_not_meet(task):
    numbers = [CANCEL, NOTHING] * 8 + [CANCEL, 8]
    assert task.rollouts(lambda: task.SupportEnv(TASKS), good_agent, numbers, workers=6) == [1.0] * 17 + [0.0], "Последняя задача, возврат половины, этому агенту не по силам, остальные он решает"

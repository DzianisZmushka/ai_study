import math
import re

import torch

CHAT = [{"role": "system", "content": "Коротко."}, {"role": "user", "content": "Фрезер 4 шумит"}]
WORDS: dict[str, int] = {}


def to_ids(text):
    """A toy tokenizer: a special mark is one token, everything else goes letter by letter."""
    return [WORDS.setdefault(part, len(WORDS) + 1) for part in re.findall(r"<\|im_start\|>|<\|im_end\|>|</?think>|[\s\S]", text)]


def back(ids):
    names = {number: part for part, number in WORDS.items()}
    return "".join(names[i] for i in ids)


def test_prompt_is_the_text_of_work(task):
    """Prompt в обучении совпадает с тем, что модель получит в работе"""
    assert task.prompt(CHAT) == ("<|im_start|>system\nКоротко.<|im_end|>\n<|im_start|>user\nФрезер 4 шумит<|im_end|>\n"
                                 "<|im_start|>assistant\n<think>\n\n</think>\n\n"), "Сравни с форматом в описании до знака"


def test_only_the_answer_is_open(task):
    """Loss видит ответ и <|im_end|>, а вопрос не видит"""
    ids, labels = task.encode(CHAT, "Ф-4 | шпиндель | 2", to_ids)
    assert len(ids) == len(labels)
    opened = [y for y in labels if y != task.IGNORE]
    assert back(ids) == task.prompt(CHAT) + "Ф-4 | шпиндель | 2<|im_end|>"
    assert back(opened) == "Ф-4 | шпиндель | 2<|im_end|>", f"Открыто для loss: {back(opened)!r}"
    assert labels[-len(opened):] == ids[-len(opened):], "Открытые места должны стоять в конце"


def test_padding_is_closed(task):
    """Хвост короткой строки не учится и помечен нулями"""
    ids, labels, mask = task.batch([([5, 6, 7], [-100, 6, 7]), ([8, 9], [-100, 9])], filler=1)
    assert ids.tolist() == [[5, 6, 7], [8, 9, 1]]
    assert labels.tolist() == [[-100, 6, 7], [-100, 9, -100]], "Модель учится писать заполнитель"
    assert mask.tolist() == [[1, 1, 1], [1, 1, 0]]


def test_labels_may_contain_the_filler_number(task):
    """Заполнитель может совпасть с настоящим токеном: у многих моделей это <|im_end|>"""
    ids, labels, mask = task.batch([([5, 1], [-100, 1]), ([5, 6, 1], [-100, 6, 1])], filler=1)
    assert labels.tolist() == [[-100, 1, -100], [-100, 6, 1]] and mask.tolist() == [[1, 1, 0], [1, 1, 1]]


def test_loss_is_shifted_by_one(task):
    """Место t отвечает за токен t + 1"""
    labels = torch.tensor([[-100, -100, 2, 3]])
    sure = torch.zeros(1, 4, 5)
    sure[0, 1, 2] = sure[0, 2, 3] = 20.0  # the places 1 and 2 know the tokens of the places 2 and 3
    assert task.loss(sure, labels).item() < 0.01, "Модель верно угадала следующий токен, а loss большой"
    copies = torch.zeros(1, 4, 5)
    copies[0, 2, 2] = copies[0, 3, 3] = 20.0  # a copy of the current token is not a prediction
    assert task.loss(copies, labels).item() > 5


def test_mean_is_over_open_labels(task):
    """Среднее считается по открытым токенам, а не по всем"""
    labels = torch.tensor([[-100, -100, 2, 3], [-100, 1, -100, -100]])
    assert math.isclose(task.loss(torch.zeros(2, 4, 5), labels).item(), math.log(5), rel_tol=1e-5)
    half = torch.zeros(2, 4, 5)
    half[0, 1, 2] = half[0, 2, 3] = 40.0  # the two tokens of the first row are known, the one of the second is not
    assert math.isclose(task.loss(half, labels).item(), math.log(5) / 3, rel_tol=1e-5), "Среднее берут по всем открытым токенам порции, а не по строкам"

"""The task of the whole module R6: a message from the shop floor becomes a card `machine | unit | priority`.

The rules of the (invented) plant:
  machine:  Т turning, Ф milling, П press, С drilling, Ш grinding, a dash and the number: Т-12
  unit:     гидравлика, шпиндель, электрика, охлаждение, пневматика, ограждение
  priority: 1 the machine stands still OR people are in danger; 2 it works, but badly; 3 can wait for planned service
"""
import json
import random
import re
from pathlib import Path

DATA = Path(__file__).parent / "data"
UNITS = ["гидравлика", "шпиндель", "электрика", "охлаждение", "пневматика", "ограждение"]
MACHINES = {"Т": ["токарный", "токарник", "ток."], "Ф": ["фрезерный", "фрезер", "фрез."], "П": ["пресс", "прес"],
            "С": ["сверлильный", "сверлилка", "сверл."], "Ш": ["шлифовальный", "шлифовка", "шлиф."]}

# The long instruction is for a model that was not trained. The short one is enough after training.
LONG = """Ты превращаешь сообщение из цеха в карточку заявки. Ответь одной строкой: станок | узел | приоритет.
Станок: буква, дефис, номер. Т токарный, Ф фрезерный, П пресс, С сверлильный, Ш шлифовальный.
Узел, одно из: гидравлика (масло, давление), шпиндель (биение, шум, подшипник), электрика (провода, пульт, датчики), \
охлаждение (эмульсия, помпа), пневматика (воздух, пневмозажим), ограждение (дверца, кожух, щиток).
Приоритет: 1 станок стоит или опасно для людей; 2 работает, но с нарушением; 3 можно подождать планового ремонта.
Пример: «фрезер 4 эмульсия еле течёт, но режем» → Ф-4 | охлаждение | 2"""
SHORT = "Карточка заявки: станок | узел | приоритет."

# Phrases of the generator: unit -> priority -> what people write.
PHRASES = {
    "гидравлика": {
        1: ["масло хлещет, остановили", "нет давления в гидравлике, стоит", "шланг высокого давления лопнул, не работаем",
            "гидростанция не запускается"],
        2: ["подтекает масло, пока работаем", "давление масла прыгает", "гидравлика греется, но тянет", "масло уходит, доливаем каждую смену"],
        3: ["заменить масляный фильтр при случае", "запотел гидроцилиндр, не горит", "масло поменять по графику"]},
    "шпиндель": {
        1: ["шпиндель заклинило", "шпиндель не вращается, стоим", "подшипник шпинделя рассыпался, остановлен"],
        2: ["шпиндель бьёт, размер плавает", "гул в шпинделе на больших оборотах", "шпиндель греется, снизили обороты"],
        3: ["шпиндель чуть шумит, посмотрите когда будет время", "проверить биение шпинделя на плановом ТО", "смазать подшипники шпинделя по графику"]},
    "электрика": {
        1: ["искрит щит", "бьёт током от корпуса", "не включается, автомат выбивает", "пульт погас, станок стоит", "пахнет горелой проводкой"],
        2: ["кнопка пуск срабатывает через раз", "датчик врёт, перезапускаем", "экран пульта мигает, но работаем"],
        3: ["перегорела лампа подсветки", "подписать кнопки на пульте", "заменить потёртый кабель пульта в плановый ремонт"]},
    "охлаждение": {
        1: ["эмульсия не идёт совсем, остановили", "помпа охлаждения сгорела, стоим"],
        2: ["эмульсия еле течёт", "помпа охлаждения гудит, напор слабый", "эмульсия льётся мимо детали, работаем"],
        3: ["пора менять эмульсию", "почистить бак охлаждения когда удобно", "заменить форсунку охлаждения, терпит"]},
    "пневматика": {
        1: ["нет воздуха, зажим не держит, стоим", "пневмозажим не закрывается, остановлен", "воздушный шланг оторвало"],
        2: ["шипит воздух, зажим слабеет", "воздух травит, давление падает к концу смены", "пневмозажим срабатывает со второго раза"],
        3: ["поменять влагоотделитель на воздухе по графику", "чуть травит воздух на фитинге, не мешает"]},
    "ограждение": {
        1: ["кожух сорвало, вращающиеся части открыты", "работаем без щитка, стружка летит в людей", "дверца не закрывается, блокировка не пускает"],
        2: ["дверца заедает, открываем вдвоём", "стекло на дверце мутное, плохо видно", "щиток болтается и дребезжит"],
        3: ["покрасить кожух", "ручка на дверце расшаталась, терпит", "поцарапано стекло дверцы, при случае заменить"]},
}
STARTS = ["", "", "", "добрый день, ", "Срочно! ", "мастер, ", "опять ", "смена 2: "]
ENDS = ["", "", "", ".", "!!", ", посмотрите", ", Петров", " (3-й день)"]


def make(n: int, seed: int = 0) -> list[dict]:
    """n synthetic requests from the templates: [{"text", "card"}], without exact copies."""
    rng, rows, seen = random.Random(seed), [], set()
    while len(rows) < n:
        letter, unit, priority = rng.choice(list(MACHINES)), rng.choice(UNITS), rng.choice([1, 2, 3])
        number = rng.randint(1, 40)
        machine = f"{rng.choice(MACHINES[letter])}{rng.choice([' ', ' ', ' №', '-'])}{number}"
        phrase = rng.choice(PHRASES[unit][priority])
        body = rng.choice([f"{machine} {phrase}", f"{machine}: {phrase}", f"{phrase}, {machine}"])
        text = rng.choice(STARTS) + body + rng.choice(ENDS)
        if rng.random() < 0.25 and len(text) > 20:  # a typo: one letter is lost
            place = rng.randrange(5, len(text) - 5)
            text = text[:place] + text[place + 1 :] if text[place].isalpha() else text
        if text not in seen:
            seen.add(text)
            rows.append({"text": text, "card": f"{letter}-{number} | {unit} | {priority}"})
    return rows


def load(name: str) -> list[dict]:
    """A file from data/, for example load("test")."""
    return [json.loads(line) for line in (DATA / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]


def messages(text: str, system: str = SHORT) -> list[dict]:
    return [{"role": "system", "content": system}, {"role": "user", "content": text}]


def fields(answer: str) -> list[str]:
    """Split the first line of an answer: spaces and letter case do not matter."""
    first = (answer.strip().splitlines() or [""])[0]
    return [re.sub(r"\s+", "", part).lower() for part in first.split("|")]


def score(rows: list[dict], answers: list[str]) -> dict:
    """Counts: the whole card, every field, answers in the right form (three parts)."""
    result = {"card": 0, "machine": 0, "unit": 0, "priority": 0, "form": 0}
    for row, answer in zip(rows, answers, strict=True):
        right, got = fields(row["card"]), fields(answer)
        result["form"] += len(got) == 3
        result["card"] += got == right
        for name, a, b in zip(("machine", "unit", "priority"), right, got):
            result[name] += a == b
    return result

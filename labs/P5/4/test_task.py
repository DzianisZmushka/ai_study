import copy

import pytest

# The case of the module: the estimate from P5.3, the economics from P5.4.
WORKS = [[6, 9, 18], [6, 10, 20], [8, 13, 36], [7, 11, 21], [6, 10, 20], [8, 12, 22],
         [10, 16, 46], [5, 8, 17], [5, 8, 23], [12, 17, 28], [6, 9, 18]]
GOOD = {
    "estimate": {
        "rate": 30_000, "management": 0.15, "equipment": 2400,
        "works": [{"name": f"work {i}", "days": days} for i, days in enumerate(WORKS)],
        "assumptions": [{"id": "D1", "days": 10}, {"id": "D2", "days": 15}],
    },
    "economics": {
        "invest": 7950, "monthly_cost": 150, "monthly_effect": 609, "ramp": [0.25, 0.5, 0.75],
        "effects": [{"name": "vacancies", "money": 312}, {"name": "contractors", "money": 297}],
    },
    "risks": [
        {"id": "scans", "damage": 300, "assumption": "D1"},
        {"id": "api", "damage": 450, "assumption": "D2"},
        {"id": "habit", "damage": 1290, "assumption": None},
    ],
    "proposal": {
        "low": 7230, "high": 7950, "ask": 1550, "payback": 20,
        "stages": [{"name": "check", "low": 1360, "high": 1550}, {"name": "pilot", "low": 3220, "high": 3670},
                   {"name": "release", "low": 2650, "high": 2730}],
    },
}


@pytest.fixture
def project():
    return copy.deepcopy(GOOD)


def test_rounded_documents_agree(task, project):
    assert task.mismatches(project) == [], "Документы согласованы: 7950 и 7946 отличаются только округлением"
    assert project == GOOD, "Исходные данные менять нельзя"


def test_price_checks_the_upper_bound(task, project):
    project["proposal"]["high"] = project["economics"]["invest"] = 7400
    project["proposal"]["stages"] = [{"name": "all", "low": 7230, "high": 7400}]
    project["proposal"]["ask"] = 7400
    project["proposal"]["payback"] = 19
    assert task.mismatches(project) == ["price"], "Верхняя цена должна получаться из оценки, а не из желания"


def test_small_money_is_checked_too(task, project):
    project["proposal"]["ask"] = 1360
    assert task.mismatches(project) == ["ask"], "190 тысяч — это 12% от цены этапа, а не округление"


def test_stages_low(task, project):
    project["proposal"]["stages"][1]["low"] = 2900
    assert task.mismatches(project) == ["stages"], "Нижняя граница этапов тоже должна сходиться"
    project["proposal"]["stages"][1] |= {"low": 3220, "high": 4000}
    assert task.mismatches(project) == ["stages"], "И верхняя тоже"


def test_invest_is_the_worse_price(task, project):
    project["economics"]["invest"] = 7230
    project["proposal"]["payback"] = 18
    assert task.mismatches(project) == ["invest"], "Экономика по нижней границе льстит проекту"


def test_effect_is_the_sum_of_parts(task, project):
    project["economics"]["effects"][0]["money"] = 383
    assert task.mismatches(project) == ["effect"]


def test_payback_with_cost_and_ramp(task, project):
    project["proposal"]["payback"] = 13
    assert task.mismatches(project) == ["payback"], "13 месяцев выходит, если забыть расходы и разгон"


def test_never_pays_back(task, project):
    project["economics"] |= {"monthly_effect": 148.5, "effects": [{"name": "contractors", "money": 148.5}]}
    project["proposal"]["payback"] = None
    assert task.mismatches(project) == [], "None в предложении верен: 148,5 меньше расходов"
    project["proposal"]["payback"] = 54
    assert task.mismatches(project) == ["payback"]


def test_risks_match_assumptions(task, project):
    project["risks"][0]["damage"] = 200
    project["estimate"]["assumptions"].pop()
    assert task.mismatches(project) == ["risk:scans", "risk:api"], "Риск ссылается на допущение, которого в оценке нет"


def test_all_mismatches_in_order(task, project):
    project["proposal"]["low"] = 6000
    project["proposal"]["ask"] = 1000
    project["proposal"]["payback"] = 12
    project["risks"][1]["damage"] = 45
    assert task.mismatches(project) == ["price", "stages", "ask", "payback", "risk:api"], "Нужны все расхождения сразу"

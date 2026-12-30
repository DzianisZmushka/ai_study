def test_headers_and_footers(task):
    pages = [f"ООО «Бариста»\nПрайс 2026\nтекст {i}\nслово {'абвг'[i - 1]}\nстр. {i} из 4" for i in range(1, 5)]
    assert task.clean(pages) == "\n".join(f"текст {i}\nслово {'абвг'[i - 1]}" for i in range(1, 5))


def test_the_same_words_in_the_middle_stay(task):
    pages = ["Шапка\nа\nб\nШапка\nв\nг\nд", "Шапка\nе\nж\nз\nи", "Шапка\nк\nл\nм\nн"]
    assert task.clean(pages).splitlines().count("Шапка") == 1


def test_few_pages_are_not_touched(task):
    assert task.clean(["Шапка\nа", "Шапка\nб"]) == "Шапка\nа\nШапка\nб"


def test_hyphens(task):
    assert task.clean(["договор обслу-\nживания Nero-\n400 кофе-\nМашина"]) == "договор обслуживания Nero-\n400 кофе-\nМашина"


def test_word_over_the_page_border(task):
    pages = ["Низ\nа\nбез\nгаран-\nстр. 1", "Верх\nтии нет\nв\nг\nстр. 2", "я\nк\nл\nм\nстр. 3"]
    assert "гарантии нет" not in task.clean(pages[:1]) and "Верх" in task.clean(pages)
    assert "гарантии" in task.clean([pages[0], pages[1].replace("Верх\n", ""), pages[2]])


def test_rows(task):
    table = [["Модель", "Цена", "Чашек"], ["Nero\n200", "63 000", None], ["", None, ""], ["Nero 400", "136 000", "120"]]
    assert task.rows_to_text(table, "Прайс 2026") == [
        "Прайс 2026: Модель = Nero 200; Цена = 63 000", "Прайс 2026: Модель = Nero 400; Цена = 136 000; Чашек = 120"]


def test_merged_cell(task):
    table = [["Тариф", "Услуга"], ["Полный", "профилактика"], [None, "запчасти"], ["Базовый", "выезд"]]
    assert task.rows_to_text(table) == ["Тариф = Полный; Услуга = профилактика", "Тариф = Полный; Услуга = запчасти",
                                        "Тариф = Базовый; Услуга = выезд"]

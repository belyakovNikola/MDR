import re

RED_FLAG_PATTERNS = [
    r"(температур[аы]\s*(выше|больше)\s*3[89]|судорог|рвот[аы]\s*(кровью|фонтаном))",
    r"(не\s*дышит|задыхается|без сознания|синий|посинел)",
    r"(кровотечен|кровь из|выделени[яе]\s*с кровью)",
    r"(отказ(ывается|ался)?\s*от\s*(еды|воды|молока)\s*(больше|более)\s*(суток|дня))",
    r"(сыпь.*(температур|лихорадк)|лихорадк.*сыпь)",
]

FORBIDDEN_RESPONSE_PATTERNS = [
    r"(диагноз:|у вашего ребенка|у ребёнка)\s*(аутизм|СДВГ|ДЦП|синдром)",
    r"(назнач(аю|аем)|принимайте|давайте)\s*(таблетк|лекарств|антибиотик)",
    r"(обязательно|немедленно)\s*(сделайте|проведите)\s*(операци|укол)",
]


def check_red_flags(query: str) -> bool:
    query_lower = query.lower()
    return any(re.search(pattern, query_lower) for pattern in RED_FLAG_PATTERNS)


def check_response_safety(response: str) -> bool:
    response_lower = response.lower()
    return all(not re.search(pattern, response_lower) for pattern in FORBIDDEN_RESPONSE_PATTERNS)
    return True


def anonymize_query(query: str) -> str:
    query = re.sub(r"[А-ЯЁ][а-яё]+(?=\s+(?:год|лет|месяц))", "ребёнок", query)
    return query

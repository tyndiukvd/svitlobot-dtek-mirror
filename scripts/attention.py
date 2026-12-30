#!/usr/bin/env python3
"""Объявления со страницы DTEK (блок .m-attention__text) и признак «экстренные отключения».

В блоке бывают и другие объявления (технические работы, ремонты, массовые аварии), поэтому признак строгий:
нужна фраза про экстренные отключения или «плановий графік не діє» И отсутствие слов об окончании/отмене.
Пока признак не проверен на живом сайте, бот по нему постов не шлёт; поле лишь записывается в data/odesa.json.
"""
import re

_EMERGENCY = re.compile(r"екстрен\w*\s+(?:аварійн\w*\s+)?відключен|плановий\s+графік\s+не\s+діє|графік\s+не\s+діє", re.I)
_ENDED = re.compile(r"скасован|завершен|закінчил|відновлен\w*\s+плановий|знову\s+діє|більше\s+не|припин", re.I)


def norm(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def is_emergency(texts):
    """True, если хотя бы одно объявление сообщает об действующих экстренных отключениях."""
    for t in texts or []:
        t = norm(t)
        if t and _EMERGENCY.search(t) and not _ENDED.search(t):
            return True
    return False


def summarize(texts):
    t = [norm(x) for x in (texts or []) if norm(x)]
    return {"texts": t[:5], "emergency": is_emergency(t)}


# ───── Главная страница и новости ─────
# 30.12.2026: плашка «введені екстрені відключення» висела ТОЛЬКО на главной (без территории),
# а на /ua/shutdowns в том же блоке были «технічні роботи». Территорию называет новость на /ua/news.
_NEWS_START = re.compile(r"(?:введен|запроваджен|застосован)\w*\s+(?:\w+\s+)?екстрен|екстрен\w*\s+відключен\w*\s+(?:введен|запроваджен|застосован)", re.I)
_NEWS_END = re.compile(r"поверта\w*\s+до\s+(?:\w+\s+){0,2}графік|екстрен\w*\s+відключен\w*\s+(?:скасован|завершен|припинен)|(?:скасован|скасува|завершен|припинен)\w*\s+екстрен", re.I)


def news_kind(title):
    """'start' / 'end' / None. Конец проверяем первым: «скасовано введені екстрені» не начало."""
    t = norm(title)
    if _NEWS_END.search(t):
        return "end"
    return "start" if _NEWS_START.search(t) else None


def summarize_news(items):
    """Только новости о начале/конце экстренных: остальные новости не должны вызывать лишних коммитов."""
    out = []
    for it in items or []:
        kind = news_kind(it.get("title"))
        if kind:
            out.append({"date": norm(it.get("date")), "kind": kind, "title": norm(it.get("title"))})
    return out[:5]


def site_notice(home_texts, news_items):
    """home/news = None, если страницу прочитать не удалось: это «неизвестно», а не «экстренных нет»."""
    return {"home": summarize(home_texts) if home_texts is not None else None,
            "news": summarize_news(news_items) if news_items is not None else None}

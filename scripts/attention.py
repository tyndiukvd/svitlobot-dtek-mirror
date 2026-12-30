#!/usr/bin/env python3
"""Объявления со страницы DTEK (блок .m-attention__text) и признак «экстренные отключения».

В блоке бывают и другие объявления (технические работы, ремонты, массовые аварии), поэтому признак строгий:
нужна фраза про экстренные отключения или «плановий графік не діє» И отсутствие слов об окончании/отмене.
Пока признак не проверен на живом сайте, бот по нему постов не шлёт (читает только outage-data-ua); поле лишь записывается в data/odesa.json.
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

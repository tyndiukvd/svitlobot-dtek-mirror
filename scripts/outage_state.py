#!/usr/bin/env python3
"""Состояние блокировки DTEK: редкий опрос и письмо о сбое (хранится в ветке heartbeat рядом с heartbeat.json).

gate     в начале запуска: если последний успех старше 60 мин (DTEK блокирует), а последняя попытка была менее 55 мин назад,
         запуск пропускается (опрос раз в час). Первый же успех возвращает обычные 10 минут: возраст heartbeat станет < 60.
record   после неудачного забора: пишет attempt.json (время попытки, время последнего письма) и решает, слать ли письмо:
         когда простой >= 60 мин и письма ещё не было или прошло >= 6 часов. attempt.json стирается успешным heartbeat.py (он пересоздаёт ветку).
Выводит в $GITHUB_OUTPUT: skip=true|false, age=<мин>, alert=true|false.
"""
import json, os, subprocess, sys, tempfile, time

BLOCK_MIN = 60        # простой, с которого считаем DTEK заблокированным
RETRY_MIN = 55        # пока заблокирован: не чаще одной попытки в ~час
ALERT_EVERY_H = 6


def age_min(now, hb_epoch):
    return 99999 if not hb_epoch else max(0, (now - hb_epoch) // 60)


def decide_gate(now, hb_epoch, attempt):
    age = age_min(now, hb_epoch)
    last = (attempt or {}).get("lastAttemptEpoch") or 0
    skip = age >= BLOCK_MIN and last and (now - last) / 60 < RETRY_MIN
    return bool(skip), age


def decide_record(now, hb_epoch, attempt):
    """-> (новый attempt, alert)."""
    age = age_min(now, hb_epoch)
    prev = dict(attempt or {})
    alerted = prev.get("alertedAt") or 0
    alert = age >= BLOCK_MIN and (not alerted or (now - alerted) >= ALERT_EVERY_H * 3600)
    return {"lastAttemptEpoch": now, "alertedAt": now if alert else alerted}, alert


def _git(*a, cwd=None, check=True):
    return subprocess.run(["git", *a], cwd=cwd, check=check, capture_output=True, text=True)


def read_branch(cwd=None):
    """(heartbeat lastCheckEpoch, attempt dict) из ветки heartbeat; (0, {}) если нет."""
    if _git("fetch", "-q", "--depth=1", "origin", "heartbeat", cwd=cwd, check=False).returncode != 0:
        return 0, {}
    def show(name):
        r = _git("show", f"FETCH_HEAD:{name}", cwd=cwd, check=False)
        try:
            return json.loads(r.stdout) if r.returncode == 0 else {}
        except ValueError:
            return {}
    return int(show("heartbeat.json").get("lastCheckEpoch") or 0), show("attempt.json")


def out(**kv):
    line = "\n".join(f"{k}={str(v).lower() if isinstance(v, bool) else v}" for k, v in kv.items())
    print(line)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(line + "\n")


def push_attempt(attempt):
    token, repo = os.environ["GH_TOKEN"], os.environ["GITHUB_REPOSITORY"]
    url = f"https://x-access-token:{token}@github.com/{repo}.git"
    with tempfile.TemporaryDirectory() as d:
        _git("clone", "-q", "--depth", "1", "--branch", "heartbeat", url, d)
        with open(os.path.join(d, "attempt.json"), "w") as f:
            json.dump(attempt, f)
        _git("add", "-A", cwd=d)
        _git("-c", "user.name=dtek-mirror[bot]", "-c", "user.email=actions@users.noreply.github.com",
             "commit", "-q", "--amend", "-m", "heartbeat", cwd=d)
        _git("push", "-q", "-f", url, "HEAD:heartbeat", cwd=d)


def main():
    cmd, now = sys.argv[1], int(time.time())
    hb, att = read_branch()
    if cmd == "gate":
        skip, age = decide_gate(now, hb, att)
        print("DTEK заблокирован, опрос раз в час: пропускаем" if skip else f"опрашиваем (последний успех {age} мин назад)")
        out(skip=skip, age=age)
    elif cmd == "record":
        new, alert = decide_record(now, hb, att)
        try:
            push_attempt(new)
        except Exception as e:  # noqa: BLE001  не получилось записать: письмо всё равно надёжнее, чем тишина
            print("не удалось записать attempt.json:", str(e)[:200], file=sys.stderr)
        out(alert=alert, age=age_min(now, hb))
    else:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

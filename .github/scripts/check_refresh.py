#!/usr/bin/env python3
"""Dokomatch の写真の修復（Mac の毎朝4:30の処理）が動いているかを確かめる。

refresh_status.json（修復が毎回置く報告）を読み、
- その日の修復が終わっているか（修復が止まっていないか）
- 報告に載っている写真の見本が、本当に開けるか
を見て、結果を Markdown で標準出力に書く。異常があれば終了コード 1。

GitHub Actions（.github/workflows/refresh-watch.yml）から毎朝呼ばれ、
出力は Issue「毎日の写真の修復レポート」へのコメントになる（＝メールで届く）。
"""
import json
import os
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
STATUS_PATH = os.environ.get("STATUS_PATH", "refresh_status.json")
# 修復は毎朝4:30に始まり、写真が一斉に切れた日は3〜4時間かかる。
# 見張りは10:00 の予約だが、GitHub の予約実行は何時間も遅れることがある（17〜18時に動いた日がある）。
# そのため「最後の修復からの経過時間」ではなく「その日の DAY_START_HOUR 時以降に修復が終わったか」で見る。
# 見張りがいくら遅れても、同じ日のうちなら判定は変わらない。
DAY_START_HOUR = int(os.environ.get("DAY_START_HOUR", "4"))
# この時刻より前に確かめたときは、修復がまだ途中かもしれないので前の日の修復を見る（手動実行の早朝など）
CHECK_FROM_HOUR = int(os.environ.get("CHECK_FROM_HOUR", "9"))
# 見本のうち開けない写真がこの割合以上なら、修復が追いついていないとみなす
MAX_BROKEN_RATIO = float(os.environ.get("MAX_BROKEN_RATIO", "0.2"))


def fetch_ok(url: str) -> bool:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (refresh-watch)", "Range": "bytes=0-0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            return 200 <= res.status < 300
    except urllib.error.HTTPError as e:
        return 200 <= e.code < 300
    except Exception:
        return False


def expected_since(now: datetime) -> datetime:
    """この時刻以降に修復が終わっていれば、その日の修復は走れている。"""
    since = now.replace(hour=DAY_START_HOUR, minute=0, second=0, microsecond=0)
    if now.hour < CHECK_FROM_HOUR:
        since -= timedelta(days=1)
    return since


def main() -> int:
    now = datetime.now(JST)
    if os.environ.get("NOW"):  # 手元で判定を試すとき用（ISO 8601）
        now = datetime.fromisoformat(os.environ["NOW"]).astimezone(JST)
    problems: list[str] = []
    lines: list[str] = []

    try:
        with open(STATUS_PATH, encoding="utf-8") as f:
            status = json.load(f)
    except FileNotFoundError:
        print(f"## ⚠️ {now:%-m/%-d} 修復の報告が見つかりません\n\n`{STATUS_PATH}` がありません。修復が一度も報告していないか、ファイルが消えています。")
        return 1
    except Exception as e:  # noqa: BLE001
        print(f"## ⚠️ {now:%-m/%-d} 修復の報告が読めません\n\n{e}")
        return 1

    finished = datetime.fromisoformat(status["finished_at"].replace("Z", "+00:00")).astimezone(JST)
    since = expected_since(now)
    if finished < since:
        problems.append(
            f"最後に修復が終わったのは {finished:%-m/%-d %H:%M} で、{since:%-m/%-d} の朝の修復が終わっていません。"
            "走っていないか、途中で止まっています（Mac の電源・ログ `~/Library/Logs/dokomatch-spot-refresh/` を確認）。"
        )

    result = {"published": "配信あり", "no_change": "差分なし（配信不要）"}.get(status.get("result"), status.get("result"))
    lines.append(f"- 最後の修復: {finished:%-m/%-d %H:%M}（{result}）")
    lines.append(
        f"- 切れていた写真: {status.get('broken', 0)}件 → 取り直し {status.get('refetched', 0)}件"
        f"（全{status.get('spots', 0)}件中、写真あり {status.get('with_image', 0)}件）"
    )
    if status.get("test_mode"):
        problems.append("前回の修復はテスト実行（--test）でした。全件は確かめていません。")

    urls = [u for u in status.get("sample_urls", []) if isinstance(u, str)]
    if urls:
        with ThreadPoolExecutor(max_workers=8) as pool:
            oks = list(pool.map(fetch_ok, urls))
        ok = sum(oks)
        lines.append(f"- 写真の見本: {len(urls)}件中 {ok}件が開ける")
        if (len(urls) - ok) / len(urls) >= MAX_BROKEN_RATIO:
            problems.append(f"写真の見本 {len(urls)}件中 {len(urls) - ok}件が開けません。修復が追いついていない可能性があります。")
    else:
        problems.append("報告に写真の見本がありません。")

    lines.append(f"- 確かめた時刻: {now:%-m/%-d %H:%M}（{since:%-m/%-d %H:%M} 以降の修復を確認）")

    if problems:
        print(f"## ⚠️ {now:%-m/%-d} 写真の修復に異常があります\n")
        for p in problems:
            print(f"- **{p}**")
        print()
    else:
        print(f"## ✅ {now:%-m/%-d} 写真の修復は正常です\n")
    print("\n".join(lines))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

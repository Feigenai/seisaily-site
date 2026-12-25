#!/usr/bin/env python3
"""本番の seisaily.com に、GitHub の main の最新版が届いているかを確かめる。

配信はサーバー（スターレンタルサーバー）で、サーバーが5分おきに main を取りに来る。
その取り込みが止まっても GitHub の中だけを見ていては分からないので、main の全ファイルを
本番から取って中身を照合する。結果を Markdown で標準出力に書く。異常があれば終了コード 1。

反映には、取り込みに最大5分、サーバーのキャッシュに約10分かかる。push の直後に動いても
誤報にならないよう、違いがあれば MAX_WAIT_SEC まで待って確かめ直す（その間に main が進めば新しい方と比べる）。
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
SITE = os.environ.get("SITE_URL", "https://seisaily.com").rstrip("/")
MAX_WAIT_SEC = int(os.environ.get("MAX_WAIT_SEC", "1200"))
RETRY_SEC = int(os.environ.get("RETRY_SEC", "120"))
# 配信しないもの（サーバーの pull_site.sh の除外と同じ）
NOT_SERVED = {"CNAME", ".nojekyll", ".htaccess", ".user.ini"}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE, text=True).stdout


def main_files() -> tuple[str, dict[str, str]]:
    """main の最新のコミットと、配信するファイルの {パス: 中身のハッシュ}。中身は取り寄せない。"""
    # GitHub Actions の浅い取得のときだけ1件に絞る（手元の完全なリポジトリで --depth を使うと履歴が隠れる）
    shallow = git("rev-parse", "--is-shallow-repository").strip() == "true"
    git("fetch", "-q", *(["--depth=1"] if shallow else []), "origin", "main")
    commit = git("rev-parse", "--short=7", "FETCH_HEAD").strip()
    files = {}
    for entry in git("ls-tree", "-r", "-z", "FETCH_HEAD").split("\0"):
        if not entry:
            continue
        meta, path = entry.split("\t", 1)
        if path in NOT_SERVED or path.startswith(".github/"):
            continue
        files[path] = meta.split()[2]
    return commit, files


def live_error(path: str, blob: str) -> str | None:
    """本番の中身が main と同じなら None、違えば理由。"""
    req = urllib.request.Request(f"{SITE}/{urllib.parse.quote(path)}", headers={"User-Agent": "Mozilla/5.0 (refresh-watch)"})
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            body = res.read()
    except urllib.error.HTTPError as e:
        return f"開けない（{e.code}）"
    except Exception as e:  # noqa: BLE001  証明書切れ・接続できない・時間切れなど
        return f"開けない（{getattr(e, 'reason', None) or e or type(e).__name__}）"
    # git のファイルのハッシュと同じ計算
    return None if hashlib.sha1(b"blob %d\0" % len(body) + body).hexdigest() == blob else "中身が main と違う"


def main() -> int:
    host = urllib.parse.urlsplit(SITE).netloc
    deadline = time.monotonic() + MAX_WAIT_SEC
    while True:
        commit, files = main_files()
        with ThreadPoolExecutor(max_workers=4) as pool:
            errors = dict(zip(files, pool.map(live_error, files, files.values())))
        bad = {p: e for p, e in errors.items() if e}
        if files and not bad or time.monotonic() + RETRY_SEC > deadline:
            break
        print(f"{len(bad)}件が一致しない。{RETRY_SEC}秒後に確かめ直す", file=sys.stderr)
        time.sleep(RETRY_SEC)

    now = datetime.now(JST)
    if files and not bad:
        print(f"## ✅ {now:%-m/%-d} 本番の {host} は最新です\n")
        print(f"- 全{len(files)}ファイルが main の最新版（{commit}）と一致")
        print(f"- 確かめた時刻: {now:%-m/%-d %H:%M}")
        return 0

    print(f"## ⚠️ {now:%-m/%-d} 本番の {host} に最新版が届いていません\n")
    if not files:
        print("- **main に配信するファイルが見つかりません**")
    else:
        print(f"- **main の最新版（{commit}）の {len(files)}ファイル中 {len(bad)}件が一致しません**")
        for path, error in list(bad.items())[:10]:
            print(f"  - `{path}`: {error}")
        if len(bad) > 10:
            print(f"  - ほか {len(bad) - 10}件")
    print(f"- {MAX_WAIT_SEC // 60}分待って確かめ直しても直りませんでした")
    print("- サーバーの取り込みの記録（`~/deploy/pull.log`）と、`seisaily.com` の DNS・証明書を確認してください")
    print(f"- 確かめた時刻: {now:%-m/%-d %H:%M}")
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as e:
        print(f"## ⚠️ 本番に最新版が届いているかを確かめられませんでした\n\n- **main の取得に失敗しました**（`git {e.cmd[1]}`、終了コード {e.returncode}）")
        sys.exit(1)

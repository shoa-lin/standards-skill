#!/usr/bin/env bash
# 定期（建议每周一次）更新检查入口。
# 只下载 RFC Editor 官方 rfc-index.xml、与收窄后的跟踪快照比较、写报告。
# 不改卡片、不改快照、不改「人工判断」。本脚本不安装任何计划任务。
#
# 用法（在仓库根目录）：
#   bash scripts/weekly_check.sh
# 可选环境变量：
#   FALLBACK_INDEX  官方下载失败时使用的本地 rfc-index.xml
#   REPORT          报告输出路径（默认 reports/update-check-YYYY-MM-DD.md）
#
# 退出码：0 无需复核；1 有待复核项；3 官方下载失败（用了本地回退或检查未完成）；其他为脚本错误。
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

REPORT="${REPORT:-reports/update-check-$(date +%F).md}"
FALLBACK_INDEX="${FALLBACK_INDEX:-}"

args=(--periodic --snapshot snapshots/rfc-relations.json --cards-dir catalog/cards --report "$REPORT")
if [[ -n "$FALLBACK_INDEX" ]]; then
  args+=(--fallback-index "$FALLBACK_INDEX")
fi

before="$(mktemp)"
trap 'rm -f "$before"' EXIT
find catalog/cards snapshots -type f -print0 | sort -z | xargs -0 sha256sum > "$before"

python3 scripts/check_updates.py "${args[@]}" > /dev/null
rc=$?

after="$(find catalog/cards snapshots -type f -print0 | sort -z | xargs -0 sha256sum)"
if [[ "$(cat "$before")" != "$after" ]]; then
  echo "警告：卡片或快照在检查期间发生变化，请人工核对" >&2
  exit 4
fi

case "$rc" in
  0) echo "检查完成：无待复核项。报告：$REPORT" ;;
  1) echo "检查完成：有待复核项，请人工查看。报告：$REPORT" ;;
  3) echo "官方索引下载失败：报告中已标明是否回退到本地索引。报告：$REPORT" ;;
  *) echo "检查脚本异常退出，退出码 $rc" >&2 ;;
esac
exit "$rc"

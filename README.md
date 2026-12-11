# standards-skill

> **状态**：公开草稿。许可证为 MIT。  
> **用途**：给 AI Agent 用的轻量「标准体系」索引与评估技能——做**目录 + 短卡片**，不附 RFC 全文。

## 这是什么

在 AI 时代，安全相关标准会更快迭代。本仓库提供：

1. **何时启用**本 skill（`skill/SKILL.md`）
2. **标准目录**与一份**评估引导建议**（`catalog/`）——引导**不是标准**，可按任务调整
3. **每份标准一张短卡片**：定位、适用 / 不适用、前置条件、核心流程（仅步骤名 + 章节号）、章节地图
4. **原文按需从官方取一节**，引用形如 `RFC 6749 §4.1`
5. **定期更新检查脚本**：对照 RFC Editor 官方索引，标出需人工复核的卡片；**不自动改写**人工判断

## 不是什么

- 不是 RFC 全文库 / 整库镜像
- 不是 MCP 服务
- 不是强制合规流程或认证要求
- 不是「现行 / 过时」的单字段裁决器（须区分 `obsoleted-by` 与 `updated-by`）

## 四层渐进阅读

1. 读 `skill/SKILL.md`：是否该用
2. 读 `catalog/INDEX.md` + `catalog/evaluation-guide.md`：筛候选；评估顺序仅为建议
3. 读对应 `catalog/cards/rfcNNNN.md`：适不适用与章节地图
4. 需要核对条文时，按章节号去官方取那一节

## 快速入口

| 路径 | 说明 |
|------|------|
| `skill/SKILL.md` | 技能说明（何时用） |
| `catalog/INDEX.md` | 标准目录 |
| `catalog/evaluation-guide.md` | **建议级**评估引导 |
| `catalog/cards/` | 标准卡片 |
| `templates/card-template.md` | 卡片模板（有版本号） |
| `scripts/check_updates.py` | 更新检查（支持 `--periodic` 定期模式） |
| `scripts/weekly_check.sh` | 定期检查入口（建议每周运行一次；不安装计划任务） |
| `snapshots/rfc-relations.json` | 关系快照，**只含跟踪集合**（卡片 + 关系字段直接引用的文档） |
| `checks/regression-questions.md` | 固定检查题 |
| `NOTICE.md` | IETF 文本再分发说明；本仓库原创内容使用 MIT |

## 卡片怎么读

卡片只保留：机器元数据摘要、定位、适用 / 不适用、前置条件、核心流程（步骤名 + 章节号）、章节地图、关系提醒、官方原文入口。  
**不附官方目录摘录**；章节地图就是索引。需要更多章节时，打开卡片上的官方原文入口看目录，再按节取用。

## 更新检查

**建议每周运行一次**定期检查（本仓库不安装 cron 或定时例程，由维护者自行安排）：

```bash
# 在仓库根目录
bash scripts/weekly_check.sh
```

它会下载 RFC Editor 官方 `rfc-index.xml`（存到系统临时目录，不写进仓库），与收窄后的快照比较，写 `reports/update-check-YYYY-MM-DD.md`。  
退出码：`0` 无待复核项；`1` 有待复核项；`3` 官方下载失败。下载失败时可用本地索引回退，报告会标明这是回退：

```bash
FALLBACK_INDEX=/path/to/rfc-index.xml bash scripts/weekly_check.sh
```

手动命令：

```bash
# 用本地索引
python3 scripts/check_updates.py \
  --index /path/to/rfc-index.xml \
  --snapshot snapshots/rfc-relations.json \
  --cards-dir catalog/cards \
  --report reports/update-check-$(date +%F).md

# 直接下载官方索引
python3 scripts/check_updates.py --download --report reports/update-check-$(date +%F).md

# 定期模式（等同 weekly_check.sh 内部调用）
python3 scripts/check_updates.py --periodic --report reports/update-check-$(date +%F).md
```

人工确认变化并更新卡片机器字段后，可重建快照（只写跟踪集合，不会写回全量）：

```bash
python3 scripts/check_updates.py --index <rfc-index.xml> --write-snapshot
```

快照范围：有卡片的 RFC，加上这些卡片在 frontmatter 与官方索引关系字段中直接引用到的文档。新文档更新已跟踪标准时，变化会出现在该标准自身的 `updated-by` / `obsoleted-by` 中，所以不需要全量快照。

脚本只读卡片 frontmatter 的机器元数据字段，**不会改写**「人工判断」章节；定期模式也不改快照。

## 许可证

本仓库中由维护者撰写的脚本、模板和卡片正文使用 [MIT](LICENSE)。从 RFC Editor 索引摘录的机器元数据，以及 RFC 本身，仍受 IETF Trust 的条款约束，MIT 不能替代那些条款。见 `NOTICE.md`。

## 首批范围

IETF 安全与身份相关标准（首批编号 + 已被取代者的后继索引卡片）。NIST / OpenID / OWASP 等尚未纳入。

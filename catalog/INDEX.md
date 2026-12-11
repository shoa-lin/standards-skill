# 标准目录（IETF 安全与身份 · 首批）

> 公开草稿。只做索引与短卡片，**不附 RFC 全文**。  
> 评估顺序见 [`evaluation-guide.md`](./evaluation-guide.md)——**那是建议，不是标准**。

目录版本：`catalog@0.1.0-draft`  
机器元数据索引日期：`2026-12-11`（来源：RFC Editor `rfc-index.xml` 摘录）

## 怎么用（极简）

1. 按主题挑候选  
2. 打开对应 `cards/rfcNNNN.md`  
3. 先看 **obsoleted-by / updated-by**，再看人工判断  
4. 需要条文时按章节去官方取一节  

## 主题分组

### BCP 14 · 规范性关键词

| RFC | 标题 | 关系要点（机器） | 卡片 |
|-----|------|------------------|------|
| 2119 | Key words for use in RFCs to Indicate Requirement Levels | updated-by **8174**；is-also BCP14 | [rfc2119.md](./cards/rfc2119.md) |
| 8174 | Ambiguity of Uppercase vs Lowercase in RFC 2119 Key Words | updates 2119；is-also BCP14 | [rfc8174.md](./cards/rfc8174.md) |

### OAuth 2.0

| RFC | 标题 | 关系要点（机器） | 卡片 |
|-----|------|------------------|------|
| 6749 | The OAuth 2.0 Authorization Framework | updated-by **8252, 8996, 9700** | [rfc6749.md](./cards/rfc6749.md) |
| 6755 | An IETF URN Sub-Namespace for OAuth | 暂无 obsoleted/updated | [rfc6755.md](./cards/rfc6755.md) |
| 6819 | OAuth 2.0 Threat Model and Security Considerations | updated-by **9700** | [rfc6819.md](./cards/rfc6819.md) |
| 8252 | OAuth 2.0 for Native Apps | updates 6749；BCP212 | [rfc8252.md](./cards/rfc8252.md) |
| 8414 | OAuth 2.0 Authorization Server Metadata | 暂无 obsoleted/updated | [rfc8414.md](./cards/rfc8414.md) |
| 9700 | Best Current Practice for OAuth 2.0 Security | updates 6749/6750/6819；BCP240（后继安全基线） | [rfc9700.md](./cards/rfc9700.md) |

上表 RFC 9700 一行提到的 **RFC 6750**（Bearer Token Usage）**没有卡片**。它在 `snapshots/rfc-relations.json` 里：无 obsoleted-by，updated-by RFC 8996、RFC 9700（索引日期 2026-12-11）。问到 RFC 6750 时可以说出这条关系，但要说明本目录没有它的卡片，条文须看官方原文。

### TLS / DTLS

| RFC | 标题 | 关系要点（机器） | 卡片 |
|-----|------|------------------|------|
| 7525 | Recommendations for Secure Use of TLS and DTLS | **obsoleted-by 9325**；updated-by 8996 | [rfc7525.md](./cards/rfc7525.md) |
| 9325 | Recommendations for Secure Use of TLS and DTLS | obsoletes 7525；**updated-by 9852, 10015**；BCP195 | [rfc9325.md](./cards/rfc9325.md) |
| 8446 | The TLS Protocol Version 1.3 | **obsoleted-by 9846** | [rfc8446.md](./cards/rfc8446.md) |
| 9846 | The TLS Protocol Version 1.3 | obsoletes **8446** 等（后继协议文本） | [rfc9846.md](./cards/rfc9846.md) |
| 8996 | Deprecating TLS 1.0 and TLS 1.1 | updates 含 6749、7525 等；BCP195（索引短卡） | [rfc8996.md](./cards/rfc8996.md) |
| 9852 | New Protocols Using TLS Must Require TLS 1.3 | updates 9325（索引短卡） | [rfc9852.md](./cards/rfc9852.md) |
| 10015 | Deprecating Obsolete Key Exchange Methods in TLS 1.2 and DTLS 1.2 | updates 含 9325 等（索引短卡） | [rfc10015.md](./cards/rfc10015.md) |

### JSON

| RFC | 标题 | 关系要点（机器） | 卡片 |
|-----|------|------------------|------|
| 8259 | The JSON Data Interchange Format | STD90；obsoletes 7159 | [rfc8259.md](./cards/rfc8259.md) |

## 不在本目录时怎么说

- 本目录只有上表 16 张卡片。被问到的 RFC 不在上表时，回答「**不在本目录范围**」，不要据此推断它不存在、没有被取代或更新、或与问题无关。需要关系时查官方索引（rfc-editor.org/rfc-index.xml 或 datatracker），需要条文时看官方原文，并标明本目录未收录。例：RFC 9068（JWT 格式的 OAuth 访问令牌）、RFC 7636（PKCE）都没有卡片。
- NIST、OpenID、OWASP 等非 IETF 来源尚未纳入本目录；同样回答「不在本目录范围」，不要用本目录的卡片代替它们作结论。

## 阅读时记住

- **obsoleted-by** 与 **updated-by** 不是一回事。  
- 不要输出光秃的「现行」。  
- 卡片里的流程只有步骤名 + 章节号；条文以官方原文为准。  
- 人工判断字段的状态见各卡 `human_review_status`（首批 16 张已于 2026-12-11 对照原文核对，标 `reviewed-against-source`；该标记只表示人工判断逐条对过原文，不等于标准本身的状态）。

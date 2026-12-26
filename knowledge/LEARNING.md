# CVE 学习手册

[返回统一索引](INDEX.md) · [阅读和维护规则](README.md#learning)

共 **403** 个编号，**390** 个已核对公开登记，**13** 个待核对。

每张卡先列出登记信息，再给出维护建议。组件名是简写，适用范围和更新要求以对应公告为准。登记分类不能证明具体代码根因，回归标准也不代表已经执行过测试。

阅读后请用自己的话说明一条有出处的事实、一条维护建议和一个仍需核实的问题。新闻中的历史背景与当前公告分开处理。

## CVE-2026-159651

**Debian 与 Ubuntu 的 anacron 软件包** · CWE-506 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-159651) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-159651.json) · [公告](https://ubuntu.com/security/CVE-2026-159651)

登记更新于 2026-12-25，核对于 2026-12-26。

- **原因分类**　公开登记将问题归类为软件包内含恶意代码。
- **更新依据**　Ubuntu 公告列出 Debian 修复版本 2.3-53.1 和 Ubuntu 26.10 修复版本 2.3-50ubuntu1.1。
- **设计原则**　系统软件包应有可追溯的来源和完整性记录。
- **维护建议**　按发行版分别保留软件源、包版本和更新凭证。
- **验收标准**　已安装软件包与对应发行版的更新记录一致，例行调度任务按计划完成。

## CVE-2026-157519

**Linux 内核 perf 事件过滤组件** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-157519) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-157519.json) · [公告](https://lists.openwall.net/linux-cve-announce/2026/12/22/366)

登记更新于 2026-12-22，核对于 2026-12-24。

- **原因分类**　跟踪数据的读取范围限制不足。
- **更新依据**　Linux 上游公告列出的修复版本包括 6.12.123 和 6.18.69，发行版回补情况需另核对。
- **设计原则**　性能指标的采集范围应符合批准的数据策略。
- **维护建议**　按角色记录性能数据的采集范围和内核版本。
- **验收标准**　例行性能报表只包含获准采集的字段，版本与维护记录一致。

## CVE-2026-157425

**Linux 内核 iSCSI 目标组件** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-157425) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-157425.json) · [公告](https://lists.openwall.net/linux-cve-announce/2026/12/22/273)

登记更新于 2026-12-22，核对于 2026-12-24。

- **原因分类**　并发任务的调度与资源状态同步不足。
- **更新依据**　Linux 上游公告列出的修复版本包括 6.12.123 和 6.18.69，发行版回补情况需另核对。
- **设计原则**　异步任务与资源释放应遵循明确的时序。
- **维护建议**　按系统维护窗口核对存储服务与运行内核版本。
- **验收标准**　常规存储服务的启动、连接与退出记录符合运维基线。

## CVE-2026-156442

**Quantum CatDV Server** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-156442) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-156442.json) · [公告](https://www.quantum.com/en/service-support/security-bulletins/december-2026-zero-day-catdv-vulnerability)

登记更新于 2026-12-24，核对于 2026-12-25。

- **原因分类**　数据库指令与业务数据之间缺少明确的边界。
- **更新依据**　Quantum 公告确认 CatDV Server 10.8.1 包含修复。
- **设计原则**　查询结构应与业务数据分离。
- **维护建议**　在代码评审中核对参数化查询的使用情况。
- **验收标准**　版本记录与厂商修复公告对应，常规资料检索结果完整。

## CVE-2026-156441

**Quantum CatDV Server** · CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-156441) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-156441.json) · [公告](https://www.quantum.com/en/service-support/security-bulletins/december-2026-zero-day-catdv-vulnerability)

登记更新于 2026-12-24，核对于 2026-12-25。

- **原因分类**　创建账户时缺少必要的身份核验。
- **更新依据**　Quantum 公告确认 CatDV Server 10.8.1 包含修复。
- **设计原则**　账户创建应由已核准的管理员执行。
- **维护建议**　定期复核开户审批流程和管理角色。
- **验收标准**　例行开户记录均有经办人、审批记录和对应的维护版本。

## CVE-2026-155756

**ConnectWise R1Soft 与 Continuity Backup 代理** · CWE-337 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155756) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-155756.json) · [公告](https://www.connectwise.com/company/trust/security-bulletins/2026-12-18-r1soft-vulnerability-bulletin)

登记更新于 2026-12-21，核对于 2026-12-22。

- **原因分类**　身份认证使用的随机值可预测。
- **更新依据**　ConnectWise 要求 R1Soft 先更新管理器至 6.18.8.275，再更新代理，Linux 至少为 6.18.8.275，Windows 至少为 6.18.8.274。Continuity Backup 由厂商部署。
- **设计原则**　认证所用随机值应不可预测。
- **维护建议**　区分托管和自行维护的产品，分别记录服务端与代理更新。
- **验收标准**　管理器和代理版本有维护凭证，日常备份任务完成并留有记录。

## CVE-2026-155514

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155514) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155514.json) · 待核对（2026-12-20）

Acronis 公告 SEC-12800 明列此编号，报道内的链接与编号不一致。公开 CVE 服务与官方列表暂未找到记录，待登记后复核。

## CVE-2026-155513

**Acronis Backup 插件（cPanel 与 WHM）** · CWE-862 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155513) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155513.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12799)

登记更新于 2026-12-21，核对于 2026-12-22。

- **原因分类**　缺少必要的授权检查。
- **更新依据**　SEC-12799 对应的登记列出早于 1.9.3.1040 的 Linux 插件构建。
- **设计原则**　重要功能应具有明确的权限要求。
- **维护建议**　核对功能目录与角色审批记录。
- **验收标准**　各示例角色的日常功能与授权清单相符。

## CVE-2026-155121

**Mitel MiCollab NuPoint 统一消息组件** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155121) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155121.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　系统操作和外部数据的边界处理不当。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　业务数据与系统命令应分开管理。
- **维护建议**　维护允许的系统操作清单并记录变更。
- **验收标准**　常规任务产生的操作记录与预定清单一致。

## CVE-2026-155120

**Mitel MiCollab NuPoint 统一消息组件** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155120) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155120.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　系统操作和外部数据的边界处理不当。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　业务数据与系统命令应分开管理。
- **维护建议**　维护允许的系统操作清单并记录变更。
- **验收标准**　常规任务产生的操作记录与预定清单一致。

## CVE-2026-155119

**Mitel MiCollab NuPoint 统一消息组件** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155119) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155119.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　系统操作和外部数据的边界处理不当。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　业务数据与系统命令应分开管理。
- **维护建议**　维护允许的系统操作清单并记录变更。
- **验收标准**　常规任务产生的操作记录与预定清单一致。

## CVE-2026-155117

**Mitel MiCollab NuPoint 统一消息组件** · CWE-426 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155117) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155117.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-19，核对于 2026-12-20。

- **原因分类**　组件查找路径存在信任边界问题。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　运行组件应来自明确受信的目录。
- **维护建议**　将部署路径和组件来源清单一并归档。
- **验收标准**　正常启动时的组件来源与批准清单相符。

## CVE-2026-155116

**Mitel MiCollab NuPoint 统一消息组件** · CWE-1390 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155116) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155116.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　身份验证强度不足。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　各入口应遵循一致的身份确认要求。
- **维护建议**　按发行分支核对维护公告和身份配置。
- **验收标准**　例行登录流程和角色映射符合现行策略。

## CVE-2026-155115

**Mitel MiCollab NuPoint 统一消息组件** · CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155115) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155115.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　登记将关键功能的身份核验缺失归入 CWE-306，公告所述功能涉及文件处理。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　各入口应遵循一致的身份确认要求。
- **维护建议**　按发行分支核对维护公告和身份配置。
- **验收标准**　例行登录流程和角色映射符合现行策略。

## CVE-2026-155114

**Mitel MiCollab 音视频会议组件（AWV）** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155114) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155114.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　系统操作和外部数据的边界处理不当。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　业务数据与系统命令应分开管理。
- **维护建议**　维护允许的系统操作清单并记录变更。
- **验收标准**　常规任务产生的操作记录与预定清单一致。

## CVE-2026-155112

**Mitel MiCollab 音视频会议组件（AWV）** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155112) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155112.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-19，核对于 2026-12-20。

- **原因分类**　系统操作和外部数据的边界处理不当。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　业务数据与系统命令应分开管理。
- **维护建议**　维护允许的系统操作清单并记录变更。
- **验收标准**　常规任务产生的操作记录与预定清单一致。

## CVE-2026-155111

**Mitel MiCollab 音视频会议组件（AWV）** · CWE-1188 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155111) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155111.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-19，核对于 2026-12-20。

- **原因分类**　登记分类为资源初始化时的默认设置不安全。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　初始配置应满足最小权限要求。
- **维护建议**　对照厂商指南核对默认配置与审批基线。
- **验收标准**　更新后常规配置快照与批准设置一致。

## CVE-2026-155104

**Mitel MiCollab 音视频会议组件（AWV）** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155104) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155104.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　系统操作和外部数据的边界处理不当。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　业务数据与系统命令应分开管理。
- **维护建议**　维护允许的系统操作清单并记录变更。
- **验收标准**　常规任务产生的操作记录与预定清单一致。

## CVE-2026-155101

**MongoDB Ops Manager** · CWE-178 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-155101) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-155101.json) · [公告](https://www.mongodb.com/docs/ops-manager/current/release-notes/application/#ops-manager-server-903)

登记更新于 2026-12-24，核对于 2026-12-24。

- **原因分类**　账户标识的 Unicode 大小写处理不一致。
- **更新依据**　MongoDB 的 9.0.3 和 8.0.29 更新日志均列出此项修复。
- **设计原则**　同一账户在不同流程中的标识规则应一致。
- **维护建议**　统一记录注册与恢复流程的账户标识规范，按分支核对版本。
- **验收标准**　示例账户的注册与恢复记录均对应同一账户标识，版本与维护单一致。

## CVE-2026-154961

**XWiki Platform 附件组件** · CWE-95 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-154961) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-154961.json) · [公告](https://github.com/xwiki/xwiki-platform/security/advisories/GHSA-5h3w-2vfr-q9vr)

登记更新于 2026-12-17，核对于 2026-12-21。

- **原因分类**　动态求值时未充分区分数据与指令。
- **更新依据**　XWiki 公告列出的稳定修复版本包括 16.10.18、17.10.9 和 18.4.0。公告另列候选版本 18.5.0-rc-1。
- **设计原则**　界面配置值应只作为数据处理。
- **维护建议**　按发行分支核对平台与附件组件的版本，保留更新记录。
- **验收标准**　维护记录中的组件版本符合对应分支的公告，示例页面可正常选择和显示附件。

## CVE-2026-154343

**wolfSSL 连接状态管理** · CWE-457 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-154343) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-154343.json) · [公告](https://www.wolfssl.com/docs/security-vulnerabilities/)

登记更新于 2026-12-20，核对于 2026-12-26。

- **原因分类**　连接状态的初始化不完整。
- **更新依据**　wolfSSL 公告将该编号列入 5.9.6 的修复清单。
- **设计原则**　每次使用组件时都应明确初始化所需状态。
- **维护建议**　维护组件清单和状态管理的发布评审记录。
- **验收标准**　版本与构建记录一致，例行连接状态符合产品规范。

## CVE-2026-154342

**wolfSSL 客户端身份核验** · CWE-287 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-154342) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-154342.json) · [公告](https://www.wolfssl.com/docs/security-vulnerabilities/)

登记更新于 2026-12-20，核对于 2026-12-26。

- **原因分类**　身份核验流程存在遗漏。
- **更新依据**　wolfSSL 公告把此项修复列在 5.9.6。
- **设计原则**　各连接阶段应采用一致的身份策略。
- **维护建议**　将组件版本及身份策略的审批记录一并归档。
- **验收标准**　运行组件版本有维护依据，常规连接的身份记录符合组织策略。

## CVE-2026-154272

**Drupal 扩展 JSON:API Resources** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-154272) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-154272.json) · [公告](https://www.drupal.org/sa-contrib-2026-0417)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　扩展资源授权判断不正确。
- **更新依据**　扩展公告要求更新到 8.x-1.10，同时应用 Drupal 核心公告 SA-CORE-2026-020。
- **设计原则**　扩展提供的资源应继承核心权限规则。
- **维护建议**　将核心和扩展作为两个维护条目核对。
- **验收标准**　两项更新均有凭证，资源可见性与站点权限配置一致。

## CVE-2026-154271

**Drupal GraphQL 扩展** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-154271) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-154271.json) · [公告](https://www.drupal.org/sa-contrib-2026-0416)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　实体查询的访问控制不完整。
- **更新依据**　扩展公告列出 8.x-3.10、8.x-4.16 和 5.3.0，另建议同步更新核心。
- **设计原则**　查询层应保留底层实体的授权约束。
- **维护建议**　按扩展主版本检查更新要求与支持周期。
- **验收标准**　正常查询返回的字段范围符合角色清单，升级记录标明扩展分支。

## CVE-2026-154269

**Drupal 核心 JSON:API 模块** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-154269) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-154269.json) · [公告](https://www.drupal.org/sa-core-2026-020)

登记更新于 2026-12-18，核对于 2026-12-22。

- **原因分类**　访问授权检查不正确。
- **更新依据**　Drupal 核心公告列出 10.6.24、11.4.15、11.5.1 和 12.0.1，旧分支另核对支持状态。
- **设计原则**　不同内容接口应遵守同一套读取权限。
- **维护建议**　核对核心维护分支和已启用的内容接口。
- **验收标准**　内容可见范围符合批准的角色矩阵，核心版本有更新凭证。

## CVE-2026-154040

**Movable Type 内容字段列表** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-154040) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-154040.json) · [公告](https://movabletype.org/news/2026/12/mt-933-released.html)

登记更新于 2026-12-23，核对于 2026-12-25。

- **原因分类**　字段列表的查询结构与数据未充分分离。
- **更新依据**　Movable Type 官方发布说明列出 9.3.3、9.0.13 和 8.8.9 的修复。
- **设计原则**　内容字段值应作为查询参数处理。
- **维护建议**　在维护评审中检查数据访问层的参数绑定。
- **验收标准**　字段列表的日常筛选结果与预期一致，查询评审有记录。

## CVE-2026-153324

**Android 版 Chrome 的 Tint 组件** · CWE-843 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153324) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153324.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象类型判断不一致。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。登记注明 Android，所引公告为桌面版，移动端构建需另核对。
- **设计原则**　使用对象前应确认实际类型。
- **维护建议**　按平台核对浏览器更新记录，保留 Tint 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153315

**Google Chrome 的 Paint 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153315) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153315.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Paint 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153299

**Android 版 Chrome 的 Tint 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153299) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153299.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。登记注明 Android，所引公告为桌面版，移动端构建需另核对。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Tint 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153285

**Google Chrome 的 Navigation 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153285) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153285.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Navigation 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153284

**Google Chrome 的 SiteIsolation 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153284) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153284.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 SiteIsolation 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153281

**Google Chrome 的 Navigation 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153281) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153281.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Navigation 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153280

**Google Chrome 的 BFCache 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153280) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153280.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 BFCache 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153270

**Google Chrome 的 SVG 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153270) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153270.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 SVG 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153268

**Google Chrome 的 Network 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153268) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153268.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Network 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153260

**Google Chrome 的 Core 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153260) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153260.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Core 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153241

**Android 版 Chrome 的 Tint 组件** · CWE-122 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153241) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153241.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　堆缓冲区的边界检查不足。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。登记注明 Android，所引公告为桌面版，移动端构建需另核对。
- **设计原则**　写入应受堆缓冲区容量限制。
- **维护建议**　按平台核对浏览器更新记录，保留 Tint 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153227

**Android 版 Chrome 的 Tint 组件** · CWE-825 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153227) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153227.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　使用了已失效的指针。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。登记注明 Android，所引公告为桌面版，移动端构建需另核对。
- **设计原则**　对象访问应限制在有效生命周期内。
- **维护建议**　按平台核对浏览器更新记录，保留 Tint 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153226

**Android 版 Chrome 的 Dawn 组件** · CWE-121 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153226) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153226.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　栈缓冲区的边界检查不足。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。登记注明 Android，所引公告为桌面版，移动端构建需另核对。
- **设计原则**　写入应受栈缓冲区容量限制。
- **维护建议**　按平台核对浏览器更新记录，保留 Dawn 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153207

**Android 版 Chrome 的 Tint 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153207) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153207.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-16，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。登记注明 Android，所引公告为桌面版，移动端构建需另核对。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Tint 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153172

**Google Chrome 的 Navigation 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153172) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153172.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Navigation 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153134

**Android 版 Chrome 的 Tint 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153134) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153134.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-16，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。登记注明 Android，所引公告为桌面版，移动端构建需另核对。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Tint 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153124

**Google Chrome 的 Layout 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153124) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153124.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Layout 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153119

**Google Chrome 的 Navigation 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153119) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153119.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Navigation 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153117

**Google Chrome 的 WebAppInstalls 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153117) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153117.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 WebAppInstalls 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153115

**Google Chrome 的 Views 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153115) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153115.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Views 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153102

**Google Chrome 的 Contextual Tasks 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153102) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153102.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 Contextual Tasks 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-153100

**Google Chrome 的 BFCache 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-153100) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-153100.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 登记列出早于 159.0.8154.107 的版本。请按实际平台和发布渠道核对更新。
- **设计原则**　对象访问应在资源释放前结束。
- **维护建议**　按平台核对浏览器更新记录，保留 BFCache 相关版本依据。
- **验收标准**　重启后浏览器版本符合维护计划，常用示例页面的显示与导航正常。

## CVE-2026-152654

**SonicWall SMA1000** · CWE-288 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-152654) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-152654.json) · [公告](https://psirt.global.sonicwall.com/vuln-detail/SNWLID-2026-0024)

登记更新于 2026-12-19，核对于 2026-12-22。

- **原因分类**　不同入口的身份核验要求不一致。
- **更新依据**　SonicWall 产品通知列出 12.4.3-04052，适用型号和其他分支以 SNWLID-2026-0024 为准。
- **设计原则**　各入口应遵循一致的身份确认要求。
- **维护建议**　按发行分支核对维护公告和身份配置。
- **验收标准**　例行登录流程和角色映射符合现行策略。

## CVE-2026-152080

**Acronis Backup 扩展（Plesk）** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-152080) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-152080.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12777)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　系统操作和外部数据的边界处理不当。
- **更新依据**　Acronis 登记和 SEC-12777 指向 Linux 上的 Plesk 扩展，版本范围为早于 1.8.13.666。
- **设计原则**　业务数据与系统命令应分开管理。
- **维护建议**　维护允许的系统操作清单并记录变更。
- **验收标准**　常规任务产生的操作记录与预定清单一致。

## CVE-2026-152079

**Acronis Backup 插件（cPanel 与 WHM）** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-152079) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-152079.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12778)

登记更新于 2026-12-19，核对于 2026-12-20。

- **原因分类**　系统操作和外部数据的边界处理不当。
- **更新依据**　登记将 1.9.3.1039 之前的构建列入影响范围，见 SEC-12778。
- **设计原则**　业务数据与系统命令应分开管理。
- **维护建议**　维护允许的系统操作清单并记录变更。
- **验收标准**　常规任务产生的操作记录与预定清单一致。

## CVE-2026-152078

**Acronis Backup 插件（cPanel 与 WHM）** · CWE-61 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-152078) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-152078.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12785)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　文件写入时对符号链接的处理不充分。
- **更新依据**　Acronis 登记将早于 1.9.3.1039 的构建列入影响范围，详见 SEC-12785。
- **设计原则**　写入位置应受目录边界约束。
- **维护建议**　核对备份输出位置和目录所有权。
- **验收标准**　常规任务生成的文件清单与批准的目录一致。

## CVE-2026-152077

**Acronis Backup 扩展（Plesk）** · CWE-79 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-152077) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-152077.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12776)

登记更新于 2026-12-18，核对于 2026-12-22。

- **原因分类**　文件管理器对展示内容的处理不充分。
- **更新依据**　Acronis 登记将早于 1.8.13.666 的构建列入影响范围，详见 SEC-12776。
- **设计原则**　文件名应按文本显示。
- **维护建议**　维护展示模板的输出编码规则。
- **验收标准**　样例文件名中的标点与多语言字符能正常显示。

## CVE-2026-152076

**Acronis Backup 扩展（Plesk）** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-152076) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-152076.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12784)

登记更新于 2026-12-18，核对于 2026-12-22。

- **原因分类**　文件下载的授权判断不正确。
- **更新依据**　Acronis 登记将早于 1.8.13.666 的构建列入影响范围，详见 SEC-12784。
- **设计原则**　读取备份信息前应核对资源归属。
- **维护建议**　核对备份角色及文件的可下载范围。
- **验收标准**　示例角色可下载的文件清单符合权限矩阵。

## CVE-2026-152075

**Acronis Backup 插件（cPanel 与 WHM）** · CWE-639 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-152075) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-152075.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12783)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　操作结果的访问授权不充分。
- **更新依据**　Acronis 登记将早于 1.9.3.1039 的构建列入影响范围，详见 SEC-12783。
- **设计原则**　操作结果的可见范围应由资源归属决定。
- **维护建议**　按角色核对操作结果的展示范围。
- **验收标准**　各示例角色可见的操作结果符合审批清单。

## CVE-2026-152074

**Acronis Backup 插件（cPanel 与 WHM）** · CWE-61 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-152074) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-152074.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12738)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　符号链接处理影响了操作权限边界。
- **更新依据**　Acronis 登记将早于 1.9.3.1039 的构建列入影响范围，详见 SEC-12738。
- **设计原则**　文件操作应始终遵守调用者的权限。
- **维护建议**　核对维护任务的角色和目录归属。
- **验收标准**　正常任务的操作身份与目录记录一致。

## CVE-2026-152073

**Acronis Backup 扩展（Plesk）** · CWE-61 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-152073) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-152073.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12737)

登记更新于 2026-12-18，核对于 2026-12-22。

- **原因分类**　文件读取时对符号链接处理不充分。
- **更新依据**　Acronis 登记将早于 1.8.13.666 的构建列入影响范围，详见 SEC-12737。
- **设计原则**　文件读取应限于获准位置。
- **维护建议**　核对备份来源目录与映射记录。
- **验收标准**　常规备份样本均来自批准的目录。

## CVE-2026-152072

**Acronis Backup 插件（cPanel 与 WHM）** · CWE-276 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-152072) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-152072.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12787)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　目录的默认权限范围过宽。
- **更新依据**　Acronis 登记将早于 1.9.3.1039 的构建列入影响范围，详见 SEC-12787。
- **设计原则**　存储目录应遵守最小权限原则。
- **维护建议**　核对备份目录权限基线。
- **验收标准**　备份目录的访问清单与角色审批一致。

## CVE-2026-152070

**Acronis Backup 插件（cPanel 与 WHM）** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-152070) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-152070.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12765)

登记更新于 2026-12-19，核对于 2026-12-20。

- **原因分类**　资源访问授权判断不正确。
- **更新依据**　登记将 1.9.3.1039 之前的构建列入影响范围，见 SEC-12765。
- **设计原则**　每项操作应符合所属角色与资源范围。
- **维护建议**　将权限基线与更新记录一并复核。
- **验收标准**　正常操作的可见范围与审批矩阵相符。

## CVE-2026-151754

**Barracuda Email Security Gateway** · CWE-306、CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-151754) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-151754.json) · [公告](https://trust.barracuda.com/security/cve-2026-151754)

登记更新于 2026-12-18，核对于 2026-12-22。

- **原因分类**　身份验证和命令处理边界不充分。
- **更新依据**　Barracuda 公告要求 ESG 更新至固件 9.4.0.033。
- **设计原则**　日志内容应作为数据处理，管理操作应核验身份。
- **维护建议**　逐台核对 ESG 固件，单独保存本次维护凭证。
- **验收标准**　设备上报的固件与公告要求相符，常规邮件处理和日志归档正常。

## CVE-2026-151113

**PHP 的 Apache 模块（内部重定向）** · CWE-1265、CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-151113) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-151113.json) · [公告](https://github.com/php/php-src/security/advisories/GHSA-6mvj-rw88-vq2q)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　嵌套处理中的对象生命周期管理不当。
- **更新依据**　PHP 变更记录列出 8.2.37、8.3.38、8.4.29、8.5.14 和 8.6.1 的修正。
- **设计原则**　每个请求应有独立且有效的上下文。
- **维护建议**　在发行记录中注明 Web 服务器模块与 PHP 的配套版本。
- **验收标准**　站点既有页面跳转结果符合预期，常规访问日志完整。

## CVE-2026-151084

**GitLab CE/EE 与 Image::ExifTool** · CWE-95 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-151084) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-151084.json) · [公告](https://docs.gitlab.com/releases/patches/patch-release-gitlab-19-6-4-released/)

登记更新于 2026-12-16，核对于 2026-12-17。

- **原因分类**　数据与动态表达式的处理边界。
- **更新依据**　GitLab 补丁公告同时说明了打包版本与自行编译安装的更新要求。
- **设计原则**　主应用和独立安装的依赖都应有版本记录。
- **维护建议**　分别记录 GitLab 与实际使用的 ExifTool 的更新状态。
- **验收标准**　维护后，示例图片的正常上传与元数据展示符合基线。

## CVE-2026-151070

**PHP 的 MySQL 字符串处理** · CWE-116、CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-151070) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-151070.json) · [公告](https://github.com/php/php-src/security/advisories/GHSA-2pc2-jj6q-5rph)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　编码与数据库语句边界处理不当。
- **更新依据**　PHP 变更记录列出 8.2.37、8.3.38、8.4.29、8.5.14 和 8.6.1 的修正。
- **设计原则**　查询结构与文本值应分开处理。
- **维护建议**　统一数据库连接字符集设置，检查参数化查询规范。
- **验收标准**　正常多语言文本往返后保持原值，连接编码与配置一致。

## CVE-2026-150739

**PHP DateTimeZone 时区转换信息查询** · CWE-770、CWE-834 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150739) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-150739.json) · [公告](https://github.com/php/php-src/security/advisories/GHSA-2cjx-4p9f-p5vq)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　迭代和资源消耗缺少合理限制。
- **更新依据**　PHP 变更记录列出 8.2.37、8.3.38、8.4.29、8.5.14 和 8.6.1 的修正。
- **设计原则**　时间范围和计算工作量都应有上限。
- **维护建议**　为日期查询维护合理的时间范围与资源预算。
- **验收标准**　正常时区转换记录与日历基准一致，处理时间在预算内。

## CVE-2026-150691

**PHP OPcache 的 JIT 编译** · CWE-459、CWE-825 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150691) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-150691.json) · [公告](https://github.com/php/php-src/security/advisories/GHSA-72xx-jh52-448m)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　中断清理不完整，可能引用失效对象。
- **更新依据**　PHP 变更记录列出 8.2.37、8.3.38、8.4.29、8.5.14 和 8.6.1 的修正。
- **设计原则**　共享缓存只能发布完整有效的编译结果。
- **维护建议**　更新时按发布流程刷新缓存并核对进程版本。
- **验收标准**　正常启动后缓存状态健康，应用输出与升级前基线一致。

## CVE-2026-150630

**PHP 的 Apache 模块（脚本中止处理）** · CWE-416、CWE-460 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150630) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-150630.json) · [公告](https://github.com/php/php-src/security/advisories/GHSA-q3c8-9r63-7m6r)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　异常退出时资源清理不当，存在释放后使用。
- **更新依据**　PHP 变更记录列出 8.2.37、8.3.38、8.4.29、8.5.14 和 8.6.1 的修正。
- **设计原则**　异常结束与正常结束都应有明确的清理顺序。
- **维护建议**　同步维护 Apache 加载的 PHP 模块和运行时。
- **验收标准**　模块版本符合清单，例行维护重启后页面正常呈现。

## CVE-2026-150582

**Apache Traffic Server** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150582) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-150582.json) · [公告](https://lists.apache.org/thread/cdsdplz88jyroyxxtwsp0c5333tn5xh3)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　资源访问授权判断不正确。
- **更新依据**　Apache 登记建议按分支升级至 9.2.17 或 10.2.2。
- **设计原则**　每项操作应符合所属角色与资源范围。
- **维护建议**　将权限基线与更新记录一并复核。
- **验收标准**　正常操作的可见范围与审批矩阵相符。

## CVE-2026-150577

**Apache Traffic Server** · CWE-444 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150577) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-150577.json) · [公告](https://lists.apache.org/thread/cdsdplz88jyroyxxtwsp0c5333tn5xh3)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　消息边界在不同处理层的解释不一致。
- **更新依据**　Apache 登记建议按分支升级至 9.2.17 或 10.2.2。
- **设计原则**　相邻组件应使用一致的消息格式。
- **维护建议**　同步维护接口约定和服务版本。
- **验收标准**　标准业务样例在各层产生一致的消息记录。

## CVE-2026-150548

**Apache Traffic Server** · CWE-125 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150548) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-150548.json) · [公告](https://lists.apache.org/thread/cdsdplz88jyroyxxtwsp0c5333tn5xh3)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　内存读取边界检查不足。
- **更新依据**　Apache 登记建议升级至 10.2.1，未列出受影响的 9.x 版本。
- **设计原则**　读取范围应受实际数据长度约束。
- **维护建议**　更新相关模块并核对其启用状态。
- **验收标准**　标准样例处理正常，相关模块版本符合维护清单。

## CVE-2026-150543

**Apache Traffic Server** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150543) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-150543.json) · [公告](https://lists.apache.org/thread/cdsdplz88jyroyxxtwsp0c5333tn5xh3)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　资源访问授权判断不正确。
- **更新依据**　Apache 登记列出 10.2.0 和 10.2.1，建议更新至 10.2.2。
- **设计原则**　每项操作应符合所属角色与资源范围。
- **维护建议**　将权限基线与更新记录一并复核。
- **验收标准**　正常操作的可见范围与审批矩阵相符。

## CVE-2026-150542

**Apache Traffic Server** · CWE-488 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150542) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-150542.json) · [公告](https://lists.apache.org/thread/cdsdplz88jyroyxxtwsp0c5333tn5xh3)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　不同事务之间未充分隔离连接设置。
- **更新依据**　Apache 登记列出的分支修复版本为 9.2.17 和 10.2.1。
- **设计原则**　事务专属设置应随事务结束而清理。
- **维护建议**　分别记录会话默认配置与临时覆盖规则。
- **验收标准**　常规事务结束后配置回到批准的基线。

## CVE-2026-150536

**Apache Traffic Server** · CWE-444 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150536) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-150536.json) · [公告](https://lists.apache.org/thread/cdsdplz88jyroyxxtwsp0c5333tn5xh3)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　消息边界在不同处理层的解释不一致。
- **更新依据**　Apache 登记列出 9.2.17 和 10.2.2 两个更新版本。
- **设计原则**　相邻组件应使用一致的消息格式。
- **维护建议**　同步维护接口约定和服务版本。
- **验收标准**　标准业务样例在各层产生一致的消息记录。

## CVE-2026-150519

**Movable Type Data API 密码重置邮件** · CWE-116 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150519) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-150519.json) · [公告](https://movabletype.org/news/2026/12/mt-933-released.html)

登记更新于 2026-12-23，核对于 2026-12-25。

- **原因分类**　生成邮件时未充分按输出格式编码数据。
- **更新依据**　Movable Type 官方发布说明列出 9.3.3、9.0.13 和 8.8.9 的修复。
- **设计原则**　邮件模板应按内容所在位置编码动态文本。
- **维护建议**　为邮件模板维护格式规范与发布审核记录。
- **验收标准**　标准通知邮件的文字和版式与批准的模板一致，模板更新有记录。

## CVE-2026-150291

**AWS Defect Detection Application 的 Edge CV Portal 角色管理** · CWE-807、CWE-1188 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150291) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-150291.json) · [公告](https://aws.amazon.com/security/security-bulletins/2026-216-aws/)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　可变的账户属性参与了管理权限判断。
- **更新依据**　AWS 公告 2026-216-AWS 列出修订 d02a182b。应核对实际部署版本是否包含该修订。
- **设计原则**　管理权限应由独立审批记录决定。
- **维护建议**　复核管理角色的分配与变更流程。
- **验收标准**　管理角色清单与审批记录一致。

## CVE-2026-150290

**AWS Defect Detection Application 的 Edge CV Portal 模型编译** · CWE-807、CWE-862 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150290) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-150290.json) · [公告](https://aws.amazon.com/security/security-bulletins/2026-216-aws/)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　编译授权依据包含不可信的请求数据。
- **更新依据**　AWS 公告 2026-216-AWS 列出修订 69b8cb32。应核对实际部署版本是否包含该修订。
- **设计原则**　操作权限应由服务端确认。
- **维护建议**　维护编译任务与角色权限的对应关系。
- **验收标准**　日常编译任务可追溯到获批的操作者。

## CVE-2026-150185

**PHP 线程安全构建的多字节字符处理** · CWE-459、CWE-835 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150185) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-150185.json) · [公告](https://github.com/php/php-src/security/advisories/GHSA-m3cg-vcm6-v2vc)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　状态清理不完整，循环可能无法正常结束。
- **更新依据**　PHP 变更记录列出 8.2.37、8.3.38、8.4.29、8.5.14 和 8.6.1 的修正。
- **设计原则**　字符处理状态应与当前任务绑定。
- **维护建议**　在升级清单中记录线程安全构建类型和语言环境。
- **验收标准**　例行多语言任务在预期时间内完成，结果与基线一致。

## CVE-2026-150126

**AWS Defect Detection Application 的 Edge CV Portal 存储访问** · CWE-639、CWE-862 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-150126) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-150126.json) · [公告](https://aws.amazon.com/security/security-bulletins/2026-216-aws/)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　资源选择与访问授权未充分分离。
- **更新依据**　AWS 公告 2026-216-AWS 列出修订 d02a182b。应核对实际部署版本是否包含该修订。
- **设计原则**　访问权限应依据受信任的资源归属。
- **维护建议**　核对资源归属清单和授权记录。
- **验收标准**　示例账户的存储范围符合批准清单。

## CVE-2026-149568

**VMware Workstation、Fusion 与 Remote Console** · CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-149568) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-149568.json) · [公告](https://support.broadcom.com/web/ecx/support-content-notification/-/external/content/SecurityAdvisories/0/39937)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　内存写入范围检查不足。
- **更新依据**　Broadcom 公告 VMSA-2026-0012.1 提供了受影响产品与修复版本的对应表，需按产品和发行分支核对。
- **设计原则**　写入长度必须受可用空间限制。
- **维护建议**　核对组件所属系统的安全更新与构建号。
- **验收标准**　各产品更新版本与矩阵一致，常规控制台操作结果符合基线。

## CVE-2026-149565

**VMware vCenter 及相关套件** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-149565) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-149565.json) · [公告](https://support.broadcom.com/web/ecx/support-content-notification/-/external/content/SecurityAdvisories/0/39937)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　系统操作和外部数据的边界处理不当。
- **更新依据**　Broadcom 公告 VMSA-2026-0012.1 提供了受影响产品与修复版本的对应表，需按产品和发行分支核对。
- **设计原则**　业务数据与系统命令应分开管理。
- **维护建议**　维护允许的系统操作清单并记录变更。
- **验收标准**　常规任务产生的操作记录与预定清单一致。

## CVE-2026-149559

**VMware Workstation 的 HGFS 组件** · CWE-59 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-149559) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-149559.json) · [公告](https://support.broadcom.com/web/ecx/support-content-notification/-/external/content/SecurityAdvisories/0/39937)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　文件链接的解析边界处理不当。
- **更新依据**　Broadcom 公告 VMSA-2026-0012.1 提供了受影响产品与修复版本的对应表，需按产品和发行分支核对。
- **设计原则**　文件访问应限于明确批准的位置。
- **维护建议**　按产品核对目录映射和更新版本。
- **验收标准**　示例文件的存取位置与批准的配置一致。

## CVE-2026-149558

**VMware Workstation 与 Fusion 的 VMXNET3 组件** · CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-149558) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-149558.json) · [公告](https://support.broadcom.com/web/ecx/support-content-notification/-/external/content/SecurityAdvisories/0/39937)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　内存写入范围检查不足。
- **更新依据**　Broadcom 公告 VMSA-2026-0012.1 提供了受影响产品与修复版本的对应表，需按产品和发行分支核对。
- **设计原则**　写入长度必须受可用空间限制。
- **维护建议**　核对组件所属系统的安全更新与构建号。
- **验收标准**　升级后虚拟网卡正常连接，设备版本符合审批清单。

## CVE-2026-149557

**VMware Workstation 与 Fusion 的共享文件夹组件** · CWE-122 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-149557) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-149557.json) · [公告](https://support.broadcom.com/web/ecx/support-content-notification/-/external/content/SecurityAdvisories/0/39937)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　堆内存容量管理不当。
- **更新依据**　Broadcom 公告 VMSA-2026-0012.1 提供了受影响产品与修复版本的对应表，需按产品和发行分支核对。
- **设计原则**　组件应遵守分配的内存范围。
- **维护建议**　按虚拟化产品和构建号复核厂商修复表。
- **验收标准**　常用虚拟设备功能正常，构建号与维护单一致。

## CVE-2026-149556

**VMware ESX、Workstation、Fusion 及相关套件的 SVGA 组件** · CWE-119 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-149556) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-149556.json) · [公告](https://support.broadcom.com/web/ecx/support-content-notification/-/external/content/SecurityAdvisories/0/39937)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　内存容量或访问边界处理不当。
- **更新依据**　Broadcom 公告 VMSA-2026-0012.1 提供了受影响产品与修复版本的对应表，需按产品和发行分支核对。
- **设计原则**　组件应遵守分配的内存范围。
- **维护建议**　按虚拟化产品和构建号复核厂商修复表。
- **验收标准**　常用虚拟设备功能正常，构建号与维护单一致。

## CVE-2026-149137

**FortiAnalyzer、FortiAnalyzer Cloud、FortiManager、FortiManager Cloud** · CWE-22 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-149137) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-149137.json) · [公告](https://fortiguard.fortinet.com/psirt/FG-IR-26-295)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　资源边界。
- **更新依据**　登记包含解决方案。厂商公告正文暂未取得，具体更新要求待核。
- **设计原则**　文件和服务应有明确的允许访问范围。
- **维护建议**　区分本地部署和云服务，分别核对维护公告及更新凭证。
- **验收标准**　示例工作流使用的资源与审批清单一致。

## CVE-2026-148045

**Google Chrome** · CWE-122 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-148045) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-148045.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_01009249016.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　Chrome 桌面稳定版更新公告列出了该项修复。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　按平台和发布渠道核对浏览器更新状态。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-147989

**Google Chrome** · CWE-457 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-147989) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-147989.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_01009249016.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　Chrome 桌面稳定版更新公告列出了该项修复。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　按平台和发布渠道核对浏览器更新状态。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-147933

**Google Chrome** · CWE-122 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-147933) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-147933.json) · [公告](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_01009249016.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　Chrome 桌面稳定版更新公告列出了该项修复。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　按平台和发布渠道核对浏览器更新状态。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-147577

**FortiAnalyzer、FortiAnalyzer Cloud、FortiManager、FortiManager Cloud** · CWE-287 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-147577) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-147577.json) · [公告](https://fortiguard.fortinet.com/psirt/FG-IR-26-290)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　身份与操作确认。
- **更新依据**　登记包含解决方案。厂商公告正文暂未取得，具体更新要求待核。
- **设计原则**　重要操作应保留身份及意愿确认。
- **维护建议**　区分本地部署和云服务，分别核对维护公告及更新凭证。
- **验收标准**　正常操作的身份记录与审批流程一致，取消操作不会改变状态。

## CVE-2026-147086

**Firefox、Thunderbird** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-147086) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-147086.json) · [公告](https://www.mozilla.org/security/advisories/mfsa2026-136/)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　并发与内存生命周期。
- **更新依据**　Mozilla 的 Firefox 162 公告列有此项修复，其他渠道需分别核对。
- **设计原则**　浏览器与邮件客户端应保留各自的更新依据。
- **维护建议**　分别查阅 Firefox 与 Thunderbird 对应渠道的更新说明。
- **验收标准**　升级后，常用浏览功能的正常样例通过，版本记录与批准的发行渠道一致。

## CVE-2026-147025

**Firefox、Thunderbird** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-147025) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-147025.json) · [公告](https://www.mozilla.org/security/advisories/mfsa2026-136/)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　缓存边界处理。
- **更新依据**　Mozilla 的 Firefox 162 公告列有此项修复，其他渠道需分别核对。
- **设计原则**　浏览器与邮件客户端应保留各自的更新依据。
- **维护建议**　分别查阅 Firefox 与 Thunderbird 对应渠道的更新说明。
- **验收标准**　升级后，常用浏览功能的正常样例通过，版本记录与批准的发行渠道一致。

## CVE-2026-146888

**Mitel MiCollab 音视频会议组件（AWV）** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-146888) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-146888.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-19，核对于 2026-12-20。

- **原因分类**　系统操作和外部数据的边界处理不当。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　业务数据与系统命令应分开管理。
- **维护建议**　维护允许的系统操作清单并记录变更。
- **验收标准**　常规任务产生的操作记录与预定清单一致。

## CVE-2026-146879

**Mitel MiCollab 音视频会议组件（AWV）** · CWE-798 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-146879) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-146879.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-19，核对于 2026-12-20。

- **原因分类**　凭据被硬编码。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　身份凭据应独立管理并可按策略轮换。
- **维护建议**　按公告核对维护版本与凭据管理责任。
- **验收标准**　版本和轮换审批记录齐全，正常服务可用。

## CVE-2026-146868

**Mitel MiCollab Client Service 与 MiVB SVI** · CWE-434 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-146868) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-146868.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-19，核对于 2026-12-20。

- **原因分类**　文件类型限制不充分。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。MiVB SVI 分支另列 R2.1.0.9-6 或更高版本。
- **设计原则**　文件处理范围应与业务用途一致。
- **维护建议**　按产品核对文件策略与更新版本。
- **验收标准**　获批的示例文档仍可按正常流程使用。

## CVE-2026-146859

**Mitel MiCollab 音视频会议组件（AWV）** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-146859) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-146859.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-19，核对于 2026-12-20。

- **原因分类**　系统操作和外部数据的边界处理不当。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　业务数据与系统命令应分开管理。
- **维护建议**　维护允许的系统操作清单并记录变更。
- **验收标准**　常规任务产生的操作记录与预定清单一致。

## CVE-2026-146857

**Mitel MiCollab 音视频会议组件（AWV）** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-146857) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-146857.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0015)

登记更新于 2026-12-19，核对于 2026-12-20。

- **原因分类**　数据库指令和数据未充分分离。
- **更新依据**　Mitel 在 MISA-2026-0015 中列出 MiCollab 10.3 HF1（10.3.0.105）或更高版本。
- **设计原则**　查询结构和数据值应由独立接口管理。
- **维护建议**　维护参数化查询规范与依赖版本清单。
- **验收标准**　带标点的标准名称能正常保存和读取。

## CVE-2026-146391

**Linux 内核 TAP 驱动** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-146391) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-146391.json) · [公告](https://lists.openwall.net/linux-cve-announce/2026/12/22/143)

登记更新于 2026-12-22，核对于 2026-12-24。

- **原因分类**　对象生命周期结束后仍保留旧引用。
- **更新依据**　Linux 上游公告列出的修复版本包括 6.12.123 和 6.18.69，发行版回补情况需另核对。
- **设计原则**　驱动资源的使用期限应与对象生命周期一致。
- **维护建议**　将 TAP 驱动维护记录与发行版内核公告对应。
- **验收标准**　常规虚拟网络设备的启动与关闭记录完整，版本与维护清单一致。

## CVE-2026-146388

**Linux 内核 TUN 驱动** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-146388) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-146388.json) · [公告](https://lists.openwall.net/linux-cve-announce/2026/12/22/142)

登记更新于 2026-12-22，核对于 2026-12-24。

- **原因分类**　释放对象时仍有引用未清理。
- **更新依据**　Linux 上游公告列出的修复版本包括 6.12.123 和 6.18.69，发行版回补情况需另核对。
- **设计原则**　对象释放时应同步清理相关引用。
- **维护建议**　分别核对 TUN 驱动对应的内核版本和发行版回补记录。
- **验收标准**　维护后运行内核与变更单一致，常用虚拟网络接口正常启停。

## CVE-2026-145930

**Linux 内核** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-145930) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-145930.json) · [公告](https://security-tracker.debian.org/tracker/CVE-2026-145930)

登记更新于 2026-12-21，核对于 2026-12-22。

- **原因分类**　未确认，见登记分类。
- **更新依据**　Linux 上游登记列有修订。Debian 安全跟踪页列出 bookworm 6.1.195-1 与 trixie 6.12.122-1，其他发行版另核对。
- **设计原则**　上游修订和发行版交付分别记录。
- **维护建议**　按所用发行版核对更新来源，记录安装版本与实际运行版本。
- **验收标准**　维护后，运行内核版本与维护单一致，常用服务健康记录完整。

## CVE-2026-145795

**pgAdmin 4** · CWE-78、CWE-176 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-145795) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-145795.json) · [公告](https://www.pgadmin.org/news/)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　结构与数据分离、数据格式与类型。
- **更新依据**　pgAdmin 发布记录列出了安全更新，请对应实际安装渠道核对。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 pgAdmin 4 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-145782

**pgAdmin 4** · CWE-22 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-145782) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-145782.json) · [公告](https://www.pgadmin.org/news/)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　资源边界。
- **更新依据**　pgAdmin 发布记录列出了安全更新，请对应实际安装渠道核对。
- **设计原则**　文件和服务应有明确的允许访问范围。
- **维护建议**　核对 pgAdmin 4 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　示例工作流使用的资源与审批清单一致。

## CVE-2026-145717

**BIG-IP** · CWE-95 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-145717) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-145717.json) · [公告](https://my.f5.com/manage/s/article/K000163963)

登记更新于 2026-12-10，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　按产品和实际发行分支核对 F5 公告。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-145705

**Windows HTTP.sys** · CWE-125 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-145705) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-145705.json) · [公告](https://msrc.microsoft.com/update-guide/vulnerability/CVE-2026-145705)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　内存读取范围超出有效边界。
- **更新依据**　微软登记列出了补丁入口，按产品和系统版本核对适用更新。
- **设计原则**　数据读取应遵守已声明的有效范围。
- **维护建议**　按微软登记的 HTTP.sys 核对 Windows 更新，保留新闻中 IIS 的历史表述。
- **验收标准**　核对系统更新清单和正常服务健康记录，两者独立留档。

## CVE-2026-145459

**Apple iOS 和 iPadOS 的 MobileBackup** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-145459) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-145459.json) · [公告](https://support.apple.com/en-us/150281)

登记更新于 2026-12-22，核对于 2026-12-23。

- **原因分类**　备份流程处理数据库时，目录范围限制不足。
- **更新依据**　Apple 在 iOS 和 iPadOS 27.3.1 中限制了备份期间处理 SQLite 数据库的目录。
- **设计原则**　备份组件应只处理获准目录中的数据。
- **维护建议**　按设备型号核对系统更新记录，并维护备份数据范围清单。
- **验收标准**　设备系统版本与公告适用范围相符，常规备份和恢复记录中的数据范围符合清单。

## CVE-2026-145443

**Apple WebKit** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-145443) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-145443.json) · [公告](https://support.apple.com/en-us/150281)

登记更新于 2026-12-21，核对于 2026-12-23。

- **原因分类**　隐私相关状态管理不当可能导致信息披露。
- **更新依据**　Apple 登记列出 iOS、iPadOS、macOS Golden Gate、Safari、visionOS 和 HomeView Software 的 27.3.1 更新。
- **设计原则**　隐私设置应在浏览状态变化时持续生效。
- **维护建议**　分开保存系统和浏览器的版本记录，复核已批准的隐私设置。
- **验收标准**　更新后系统和浏览器版本均有记录，日常浏览时的隐私设置与批准基线相符。

## CVE-2026-144980

**Movable Type Data API** · CWE-203 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-144980) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-144980.json) · [公告](https://movabletype.org/news/2026/12/mt-933-released.html)

登记更新于 2026-12-24，核对于 2026-12-25。

- **原因分类**　Data API 对不同数据状态的展示存在差异。
- **更新依据**　Movable Type 官方发布说明列出 9.3.3、9.0.13 和 8.8.9 的修复。尚未据此确认 PowerCMS 的修复版本。
- **设计原则**　响应内容应遵守用户的数据可见范围。
- **维护建议**　为各角色维护可见字段清单。
- **验收标准**　常规数据展示符合各角色批准的字段范围，版本记录与发布说明一致。

## CVE-2026-144435

**F5 AI Guardrails and Red Team** · CWE-918 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-144435) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-144435.json) · [公告](https://my.f5.com/manage/s/article/K000163962)

登记更新于 2026-12-10，核对于 2026-12-16。

- **原因分类**　资源边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　文件和服务应有明确的允许访问范围。
- **维护建议**　按产品和实际发行分支核对 F5 公告。
- **验收标准**　示例工作流使用的资源与审批清单一致。

## CVE-2026-143948

**Node.js** · CWE-400 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-143948) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-143948.json) · [公告](https://nodejs.org/en/blog/vulnerability/december-2026-security-releases)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　资源使用。
- **更新依据**　Node.js 12 月 9 日的安全发布说明列出此项，请按所用发行线核对更新。
- **设计原则**　工作量应与业务需求和运行预算相符。
- **维护建议**　核对 Node.js 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　固定样本的运行时间与资源占用符合预设预算。

## CVE-2026-143945

**Node.js 26 的 V8 JSON 解析组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-143945) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-143945.json) · [公告](https://nodejs.org/en/blog/vulnerability/december-2026-json-parse-vulnerability)

登记更新于 2026-12-18，核对于 2026-12-18。

- **原因分类**　释放后仍使用对象。
- **更新依据**　Node.js 公告要求 26 系列升级至 26.15.1 或更高版本。
- **设计原则**　解析期间必须保持相关对象有效。
- **维护建议**　核对运行时和容器镜像的版本，安排服务重启。
- **验收标准**　重启后各实例报告目标版本，常用 JSON 样例的处理结果与基线一致。

## CVE-2026-143943

**Node.js** · CWE-295 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-143943) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-143943.json) · [公告](https://nodejs.org/en/blog/vulnerability/december-2026-security-releases)

登记更新于 2026-12-14，核对于 2026-12-16。

- **原因分类**　信任与完整性。
- **更新依据**　Node.js 12 月 9 日的安全发布说明列出此项，请按所用发行线核对更新。
- **设计原则**　组件来源和完整性应有独立的验证记录。
- **维护建议**　核对 Node.js 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常更新包的来源、签名或摘要与发布方记录相符。

## CVE-2026-143942

**Node.js** · CWE-295 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-143942) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-143942.json) · [公告](https://nodejs.org/en/blog/vulnerability/december-2026-security-releases)

登记更新于 2026-12-14，核对于 2026-12-16。

- **原因分类**　信任与完整性。
- **更新依据**　Node.js 12 月 9 日的安全发布说明列出此项，请按所用发行线核对更新。
- **设计原则**　组件来源和完整性应有独立的验证记录。
- **维护建议**　核对 Node.js 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常更新包的来源、签名或摘要与发布方记录相符。

## CVE-2026-143941

**Node.js** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-143941) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-143941.json) · [公告](https://nodejs.org/en/blog/vulnerability/december-2026-security-releases)

登记更新于 2026-12-14，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　Node.js 12 月 9 日的安全发布说明列出此项，请按所用发行线核对更新。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对 Node.js 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-143532

**Linux 内核** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-143532) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-143532.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-143532)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　未确认，见登记分类。
- **更新依据**　内核登记引用了上游修订，发行版回补情况仍需单独核对。
- **设计原则**　更新记录应能追溯到具体组件与发布渠道。
- **维护建议**　按所用发行版核对内核更新，区分上游修订与发行版回补。
- **验收标准**　更新前后分别保存版本凭证，常用功能的验收结果符合维护基线。

## CVE-2026-143466

**Linux 内核** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-143466) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-143466.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-143466)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　未确认，见登记分类。
- **更新依据**　内核登记引用了上游修订，发行版回补情况仍需单独核对。
- **设计原则**　更新记录应能追溯到具体组件与发布渠道。
- **维护建议**　按所用发行版核对内核更新，区分上游修订与发行版回补。
- **验收标准**　更新前后分别保存版本凭证，常用功能的验收结果符合维护基线。

## CVE-2026-143204

**Linux 内核** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-143204) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-143204.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-143204)

登记更新于 2026-12-06，核对于 2026-12-16。

- **原因分类**　未确认，见登记分类。
- **更新依据**　内核登记引用了上游修订，发行版回补情况仍需单独核对。
- **设计原则**　更新记录应能追溯到具体组件与发布渠道。
- **维护建议**　按所用发行版核对内核更新，区分上游修订与发行版回补。
- **验收标准**　更新前后分别保存版本凭证，常用功能的验收结果符合维护基线。

## CVE-2026-142748

**Microsoft .NET Framework** · CWE-94 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-142748) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-142748.json) · [公告](https://msrc.microsoft.com/update-guide/vulnerability/CVE-2026-142748)

登记更新于 2026-12-18，核对于 2026-12-21。

- **原因分类**　生成代码与数据之间的边界处理不当。
- **更新依据**　微软登记列出了补丁入口，按产品和系统版本核对适用更新。
- **设计原则**　应用代码和业务数据应分开管理。
- **维护建议**　独立核对框架和操作系统的更新凭证。
- **验收标准**　例行更新后，框架版本和示例应用的启动结果均有记录。

## CVE-2026-142621

**Grafana SQL Expressions** · CWE-362 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-142621) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-142621.json) · [公告](https://grafana.com/security/security-advisories/cve-2026-142621)

登记更新于 2026-12-23，核对于 2026-12-24。

- **原因分类**　并发操作对共享状态的协调不足。
- **更新依据**　Grafana 发行记录列出 12.4.18、13.0.16、13.1.13、13.2.9、13.3.4 和 13.4.1 的修正。
- **设计原则**　并发任务应隔离各自的工作状态。
- **维护建议**　记录表达式功能的启用情况与对应的维护版本。
- **验收标准**　相同示例数据的例行计算结果符合基线，运行版本与变更单一致。

## CVE-2026-142511

**WatchGuard System Manager** · CWE-306、CWE-862 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-142511) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-142511.json) · [公告](https://psirt.watchguard.com/CVE-2026-142511)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　权限管理、身份与操作确认。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 WatchGuard System Manager 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-142383

**FortiWeb** · CWE-22 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-142383) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-142383.json) · [公告](https://fortiguard.fortinet.com/psirt/FG-IR-26-280)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　资源边界。
- **更新依据**　Fortinet 提交的公开登记列出 8.0.6、7.6.10、7.4.14、7.2.13 或同分支更高版本。厂商公告页暂未取得。
- **设计原则**　文件和服务应有明确的允许访问范围。
- **维护建议**　区分本地部署和云服务，分别核对维护公告及更新凭证。
- **验收标准**　示例工作流使用的资源与审批清单一致。

## CVE-2026-142125

**OpenVPN** · CWE-501、CWE-829 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-142125) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-142125.json) · [公告](https://community.openvpn.net/Security%20Announcements/CVE-2026-142125)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　信任与完整性、数据格式与类型。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　组件来源和完整性应有独立的验证记录。
- **维护建议**　按安装渠道核对客户端或服务端的更新记录。
- **验收标准**　正常更新包的来源、签名或摘要与发布方记录相符。

## CVE-2026-142119

**ONLYOFFICE Workspace** · CWE-345、CWE-502 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-142119) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-142119.json) · [公告](https://www.onlyoffice.com/blog/2026/11/onlyoffice-workspace-12-9)

登记更新于 2026-12-16，核对于 2026-12-17。

- **原因分类**　数据真实性与格式校验。
- **更新依据**　公开登记列出解决方案并指向 ONLYOFFICE Workspace 12.9 的发行说明。
- **设计原则**　业务数据在处理前需确认来源和格式。
- **维护建议**　核对安装渠道与套件版本，保留配置变更记录。
- **验收标准**　标准示例文档的打开、编辑和保存结果符合基线。

## CVE-2026-142094

**OpenVPN** · CWE-476、CWE-617 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-142094) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-142094.json) · [公告](https://community.openvpn.net/Security%20Announcements/CVE-2026-142094)

登记更新于 2026-12-14，核对于 2026-12-16。

- **原因分类**　内存与长度边界、错误处理。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　按安装渠道核对客户端或服务端的更新记录。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-142041

**Endpoint Security** · CWE-129、CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-142041) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-142041.json) · [公告](https://psirt.watchguard.com/CVE-2026-142041)

登记更新于 2026-12-02，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　WatchGuard 公告建议更新到相应发行分支的修复版本。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对 Endpoint Security 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-141501

**Adobe Experience Manager as a Cloud Service、Adobe Experience Manager 6.5 LTS、Adobe Experience Manager 6.5** · CWE-94 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141501) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141501.json) · [公告](https://www.adobe.com/trust/security/products/experience-manager/apsb26-236.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-141500

**Adobe Experience Manager as a Cloud Service、Adobe Experience Manager 6.5 LTS、Adobe Experience Manager 6.5** · CWE-611 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141500) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141500.json) · [公告](https://www.adobe.com/trust/security/products/experience-manager/apsb26-236.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　数据格式与类型。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据类型和格式应由清楚的接口契约定义。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准数据样例经过转换后，字段类型与约定一致。

## CVE-2026-141475

**Dreamweaver Desktop** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141475) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141475.json) · [公告](https://www.adobe.com/trust/security/products/dreamweaver/apsb26-224.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-141275

**Virtual Traffic Manager** · CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141275) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141275.json) · [公告](https://hub.ivanti.com/s/article/Security-Advisory-Ivanti-Virtual-Traffic-Manager-CVE-2026-141275-CVE-2026-142393)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　身份与操作确认。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　重要操作应保留身份及意愿确认。
- **维护建议**　核对 Virtual Traffic Manager 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常操作的身份记录与审批流程一致，取消操作不会改变状态。

## CVE-2026-141168

**Dreamweaver Desktop** · CWE-20 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141168) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141168.json) · [公告](https://www.adobe.com/trust/security/products/dreamweaver/apsb26-224.html)

登记更新于 2026-12-10，核对于 2026-12-16。

- **原因分类**　数据格式与类型。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据类型和格式应由清楚的接口契约定义。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准数据样例经过转换后，字段类型与约定一致。

## CVE-2026-141165

**Dreamweaver Desktop** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141165) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141165.json) · [公告](https://www.adobe.com/trust/security/products/dreamweaver/apsb26-224.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-141162

**Dreamweaver Desktop** · CWE-95 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141162) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141162.json) · [公告](https://www.adobe.com/trust/security/products/dreamweaver/apsb26-224.html)

登记更新于 2026-12-10，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-141161

**Dreamweaver Desktop** · CWE-22 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141161) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141161.json) · [公告](https://www.adobe.com/trust/security/products/dreamweaver/apsb26-224.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　资源边界。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　文件和服务应有明确的允许访问范围。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　示例工作流使用的资源与审批清单一致。

## CVE-2026-141138

**NGINX Open Source、NGINX Plus** · CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141138) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141138.json) · [公告](https://my.f5.com/manage/s/article/K000163958)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　按产品和实际发行分支核对 F5 公告。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-141135

**NGINX Open Source、NGINX Plus** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141135) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141135.json) · [公告](https://my.f5.com/manage/s/article/K000163957)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　按产品和实际发行分支核对 F5 公告。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-141133

**NGINX Open Source、NGINX Plus** · CWE-908 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141133) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141133.json) · [公告](https://my.f5.com/manage/s/article/K000163956)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　按产品和实际发行分支核对 F5 公告。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-141132

**NGINX Open Source、NGINX Plus** · CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141132) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141132.json) · [公告](https://my.f5.com/manage/s/article/K000163955)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　按产品和实际发行分支核对 F5 公告。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-141128

**NGINX Open Source、NGINX Plus** · CWE-843 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141128) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-141128.json) · [公告](https://my.f5.com/manage/s/article/K000163953)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　数据格式与类型。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据类型和格式应由清楚的接口契约定义。
- **维护建议**　按产品和实际发行分支核对 F5 公告。
- **验收标准**　标准数据样例经过转换后，字段类型与约定一致。

## CVE-2026-141110

**Citrix NetScaler SVM** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-141110) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-141110.json) · [公告](https://support.citrix.com/support-home/kbsearch/article?articleNumber=CTX697390)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　身份确认与访问控制。
- **更新依据**　Citrix 在 CTX697390 中建议安装适用更新。
- **设计原则**　各管理组件需分别保留身份核验和更新记录。
- **维护建议**　按 CTX697390 中 SVM 对应的维护分支核对更新，分别记录各组件的维护结果。
- **验收标准**　更新清单单独列出 SVM 版本，例行管理功能符合已批准配置。

## CVE-2026-140097

**Vite、vite-plus** · CWE-116 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-140097) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-140097.json) · [公告](https://github.com/vitejs/vite/security/advisories/GHSA-p4f5-76q4-ffq7)

登记更新于 2026-12-14，核对于 2026-12-15。

- **原因分类**　输出编码或转义不当。
- **更新依据**　项目公告单列 Vite 与 vite-plus 的修复信息，应分别核对。
- **设计原则**　输出编码应与实际使用环境一致。
- **维护建议**　分别维护构建工具及其封装组件的版本清单。
- **验收标准**　重新构建示例项目后，依赖锁文件和输出文本符合预期。

## CVE-2026-139995

**react-router** · CWE-400、CWE-407 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-139995) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-139995.json) · [公告](https://github.com/remix-run/react-router/security/advisories/GHSA-2rq8-3rm6-2w8f)

登记更新于 2026-12-10，核对于 2026-12-16。

- **原因分类**　资源使用。
- **更新依据**　维护方在项目安全公告中列出了修复版本，按实际使用的发行分支核对。
- **设计原则**　工作量应与业务需求和运行预算相符。
- **维护建议**　核对 react-router 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　固定样本的运行时间与资源占用符合预设预算。

## CVE-2026-139968

**Movable Type 列表框架** · CWE-94 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-139968) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-139968.json) · [公告](https://movabletype.org/news/2026/12/mt-933-released.html)

登记更新于 2026-12-23，核对于 2026-12-25。

- **原因分类**　列表框架未充分隔离内容与程序逻辑。
- **更新依据**　Movable Type 官方发布说明列出 9.3.3、9.0.13 和 8.8.9 的修复。
- **设计原则**　展示内容与处理逻辑应分离。
- **维护建议**　对列表模板和内容处理规则分别进行变更审核。
- **验收标准**　正常列表内容按已审批的模板展示，模板版本与维护记录相符。

## CVE-2026-139951

**7-Zip、p7zip** · CWE-125 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-139951) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-139951.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-139951)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　登记资料标注了补丁参考，实际安装状态需另行确认。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　分别核对 7-Zip 与发行版所含 p7zip 的维护记录。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-139950

**7-Zip、p7zip** · CWE-125 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-139950) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-139950.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-139950)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　登记资料标注了补丁参考，实际安装状态需另行确认。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　分别核对 7-Zip 与发行版所含 p7zip 的维护记录。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-139949

**7-Zip、p7zip** · CWE-476 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-139949) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-139949.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-139949)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　分别核对 7-Zip 与发行版所含 p7zip 的维护记录。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-139948

**7-Zip、p7zip** · CWE-127 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-139948) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-139948.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-139948)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　分别核对 7-Zip 与发行版所含 p7zip 的维护记录。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-139947

**7-Zip、p7zip** · CWE-122 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-139947) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-139947.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-139947)

登记更新于 2026-12-10，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　登记资料标注了补丁参考，实际安装状态需另行确认。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　分别核对 7-Zip 与发行版所含 p7zip 的维护记录。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-138723

**Endpoint Security** · CWE-665 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-138723) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-138723.json) · [公告](https://psirt.watchguard.com/CVE-2026-138723)

登记更新于 2026-12-02，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　WatchGuard 公告建议更新到相应发行分支的修复版本。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对 Endpoint Security 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-138722

**Endpoint Security** · CWE-390、CWE-755 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-138722) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-138722.json) · [公告](https://psirt.watchguard.com/CVE-2026-138722)

登记更新于 2026-12-02，核对于 2026-12-16。

- **原因分类**　错误处理。
- **更新依据**　WatchGuard 公告建议更新到相应发行分支的修复版本。
- **设计原则**　异常处理应保留明确且可预期的状态。
- **维护建议**　核对 Endpoint Security 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　离线回归中的错误状态与产品文档一致。

## CVE-2026-138721

**Endpoint Security** · CWE-416、CWE-476 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-138721) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-138721.json) · [公告](https://psirt.watchguard.com/CVE-2026-138721)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　WatchGuard 公告建议更新到相应发行分支的修复版本。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对 Endpoint Security 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-138716

**Endpoint Security** · CWE-121、CWE-125、CWE-476 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-138716) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-138716.json) · [公告](https://psirt.watchguard.com/CVE-2026-138716)

登记更新于 2026-12-02，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　WatchGuard 公告建议更新到相应发行分支的修复版本。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对 Endpoint Security 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-138715

**Endpoint Security** · CWE-362、CWE-367、CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-138715) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-138715.json) · [公告](https://psirt.watchguard.com/CVE-2026-138715)

登记更新于 2026-12-02，核对于 2026-12-16。

- **原因分类**　内存与长度边界、并发一致性。
- **更新依据**　WatchGuard 公告建议更新到相应发行分支的修复版本。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对 Endpoint Security 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-138697

**Endpoint Security** · CWE-306、CWE-749 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-138697) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-138697.json) · [公告](https://psirt.watchguard.com/CVE-2026-138697)

登记更新于 2026-12-02，核对于 2026-12-16。

- **原因分类**　权限管理、身份与操作确认。
- **更新依据**　WatchGuard 公告建议更新到相应发行分支的修复版本。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 Endpoint Security 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-138442

**ServiceNow AI Platform** · CWE-470 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-138442) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-138442.json) · [公告](https://support.servicenow.com/kb?id=kb_article_view&sysparm_article=KB3241765)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　代码选择受到外部数据影响。
- **更新依据**　KB3241765 对应的登记按 Yokohama、Zurich 和 Australia 分支列出维护版本。
- **设计原则**　业务输入与可执行组件选择应分离。
- **维护建议**　维护批准的组件目录并核实平台补丁。
- **验收标准**　正常业务流程仅调用批准的组件。

## CVE-2026-138296

**7-Zip、p7zip** · CWE-122 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-138296) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-138296.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-138296)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　登记资料标注了补丁参考，实际安装状态需另行确认。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　分别核对 7-Zip 与发行版所含 p7zip 的维护记录。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-138268

**Plesk for Linux（RHEL 系列）** · CWE-610 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-138268) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-138268.json) · [公告](https://support.plesk.com/hc/en-us/articles/45699802187927)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　资源引用受外部影响。
- **更新依据**　Plesk 公告列出 18.0.82.7 和 18.0.83.1 两个分支的更新。
- **设计原则**　订阅数据应限于所属用户的权限范围。
- **维护建议**　按操作系统和 Plesk 分支核对更新清单。
- **验收标准**　更新凭证完整，订阅文件权限清单与批准范围相符。

## CVE-2026-138009

**ColdFusion 2025、ColdFusion 2023** · CWE-94 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-138009) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-138009.json) · [公告](https://www.adobe.com/trust/security/products/coldfusion/apsb26-192.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-138008

**ColdFusion 2025、ColdFusion 2023** · CWE-79 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-138008) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-138008.json) · [公告](https://www.adobe.com/trust/security/products/coldfusion/apsb26-192.html)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-137827

**Apache HTTP Server** · CWE-820 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-137827) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-137827.json) · [公告](https://httpd.apache.org/security/vulnerabilities_24.html)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　并发一致性。
- **更新依据**　Apache 在 HTTP Server 安全公告中列出了升级建议。
- **设计原则**　同一业务状态的变更应保持一致。
- **维护建议**　核对 Apache HTTP Server 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准并发单元测试的最终状态与预期一致。

## CVE-2026-137663

**NGINX Open Source、NGINX Plus** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-137663) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-137663.json) · [公告](https://my.f5.com/manage/s/article/K000163952)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　按产品和实际发行分支核对 F5 公告。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-136817

**Arista Edge Threat Management - Arista NG Firewall** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136817) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136817.json) · [公告](https://www.arista.com/en/support/advisories-notices/security-advisory/25285-security-advisory-0238)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 Arista Edge Threat Management - Arista NG Firewall 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-136813

**Arista Edge Threat Management - Arista NG Firewall** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136813) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136813.json) · [公告](https://www.arista.com/en/support/advisories-notices/security-advisory/25284-security-advisory-0237)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 Arista Edge Threat Management - Arista NG Firewall 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-136812

**Arista Edge Threat Management - Arista NG Firewall** · CWE-749 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136812) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136812.json) · [公告](https://www.arista.com/en/support/advisories-notices/security-advisory/25284-security-advisory-0237)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 Arista Edge Threat Management - Arista NG Firewall 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-136811

**VeloCloud Edge** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136811) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136811.json) · [公告](https://www.arista.com/en/support/advisories-notices/security-advisory/25283-security-advisory-0236)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 VeloCloud Edge 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-136809

**CloudVision Portal** · CWE-295 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136809) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136809.json) · [公告](https://www.arista.com/en/support/advisories-notices/security-advisory/25279-security-advisory-0232)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　信任与完整性。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　组件来源和完整性应有独立的验证记录。
- **维护建议**　核对 CloudVision Portal 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常更新包的来源、签名或摘要与发布方记录相符。

## CVE-2026-136807

**DANZ Monitoring Fabric** · CWE-918 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136807) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136807.json) · [公告](https://www.arista.com/en/support/advisories-notices/security-advisory/25282-security-advisory-0235)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　资源边界。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　文件和服务应有明确的允许访问范围。
- **维护建议**　核对 DANZ Monitoring Fabric 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　示例工作流使用的资源与审批清单一致。

## CVE-2026-136805

**DANZ Monitoring Fabric** · CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136805) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136805.json) · [公告](https://www.arista.com/en/support/advisories-notices/security-advisory/25281-security-advisory-0234)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　身份与操作确认。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　重要操作应保留身份及意愿确认。
- **维护建议**　核对 DANZ Monitoring Fabric 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常操作的身份记录与审批流程一致，取消操作不会改变状态。

## CVE-2026-136791

**ColdFusion 2025、ColdFusion 2023** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136791) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136791.json) · [公告](https://www.adobe.com/trust/security/products/coldfusion/apsb26-192.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-136790

**ColdFusion 2025、ColdFusion 2023** · CWE-20 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136790) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136790.json) · [公告](https://www.adobe.com/trust/security/products/coldfusion/apsb26-192.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　数据格式与类型。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据类型和格式应由清楚的接口契约定义。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准数据样例经过转换后，字段类型与约定一致。

## CVE-2026-136785

**ColdFusion 2025、ColdFusion 2023** · CWE-94 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136785) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136785.json) · [公告](https://www.adobe.com/trust/security/products/coldfusion/apsb26-192.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-136774

**DANZ Monitoring Fabric** · CWE-940 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136774) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136774.json) · [公告](https://www.arista.com/en/support/advisories-notices/security-advisory/25280-security-advisory-0233)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　身份与操作确认。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　重要操作应保留身份及意愿确认。
- **维护建议**　核对 DANZ Monitoring Fabric 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常操作的身份记录与审批流程一致，取消操作不会改变状态。

## CVE-2026-136773

**DANZ Monitoring Fabric** · CWE-99 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136773) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136773.json) · [公告](https://www.arista.com/en/support/advisories-notices/security-advisory/25280-security-advisory-0233)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　资源边界。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　文件和服务应有明确的允许访问范围。
- **维护建议**　核对 DANZ Monitoring Fabric 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　示例工作流使用的资源与审批清单一致。

## CVE-2026-136270

**glibc** · CWE-270、CWE-184 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-136270) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-136270.json) · [公告](https://sourceware.org/git/?p=glibc.git;a=blob_plain;f=advisories/GLIBC-SA-2026-0033;hb=HEAD)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　权限管理、数据格式与类型。
- **更新依据**　登记资料标注了补丁参考，实际安装状态需另行确认。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对操作系统维护方的回补说明，区分上游及发行版版本。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-135412

**OpenVPN** · CWE-407、CWE-1284 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-135412) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-135412.json) · [公告](https://community.openvpn.net/Security%20Announcements/CVE-2026-135412)

登记更新于 2026-12-14，核对于 2026-12-16。

- **原因分类**　资源使用、数据格式与类型。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　工作量应与业务需求和运行预算相符。
- **维护建议**　按安装渠道核对客户端或服务端的更新记录。
- **验收标准**　固定样本的运行时间与资源占用符合预设预算。

## CVE-2026-134021

**TastyIgniter** · CWE-345 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-134021) · [公告](https://github.com/tastyigniter/TastyIgniter/security/advisories/GHSA-whc7-2g23-hfwj)

登记更新于 2026-11-24，核对于 2026-12-15。

- **原因分类**　数据真实性校验不足。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　重要数据要有可核实的来源。
- **维护建议**　为数据接收流程规定完整性检查责任。
- **验收标准**　标准样例的来源和审批记录在导入后仍可追溯。

## CVE-2026-133518

**ServiceNow AI Platform** · CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-133518) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-133518.json) · [公告](https://support.servicenow.com/kb?id=kb_article_view&sysparm_article=KB3241765)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　关键功能缺少身份验证。
- **更新依据**　登记指向 KB3241765，列出 Yokohama Patch 13 Hot Fix 5a 等版本，需按分支核对。
- **设计原则**　关键功能应遵循统一的身份确认要求。
- **维护建议**　维护身份策略清单，按发行分支复核更新。
- **验收标准**　常规登录和操作记录能够对应到已确认的账户。

## CVE-2026-133324

**Mitel MiCollab** · CWE-636 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-133324) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-133324.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0012)

登记更新于 2026-12-03，核对于 2026-12-15。

- **原因分类**　出错时未能保持安全状态。
- **更新依据**　Mitel 在 MISA-2026-0012 中提供了 MiCollab 补丁说明。此编号属于此前的公告。
- **设计原则**　出现错误时应保留安全默认值。
- **维护建议**　为配置不可用的情况明确规定安全状态。
- **验收标准**　离线状态机测试确认异常处理保留原有权限边界。

## CVE-2026-133323

**Mitel MiCollab** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-133323) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-133323.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0012)

登记更新于 2026-12-03，核对于 2026-12-15。

- **原因分类**　系统操作与外部数据的边界处理不当。
- **更新依据**　Mitel 在 MISA-2026-0012 中提供了 MiCollab 补丁说明。此编号属于此前的公告。
- **设计原则**　业务数据应与系统操作分离。
- **维护建议**　将可用的维护动作限定在审核过的操作清单中。
- **验收标准**　维护流程产生的操作记录与预定任务清单一致。

## CVE-2026-133311

**Mitel MiCollab** · CWE-1390 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-133311) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-133311.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0012)

登记更新于 2026-12-03，核对于 2026-12-15。

- **原因分类**　身份验证强度不足。
- **更新依据**　Mitel 在 MISA-2026-0012 中提供了 MiCollab 补丁说明。此编号属于此前的公告。
- **设计原则**　身份确认策略需要明确且一致。
- **维护建议**　将组织的身份策略与配置基线一并归档。
- **验收标准**　服务升级后，已批准的正常登录流程仍符合策略。

## CVE-2026-133303

**Mitel MiCollab** · CWE-91 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-133303) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-133303.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0012)

登记更新于 2026-12-03，核对于 2026-12-15。

- **原因分类**　XML 结构和内容的边界处理不当。
- **更新依据**　Mitel 在 MISA-2026-0012 中提供了 MiCollab 补丁说明。此编号属于此前的公告。
- **设计原则**　结构化文档的内容与格式应分开处理。
- **维护建议**　使用标准序列化组件维护文档格式。
- **验收标准**　示例文档导入再导出后保留相同的字段结构。

## CVE-2026-133275

**Mitel MiCollab** · CWE-434 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-133275) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-133275.json) · [公告](https://www.mitel.com/support/security-advisories/mitel-product-security-advisory-misa-2026-0012)

登记更新于 2026-12-03，核对于 2026-12-15。

- **原因分类**　文件类型限制不足。
- **更新依据**　Mitel 在 MISA-2026-0012 中提供了 MiCollab 补丁说明。此编号属于此前的公告。
- **设计原则**　文件应按批准的用途和类型处理。
- **维护建议**　审批文件处理规则，并与产品更新一起复核。
- **验收标准**　产品更新后，受支持的示例文档仍可正常使用。

## CVE-2026-133164

**Fireware OS** · CWE-125、CWE-1284、CWE-191、CWE-680、CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-133164) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-133164.json) · [公告](https://psirt.watchguard.com/CVE-2026-133164)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界、数据格式与类型。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对 Fireware OS 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-133146

**Ping Identity PingAM** · CWE-184 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-133146) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-133146.json) · [公告](https://support.pingidentity.com/s/article/SECADV202609-Privilege-Escalation-through-Self-Service-Registration-in-PingAM-and-ForgeOps-Platform-deployments)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　注册输入的禁止项清单不完整。
- **更新依据**　公开登记按版本列出影响范围，并引用 SECADV202609。具体补丁需按公告核实。
- **设计原则**　业务字段应有明确的允许范围。
- **维护建议**　维护受支持的输入格式及字段清单。
- **验收标准**　标准表单与接口样例按约定处理。

## CVE-2026-132874

**AEM Forms JEE 6.5、AEM Forms 6.5 LTS JEE** · CWE-918 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132874) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132874.json) · [公告](https://www.adobe.com/trust/security/products/aem-forms/apsb26-106.html)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　资源边界。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　文件和服务应有明确的允许访问范围。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　示例工作流使用的资源与审批清单一致。

## CVE-2026-132869

**AEM Forms JEE 6.5、AEM Forms 6.5 LTS JEE** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132869) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132869.json) · [公告](https://www.adobe.com/trust/security/products/aem-forms/apsb26-106.html)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-132868

**AEM Forms JEE 6.5、AEM Forms 6.5 LTS JEE** · CWE-502 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132868) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132868.json) · [公告](https://www.adobe.com/trust/security/products/aem-forms/apsb26-106.html)

登记更新于 2026-12-12，核对于 2026-12-16。

- **原因分类**　数据格式与类型。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据类型和格式应由清楚的接口契约定义。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准数据样例经过转换后，字段类型与约定一致。

## CVE-2026-132192

**ADTRAN SmartOS** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132192) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132192.json) · [公告](https://kb.cert.org/vuls/id/368168)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　系统命令和配置数据未充分隔离。
- **更新依据**　CERT/CC 建议更新到 26.11.4.1，旧 SRG 系列无补丁。厂商对 SDG 另列 26.6.10.1，与登记的版本边界有差异，需按型号确认。
- **设计原则**　配置值不应改变管理操作的含义。
- **维护建议**　区分 SDG 和旧 SRG 系列，记录支持状态。
- **验收标准**　固件版本有分支依据，缺少支持的型号有后续计划。

## CVE-2026-132191

**ADTRAN SmartOS** · CWE-321、CWE-916、CWE-328 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132191) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132191.json) · [公告](https://kb.cert.org/vuls/id/690630)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　固件使用固定密钥，登记还列出散列相关分类。
- **更新依据**　CERT/CC 收录的 ADTRAN 声明表示不计划修复此项。
- **设计原则**　设备维护应有可持续的密钥管理安排。
- **维护建议**　保留厂商声明，复核固件来源与设备支持周期。
- **验收标准**　固件来源有凭证，未修复事项有明确的处置记录。

## CVE-2026-132190

**ADTRAN SmartOS** · CWE-22、CWE-552、CWE-200 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132190) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132190.json) · [公告](https://kb.cert.org/vuls/id/690630)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　文件路径与可见范围控制不足。
- **更新依据**　CERT/CC 收录的 ADTRAN 声明列出 SmartOS 12.2.2.1 为该项修复版本。具体型号需另核对。
- **设计原则**　文件访问应符合明确的授权范围。
- **维护建议**　按角色复核可见目录。
- **验收标准**　正常管理界面展示的目录与权限清单一致。

## CVE-2026-132189

**ADTRAN SmartOS** · CWE-78、CWE-269 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132189) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132189.json) · [公告](https://kb.cert.org/vuls/id/690630)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　管理功能的权限和命令边界不充分。
- **更新依据**　CERT/CC 收录的 ADTRAN 声明列出 SmartOS 11.2.5.1 为该项修复版本。具体型号需另核对。
- **设计原则**　管理操作应遵守最小权限原则。
- **维护建议**　维护管理角色和操作审批清单。
- **验收标准**　常规操作的执行角色与审批记录相符。

## CVE-2026-132188

**ADTRAN SmartOS** · CWE-1391、CWE-330 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132188) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132188.json) · [公告](https://kb.cert.org/vuls/id/690630)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　默认无线凭据的随机性不足。
- **更新依据**　CERT/CC 收录的 ADTRAN 声明列出 SmartOS 11.1 为该项修复版本。具体型号需另核对。
- **设计原则**　各设备应使用独立的安全初始配置。
- **维护建议**　按设备维护初始化和配置变更记录。
- **验收标准**　设备初始化记录完整，配置符合批准的策略。

## CVE-2026-132187

**ADTRAN SmartOS** · CWE-400、CWE-770 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132187) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132187.json) · [公告](https://kb.cert.org/vuls/id/690630)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　无线配置状态处理缺少资源约束。
- **更新依据**　CERT/CC 收录的 ADTRAN 声明列出 SmartOS 26.6.10.1 为该项修复版本。具体型号需另核对。
- **设计原则**　状态查询应有明确的资源预算。
- **维护建议**　记录配置服务的正常资源用量。
- **验收标准**　常规无线配置完成后资源用量回到基线。

## CVE-2026-132186

**ADTRAN SmartOS** · CWE-400、CWE-770 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132186) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132186.json) · [公告](https://kb.cert.org/vuls/id/690630)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　列表处理缺少资源用量约束。
- **更新依据**　CERT/CC 收录的 ADTRAN 声明列出 SmartOS 26.11.4.1 为该项修复版本。具体型号需另核对。
- **设计原则**　批量操作应有资源上限。
- **维护建议**　维护列表功能的容量基线。
- **验收标准**　常规列表操作的资源用量符合基线。

## CVE-2026-132184

**ADTRAN SmartOS** · CWE-22、CWE-200 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132184) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132184.json) · [公告](https://kb.cert.org/vuls/id/690630)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　文件读取范围受路径处理影响。
- **更新依据**　CERT/CC 收录的 ADTRAN 声明列出 SmartOS 12.6.1.1 为该项修复版本。具体型号需另核对。
- **设计原则**　可下载文件应有明确的目录边界。
- **维护建议**　记录允许导出的文件类型和目录。
- **验收标准**　正常导出的样本与批准清单一致。

## CVE-2026-132183

**ADTRAN SmartOS** · CWE-200、CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132183) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132183.json) · [公告](https://kb.cert.org/vuls/id/690630)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　状态信息展示缺少必要的身份核验。
- **更新依据**　CERT/CC 收录的 ADTRAN 声明列出 SmartOS 26.11.4.1 为该项修复版本。具体型号需另核对。
- **设计原则**　信息展示应遵守最小披露原则。
- **维护建议**　按管理角色复核可见字段。
- **验收标准**　示例角色的状态页只包含获批字段。

## CVE-2026-132179

**ADTRAN SmartOS** · CWE-434、CWE-73 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132179) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132179.json) · [公告](https://kb.cert.org/vuls/id/690630)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　文件类型和写入位置约束不足。
- **更新依据**　CERT/CC 收录的 ADTRAN 声明列出 SmartOS 12.6.1.1 为该项修复版本。具体型号需另核对。
- **设计原则**　保存文件时应限制类型和目的目录。
- **维护建议**　维护可接受文件类型与存储位置清单。
- **验收标准**　标准配置文件的格式和存放位置符合清单。

## CVE-2026-132152

**ADTRAN SmartOS** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-132152) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-132152.json) · [公告](https://kb.cert.org/vuls/id/690630)

登记更新于 2026-12-15，核对于 2026-12-22。

- **原因分类**　命令处理未充分隔离数据。
- **更新依据**　CERT/CC 收录的 ADTRAN 声明列出 SmartOS 26.6.10.1 为该项修复版本。具体型号需另核对。
- **设计原则**　配置值应仅作为数据处理。
- **维护建议**　对照批准的配置项核对固件版本。
- **验收标准**　日常配置变更仅影响预定设置。

## CVE-2026-131530

**Cisco Secure Email** · CWE-95 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-131530) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-131530.json) · [公告](https://sec.cloudapps.cisco.com/security/center/content/CiscoSecurityAdvisory/cisco-sa-esa-code-inj-8zUTerfW)

登记更新于 2026-12-10，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Cisco 已发布软件更新，适用范围以产品公告为准。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 Cisco Secure Email 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-131529

**Cisco Secure Firewall ASA / FTD** · CWE-187 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-131529) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-131529.json) · [公告](https://sec.cloudapps.cisco.com/security/center/content/CiscoSecurityAdvisory/cisco-sa-asaftd-authbypass-h79qD82x)

登记更新于 2026-12-16，核对于 2026-12-17。

- **原因分类**　字符串比较规则不完整。
- **更新依据**　Cisco 将此项列在同批四项问题的修复公告中。
- **设计原则**　标识符应按规定的完整格式处理。
- **维护建议**　统一配置规范与界面中的标识符格式。
- **验收标准**　标准配置样例导入、导出后仍保留完整标识。

## CVE-2026-131527

**Cisco Secure Firewall ASA / FTD** · CWE-1294 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-131527) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-131527.json) · [公告](https://sec.cloudapps.cisco.com/security/center/content/CiscoSecurityAdvisory/cisco-sa-asaftd-authbypass-h79qD82x)

登记更新于 2026-12-16，核对于 2026-12-17。

- **原因分类**　安全标识符管理。
- **更新依据**　Cisco 将此项列在同批四项问题的修复公告中。
- **设计原则**　每个身份标识需有可追溯的归属。
- **维护建议**　将升级后的身份配置与审核记录对照。
- **验收标准**　例行登录记录中的身份归属与样例账户一致。

## CVE-2026-131526

**Cisco Secure Firewall ASA / FTD** · CWE-1294 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-131526) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-131526.json) · [公告](https://sec.cloudapps.cisco.com/security/center/content/CiscoSecurityAdvisory/cisco-sa-asaftd-authbypass-h79qD82x)

登记更新于 2026-12-16，核对于 2026-12-17。

- **原因分类**　安全标识符管理。
- **更新依据**　Cisco 将此项列在同批四项问题的修复公告中。
- **设计原则**　身份标识应有明确的生命周期。
- **维护建议**　核对配置迁移清单中的身份策略。
- **验收标准**　维护前后合成账户的身份和角色对应关系保持一致。

## CVE-2026-131525

**Cisco Secure Firewall ASA / FTD** · CWE-1259 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-131525) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-131525.json) · [公告](https://sec.cloudapps.cisco.com/security/center/content/CiscoSecurityAdvisory/cisco-sa-asaftd-authbypass-h79qD82x)

登记更新于 2026-12-16，核对于 2026-12-17。

- **原因分类**　身份令牌分配约束不足。
- **更新依据**　Cisco 将此项列在同批四项问题的修复公告中。
- **设计原则**　身份信息应与已完成的认证结果一致。
- **维护建议**　维护时保留身份策略与版本基线。
- **验收标准**　标准登录流程的状态与审计结果一致。

## CVE-2026-131524

**Cisco Secure Firewall ASA / FTD** · CWE-122 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-131524) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-131524.json) · [公告](https://sec.cloudapps.cisco.com/security/center/content/CiscoSecurityAdvisory/cisco-sa-asaftd-vpn-rce-r4rHZ4QV)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　内存容量管理。
- **更新依据**　Cisco 已发布适用软件更新，公告列出对应版本。
- **设计原则**　同产品的不同安全公告应分别跟踪。
- **维护建议**　按产品分支记录本次维护依据与升级凭证。
- **验收标准**　设备软件版本与适用分支的维护要求一致，常规连接状态正常。

## CVE-2026-130526

**ColdFusion 2025、ColdFusion 2023** · CWE-611 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-130526) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-130526.json) · [公告](https://www.adobe.com/trust/security/products/coldfusion/apsb26-192.html)

登记更新于 2026-12-14，核对于 2026-12-16。

- **原因分类**　数据格式与类型。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　数据类型和格式应由清楚的接口契约定义。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　标准数据样例经过转换后，字段类型与约定一致。

## CVE-2026-130389

**Grafana Explore 的 Node Graph 视图** · CWE-79、CWE-20、CWE-116 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-130389) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-130389.json) · [公告](https://grafana.com/security/security-advisories/cve-2026-130389)

登记更新于 2026-12-22，核对于 2026-12-24。

- **原因分类**　图标输入的校验与输出编码不足。
- **更新依据**　Grafana 发行记录列出 12.4.18、13.0.16、13.1.13、13.2.9、13.3.4 和 13.4.1 的修正。
- **设计原则**　展示数据与页面结构应分开处理。
- **维护建议**　维护图标资源清单，核对视图的显示规则。
- **验收标准**　示例图表正常显示，节点图标与批准的资源清单相符。

## CVE-2026-130388

**Grafana 仪表盘权限继承** · CWE-863、CWE-269 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-130388) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-130388.json) · [公告](https://grafana.com/security/security-advisories/cve-2026-130388)

登记更新于 2026-12-23，核对于 2026-12-24。

- **原因分类**　仪表盘位置变化时的权限继承判断不当。
- **更新依据**　Grafana 发行记录列出 12.4.18、13.0.16、13.1.13、13.2.9、13.3.4 和 13.4.1 的修正。
- **设计原则**　内容位置变化应保留既定的管理权限边界。
- **维护建议**　为文件夹迁移保留角色清单与变更审批记录。
- **验收标准**　迁移后的仪表盘权限与获批的角色矩阵一致。

## CVE-2026-129922

**ServiceNow AI Platform** · CWE-79 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-129922) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-129922.json) · [公告](https://support.servicenow.com/kb?id=kb_article_view&sysparm_article=KB3241765)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　页面内容与显示上下文隔离不充分。
- **更新依据**　登记指向 KB3241765，列出 Australia Patch 5a 等维护版本，需按分支核对。
- **设计原则**　展示文本应和页面结构分开处理。
- **维护建议**　核对模板与默认输出编码配置。
- **验收标准**　标准页面按预期显示多语言文本和标点。

## CVE-2026-129289

**PHP-FPM 请求处理** · CWE-444、CWE-670 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-129289) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-129289.json) · [公告](https://github.com/php/php-src/security/advisories/GHSA-qc49-hpvq-g2w6)

登记更新于 2026-11-22，核对于 2026-12-18。

- **原因分类**　请求边界解释与流程控制不一致。
- **更新依据**　PHP 登记列出的历史修复版本为 8.2.36、8.3.37、8.4.28 和 8.5.13。
- **设计原则**　前端服务器和后端应对请求边界有相同理解。
- **维护建议**　联合维护 Web 服务器与 PHP-FPM 配置和版本清单。
- **验收标准**　正常业务请求与处理记录逐项对应，服务状态稳定。

## CVE-2026-129189

**Fireware OS** · CWE-415、CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-129189) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-129189.json) · [公告](https://psirt.watchguard.com/CVE-2026-129189)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对 Fireware OS 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-129184

**Fireware OS** · CWE-253、CWE-287、CWE-347 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-129184) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-129184.json) · [公告](https://psirt.watchguard.com/CVE-2026-129184)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　身份与操作确认、信任与完整性、错误处理。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　重要操作应保留身份及意愿确认。
- **维护建议**　核对 Fireware OS 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常操作的身份记录与审批流程一致，取消操作不会改变状态。

## CVE-2026-129183

**Fireware OS** · CWE-121、CWE-20、CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-129183) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-129183.json) · [公告](https://psirt.watchguard.com/CVE-2026-129183)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界、数据格式与类型。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对 Fireware OS 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-129112

**WatchGuard System Manager** · CWE-269、CWE-306、CWE-74 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-129112) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-129112.json) · [公告](https://psirt.watchguard.com/CVE-2026-129112)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　结构与数据分离、权限管理、身份与操作确认。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 WatchGuard System Manager 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-129093

**WatchGuard System Manager** · CWE-287、CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-129093) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-129093.json) · [公告](https://psirt.watchguard.com/CVE-2026-129093)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　身份与操作确认。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　重要操作应保留身份及意愿确认。
- **维护建议**　核对 WatchGuard System Manager 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常操作的身份记录与审批流程一致，取消操作不会改变状态。

## CVE-2026-128988

**PHP 的多字节字符转义** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-128988) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-128988.json) · [公告](https://github.com/php/php-src/security/advisories/GHSA-8w5p-3fr7-83xp)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　字符处理未能可靠区分数据和命令。
- **更新依据**　PHP 变更记录列出 8.2.37、8.3.38、8.4.29、8.5.14 和 8.6.1 的修正。
- **设计原则**　文本编码与参数边界应明确。
- **维护建议**　统一字符编码策略，优先使用结构化的参数接口。
- **验收标准**　标准多语言任务按预期完成，字符内容保持一致。

## CVE-2026-128955

**Dell System Update** · CWE-121 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-128955) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-128955.json) · [公告](https://www.dell.com/support/kbdoc/en-us/000543474/dsa-2026-553-security-update-for-dell-system-update-dsu-vulnerabilities)

登记更新于 2026-12-24，核对于 2026-12-25。

- **原因分类**　栈缓冲区的边界处理不足。
- **更新依据**　Dell 公告 DSA-2026-553 列出 2.3.0.2 或更高版本，适用于 Dell System Update。
- **设计原则**　写入长度应受可用空间限制。
- **维护建议**　核对维护工具及其分发包的版本。
- **验收标准**　标准维护作业正常完成，工具和分发包的版本均有更新记录。

## CVE-2026-128953

**Dell System Update** · CWE-22 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-128953) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-128953.json) · [公告](https://www.dell.com/support/kbdoc/en-us/000543474/dsa-2026-553-security-update-for-dell-system-update-dsu-vulnerabilities)

登记更新于 2026-12-24，核对于 2026-12-25。

- **原因分类**　文件路径的范围限制不足。
- **更新依据**　Dell 公告 DSA-2026-553 列出 2.3.0.2 或更高版本，适用于 Dell System Update。
- **设计原则**　文件操作应限制在批准的目录内。
- **维护建议**　按发行渠道记录更新工具版本和工作目录。
- **验收标准**　常规维护生成的文件均保存在指定目录，运行版本与维护单一致。

## CVE-2026-127508

**Oracle Database Server 的 XML Database 组件** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-127508) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-127508.json) · [公告](https://www.oracle.com/security-alerts/cspudec2026.html)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　未确认，见登记分类。
- **更新依据**　Oracle 12 月公告和 Amazon RDS for Oracle 公告均列出此编号。登记列出的受影响版本为 23.4.0 至 23.26.4。
- **设计原则**　组件维护范围应与实际数据库发行版一致。
- **维护建议**　区分托管服务与自管数据库的更新记录。
- **验收标准**　维护清单中的版本与实际实例一致，常规 XML 查询结果符合基线。

## CVE-2026-127507

**Oracle Database Server** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-127507) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-127507.json) · [公告](https://www.oracle.com/security-alerts/cspudec2026.html)

登记更新于 2026-12-16，核对于 2026-12-17。

- **原因分类**　未确认，见登记分类。
- **更新依据**　Oracle 2026 年 12 月安全更新列出该编号。
- **设计原则**　数据库版本和已应用的维护包需要分别登记。
- **维护建议**　按产品发行线核对维护包及安装记录。
- **验收标准**　数据库更新清单与批准的维护计划一致，例行业务查询结果正常。

## CVE-2026-127506

**Oracle Text** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-127506) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-127506.json) · [公告](https://www.oracle.com/security-alerts/cspudec2026.html)

登记更新于 2026-12-15，核对于 2026-12-17。

- **原因分类**　未确认，见登记分类。
- **更新依据**　Oracle 的 12 月公告将其单列为 Oracle Text 的更新项。
- **设计原则**　同批发布的更新可能对应不同组件。
- **维护建议**　分别记录数据库服务器与文本组件的维护状态。
- **验收标准**　正常的示例文本检索结果与升级前的预期一致。

## CVE-2026-127227

**Red Hat build of Keycloak** · CWE-841 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-127227) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-127227.json) · [公告](https://access.redhat.com/security/cve/CVE-2026-127227)

登记更新于 2026-12-21，核对于 2026-12-22。

- **原因分类**　身份代理登录流程的状态转换约束不足。
- **更新依据**　Red Hat 登记列出多份发行版勘误，应按实际版本核对适用的维护包。
- **设计原则**　身份确认流程应有明确且唯一的完成状态。
- **维护建议**　将身份代理配置和发行版维护记录一并审核。
- **验收标准**　正常登录记录包含完整的批准步骤和唯一的完成记录。

## CVE-2026-127226

**Govee Home 云端账户恢复服务** · CWE-307、CWE-640 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-127226) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-127226.json) · [公告](https://www.vulncheck.com/advisories/govee-home-cloud-api-missing-rate-limiting-on-password-reset-code-verification-allows-account-takeover)

登记更新于 2026-12-17，核对于 2026-12-25。

- **原因分类**　账户恢复流程的频率限制不足。
- **更新依据**　登记将 2026 年 11 月 16 日之前的云服务列入影响范围。具体部署记录未公开核实。
- **设计原则**　账户恢复流程应有明确的频率和审批规则。
- **维护建议**　维护账户恢复服务的限制策略和变更记录。
- **验收标准**　服务配置与批准的恢复策略一致，日常恢复流程有完整的审计记录。

## CVE-2026-127225

**Govee Home Android 应用及相关云服务** · CWE-321、CWE-798 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-127225) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-127225.json) · [公告](https://www.vulncheck.com/advisories/govee-home-android-app-through-7.6.21-hard-coded-jwt-secret-account-takeover)

登记更新于 2026-12-17，核对于 2026-12-25。

- **原因分类**　应用中存在固定凭据。
- **更新依据**　登记列出截至 7.6.21 的 Android 应用。厂商公告目录未能确认具体修复版本。
- **设计原则**　应用分发包与服务凭据应分开管理。
- **维护建议**　分别保留客户端发布单和云服务配置审核记录。
- **验收标准**　发行审核记录包含应用版本和凭据管理检查结果。

## CVE-2026-127033

**AEM Forms JEE 6.5、AEM Forms 6.5 LTS JEE** · CWE-352 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-127033) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-127033.json) · [公告](https://www.adobe.com/trust/security/products/aem-forms/apsb26-106.html)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　身份与操作确认。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　重要操作应保留身份及意愿确认。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　正常操作的身份记录与审批流程一致，取消操作不会改变状态。

## CVE-2026-126983

**Samba 与相关 Red Hat 发行版（新闻另述 Windows SMB）** · CWE-323 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-126983) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-126983.json) · [公告](https://www.samba.org/samba/security/CVE-2026-126983.html)

登记更新于 2026-12-24，核对于 2026-12-25。

- **原因分类**　公开登记将问题归入 SMB 签名状态管理。
- **更新依据**　Samba 公告列出 4.23.14、4.24.10 和 4.25.3。Windows 的适用更新须另查微软公告，尚未核实其修复版本。
- **设计原则**　不同软件实现应各自维护版本与安全策略。
- **维护建议**　按平台分开记录厂商公告、维护分支和更新凭证。
- **验收标准**　各平台的运行版本与对应厂商维护单一致，文件共享策略有独立审批记录。

## CVE-2026-126765

**glibc** · CWE-415 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-126765) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-126765.json) · [公告](https://sourceware.org/git/?p=glibc.git;a=blob_plain;f=advisories/GLIBC-SA-2026-0032)

登记更新于 2026-11-19，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　登记资料标注了补丁参考，实际安装状态需另行确认。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对操作系统维护方的回补说明，区分上游及发行版版本。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-126533

**kube-controller-manager、client-go** · CWE-918 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-126533) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-126533.json) · [公告](https://groups.google.com/g/kubernetes-security-announce/c/i2_GDfSIzrw)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　资源边界。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　文件和服务应有明确的允许访问范围。
- **维护建议**　区分集群组件与应用依赖，分别保存维护凭证。
- **验收标准**　示例工作流使用的资源与审批清单一致。

## CVE-2026-126344

**Hono Node.js adapter** · CWE-1385 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-126344) · [公告](https://github.com/honojs/node-server/security/advisories/GHSA-7v5p-43qr-wch5)

登记更新于 2026-11-13，核对于 2026-12-15。

- **原因分类**　实时连接的来源校验不足。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　实时连接应遵守应用的来源策略。
- **维护建议**　明确记录受信任的应用来源。
- **验收标准**　正常实时连接的配置快照与审批记录一致。

## CVE-2026-126210

**Hono Node.js adapter** · CWE-436 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-126210) · [公告](https://github.com/honojs/node-server/security/advisories/GHSA-jpvv-r467-5p4w)

登记更新于 2026-11-13，核对于 2026-12-15。

- **原因分类**　不同组件对数据的解释存在差异。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　各组件对同一消息的理解应一致。
- **维护建议**　在接口文档中统一约定消息格式。
- **验收标准**　标准样例在各层解析出的字段与同一份预期结果一致。

## CVE-2026-126127

**IT Service Management、Ivanti IT Service Management (On-Prem)** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-126127) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-126127.json) · [公告](https://hub.ivanti.com/s/article/Security-Advisory-Ivanti-ITSM-Multiple-CVEs)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 IT Service Management、Ivanti IT Service Management (On-Prem) 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-126126

**IT Service Management、Ivanti IT Service Management (On-Prem)** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-126126) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-126126.json) · [公告](https://hub.ivanti.com/s/article/Security-Advisory-Ivanti-ITSM-Multiple-CVEs)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 IT Service Management、Ivanti IT Service Management (On-Prem) 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-126125

**IT Service Management、Ivanti IT Service Management (On-Prem)** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-126125) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-126125.json) · [公告](https://hub.ivanti.com/s/article/Security-Advisory-Ivanti-ITSM-Multiple-CVEs)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 IT Service Management、Ivanti IT Service Management (On-Prem) 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-126124

**IT Service Management、Ivanti IT Service Management (On-Prem)** · CWE-502 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-126124) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-126124.json) · [公告](https://hub.ivanti.com/s/article/Security-Advisory-Ivanti-ITSM-Multiple-CVEs)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　数据格式与类型。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据类型和格式应由清楚的接口契约定义。
- **维护建议**　核对 IT Service Management、Ivanti IT Service Management (On-Prem) 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准数据样例经过转换后，字段类型与约定一致。

## CVE-2026-125812

**WordPress 的 WP Rocket 插件** · CWE-22 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-125812) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-125812.json) · [公告](https://wp-rocket.me/changelog/)

登记更新于 2026-11-27，核对于 2026-12-24。

- **原因分类**　缓存文件的路径约束不足。
- **更新依据**　WP Rocket 的 3.24.2 更新记录列出缓存文件校验修正。
- **设计原则**　缓存文件应限制在受管理的存储范围内。
- **维护建议**　按插件版本核对缓存目录和维护记录。
- **验收标准**　常规页面缓存文件位于批准目录，页面资源加载正常。

## CVE-2026-125615

**Movable Type 安装向导与 PowerCMS** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-125615) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-125615.json) · [公告](https://movabletype.org/news/2026/12/mt-932-released.html)

登记更新于 2026-12-24，核对于 2026-12-25。

- **原因分类**　安装配置与系统操作之间缺少隔离。
- **更新依据**　Movable Type 发布了 9.3.2、9.0.12 和 8.8.8。PowerCMS 的更新版本需核对其独立公告。
- **设计原则**　安装配置只应表达产品支持的设置。
- **维护建议**　按产品分别维护安装包清单和配置审批记录。
- **验收标准**　各产品的安装包与对应公告相符，标准安装流程只应用批准的配置。

## CVE-2026-125350

**Google Chrome 的 XML 组件** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-125350) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-125350.json) · [公告](https://chromereleases.googleblog.com/2026/11/stable-channel-update-for-desktop_018223192.html)

登记更新于 2026-11-11，核对于 2026-12-22。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Google 登记列出早于 157.0.8103.50 的 Chrome。周报列在 Apple 项下，无法据此确认 Apple 产品的适用性。
- **设计原则**　对象释放后不应再被访问。
- **维护建议**　按浏览器和操作系统分别核对厂商公告。
- **验收标准**　浏览器版本记录与更新公告一致，示例 XML 文档可正常显示。

## CVE-2026-124275

**kube-apiserver、client-go** · CWE-362 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-124275) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-124275.json) · [公告](https://groups.google.com/g/kubernetes-security-announce/c/h0JlheCtCpk)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　并发一致性。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　同一业务状态的变更应保持一致。
- **维护建议**　区分集群组件与应用依赖，分别保存维护凭证。
- **验收标准**　标准并发单元测试的最终状态与预期一致。

## CVE-2026-124024

**glibc** · CWE-126 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-124024) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-124024.json) · [公告](https://sourceware.org/git/?p=glibc.git;a=blob_plain;f=advisories/GLIBC-SA-2026-00231)

登记更新于 2026-12-03，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对操作系统维护方的回补说明，区分上游及发行版版本。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-123903

**VMware vCenter Server** · CWE-287 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123903) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-123903.json) · [公告](https://support.broadcom.com/web/ecx/support-content-notification/-/external/content/SecurityAdvisories/0/39626)

登记更新于 2026-12-16，核对于 2026-12-17。

- **原因分类**　身份验证不充分。
- **更新依据**　Broadcom 提供了各产品系列的修复版本对应表。
- **设计原则**　维护时应保持目录中的身份归属清晰。
- **维护建议**　按产品清单核对更新与目录服务的维护记录。
- **验收标准**　例行登录和角色映射与审批记录一致。

## CVE-2026-123897

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123897) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-123897.json) · 待核对（2026-12-22）

Spring Framework 的厂商公告已列出该编号。CVE 服务与官方列表均返回 404，待登记公开后再核对组件范围和原因分类。

## CVE-2026-123890

**VMware vCenter** · CWE-288 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123890) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-123890.json) · [公告](https://support.broadcom.com/web/ecx/support-content-notification/-/external/content/SecurityAdvisories/0/39495)

登记更新于 2026-11-21，核对于 2026-12-17。

- **原因分类**　不同身份验证流程的约束不一致。
- **更新依据**　Broadcom 的 VMSA-2026-0009 单独提供此项的更新依据。
- **设计原则**　同一身份应在不同服务中遵循统一策略。
- **维护建议**　按照原始公告保留历史维护凭证。
- **验收标准**　历次公告编号和版本在维护记录中可以独立追溯。

## CVE-2026-123886

**Spring Data Elasticsearch** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123886) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-123886.json) · [公告](https://spring.io/security/cve-2026-123886)

登记更新于 2026-11-24，核对于 2026-12-22。

- **原因分类**　字符串查询中的参数与表达式未充分隔离。
- **更新依据**　Spring 公告列出开源修复版本 6.1.3 和 6.0.9，其他分支另核对。
- **设计原则**　查询模板与参数值应分开处理。
- **维护建议**　核对数据访问组件的直接和间接依赖版本。
- **验收标准**　样例查询按预期返回结果，含标点的参数保留原义。

## CVE-2026-123883

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123883) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-123883.json) · 待核对（2026-12-22）

Spring Cloud Commons 的厂商公告已列出该编号。CVE 服务与官方列表均返回 404，待登记公开后再核对组件范围和原因分类。

## CVE-2026-123882

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123882) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-123882.json) · 待核对（2026-12-22）

Spring Integration 的厂商公告已列出该编号。CVE 服务与官方列表均返回 404，待登记公开后再核对组件范围和原因分类。

## CVE-2026-123457

**DCS for Windows** · CWE-829 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123457) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-123457.json) · [公告](https://fortra.com/security/advisories/product-security/fi-2026-037)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　信任与完整性。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　组件来源和完整性应有独立的验证记录。
- **维护建议**　核对 DCS for Windows 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常更新包的来源、签名或摘要与发布方记录相符。

## CVE-2026-123456

**DCS for Windows** · CWE-201 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123456) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-123456.json) · [公告](https://fortra.com/security/advisories/product-security/fi-2026-036)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　最小披露。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　仅保留正常业务需要的信息。
- **维护建议**　核对 DCS for Windows 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　合成样例的输出及日志只含审核通过的字段。

## CVE-2026-123454

**DCS for Windows** · CWE-201 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123454) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-123454.json) · [公告](https://fortra.com/security/advisories/product-security/fi-2026-035)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　最小披露。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　仅保留正常业务需要的信息。
- **维护建议**　核对 DCS for Windows 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　合成样例的输出及日志只含审核通过的字段。

## CVE-2026-123452

**DCS for Windows** · CWE-367 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123452) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-123452.json) · [公告](https://fortra.com/security/advisories/product-security/fi-2026-033)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　并发一致性。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　同一业务状态的变更应保持一致。
- **维护建议**　核对 DCS for Windows 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准并发单元测试的最终状态与预期一致。

## CVE-2026-123451

**DCS for Windows** · CWE-266 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123451) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-123451.json) · [公告](https://fortra.com/security/advisories/product-security/fi-2026-032)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 DCS for Windows 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-123422

**DCS for Windows** · CWE-347 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-123422) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-123422.json) · [公告](https://fortra.com/security/advisories/product-security/fi-2026-026)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　信任与完整性。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　组件来源和完整性应有独立的验证记录。
- **维护建议**　核对 DCS for Windows 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常更新包的来源、签名或摘要与发布方记录相符。

## CVE-2026-122376

**AEM Forms JEE 6.5、AEM Forms 6.5 LTS JEE** · CWE-352 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-122376) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-122376.json) · [公告](https://www.adobe.com/trust/security/products/aem-forms/apsb26-106.html)

登记更新于 2026-12-12，核对于 2026-12-16。

- **原因分类**　身份与操作确认。
- **更新依据**　Adobe 已发布对应产品的安全更新，需按产品名称和发行渠道核对。
- **设计原则**　重要操作应保留身份及意愿确认。
- **维护建议**　按产品和订阅渠道核对公告适用范围。
- **验收标准**　正常操作的身份记录与审批流程一致，取消操作不会改变状态。

## CVE-2026-121827

**ManageEngine Applications Manager** · CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-121827) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-121827.json) · [公告](https://www.manageengine.com/products/applications_manager/security-updates/security-updates-cve-2026-121827.html)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　身份与操作确认。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　重要操作应保留身份及意愿确认。
- **维护建议**　核对 ManageEngine Applications Manager 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常操作的身份记录与审批流程一致，取消操作不会改变状态。

## CVE-2026-121758

**glibc** · CWE-126 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-121758) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-121758.json) · [公告](https://sourceware.org/git/?p=glibc.git;a=blob_plain;f=advisories/GLIBC-SA-2026-00230)

登记更新于 2026-11-24，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对操作系统维护方的回补说明，区分上游及发行版版本。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-120506

**orjson** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-120506) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-120506.json) · [公告](https://kb.cert.org/vuls/id/691395)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　未确认，见登记分类。
- **更新依据**　CERT/CC 建议持续跟进上游发布，具体修复状态待核实。
- **设计原则**　更新记录应能追溯到具体组件与发布渠道。
- **维护建议**　核对 orjson 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　更新前后分别保存版本凭证，常用功能的验收结果符合维护基线。

## CVE-2026-120505

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-120505) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-120505.json) · 待核对（2026-12-16）

CERT/CC 公告 VU#691395 和周报列出了该编号。CVE 服务和官方列表均返回 404，暂不推断登记或修复状态。

## CVE-2026-120172

**SAP HANA (network protocol handler)** · CWE-94 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-120172) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-120172.json) · [公告](https://me.sap.com/notes/3804938)

登记更新于 2026-12-10，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 SAP 安全说明编号和实际安装的组件清单。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-120171

**SAP Commerce Cloud (yForms)** · CWE-494 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-120171) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-120171.json) · [公告](https://me.sap.com/notes/3847861)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　信任与完整性。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　组件来源和完整性应有独立的验证记录。
- **维护建议**　核对 SAP 安全说明编号和实际安装的组件清单。
- **验收标准**　正常更新包的来源、签名或摘要与发布方记录相符。

## CVE-2026-120166

**SAP Cloud SDK for JavaScript OpenAPI Generator** · CWE-94 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-120166) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-120166.json) · [公告](https://github.com/SAP/cloud-sdk-js/security/advisories/GHSA-8h93-fq5g-cghx)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　维护方在项目安全公告中列出了修复版本，按实际使用的发行分支核对。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 SAP 安全说明编号和实际安装的组件清单。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-120164

**SAP Kyma API Gateway** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-120164) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-120164.json) · [公告](https://github.com/kyma-project/api-gateway/security/advisories/GHSA-5gqh-vj87-4rjh)

登记更新于 2026-12-14，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　维护方在项目安全公告中列出了修复版本，按实际使用的发行分支核对。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 SAP 安全说明编号和实际安装的组件清单。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-120161

**SAP Web Dispatcher (SAP Extended Passport (EPP) Processing)** · CWE-120 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-120161) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-120161.json) · [公告](https://me.sap.com/notes/3808549)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对 SAP 安全说明编号和实际安装的组件清单。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-120017

**SAP NetWeaver AS ABAP 与 ABAP Platform** · CWE-347 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-120017) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-120017.json) · [公告](https://support.sap.com/en/my-support/knowledge-base/security-notes-news/november-2026.html)

登记更新于 2026-12-16，核对于 2026-12-17。

- **原因分类**　身份信息的数字签名校验不足。
- **更新依据**　SAP 在 2026 年 11 月的安全补丁公告中列出了说明 3849308。
- **设计原则**　身份服务应使用已批准的信任配置。
- **维护建议**　核对 SAP 组件的更新记录及信任配置变更审批。
- **验收标准**　正常单点登录流程与既定角色分配规则一致。

## CVE-2026-115819

**glibc** · CWE-193 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-115819) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-115819.json) · [公告](https://sourceware.org/git/?p=glibc.git;a=blob_plain;f=advisories/GLIBC-SA-2026-0027)

登记更新于 2026-11-17，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对操作系统维护方的回补说明，区分上游及发行版版本。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-115560

**PHP 会话序列化组件** · CWE-20、CWE-502 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-115560) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-115560.json) · [公告](https://github.com/php/php-src/security/advisories/GHSA-658j-r8rw-q6mx)

登记更新于 2026-11-22，核对于 2026-12-18。

- **原因分类**　输入校验与反序列化格式处理不一致。
- **更新依据**　PHP 登记列出的历史修复版本为 8.2.36、8.3.37、8.4.28 和 8.5.13。
- **设计原则**　会话的写入与读取应遵循相同的数据契约。
- **维护建议**　变更序列化格式时记录迁移计划和兼容性要求。
- **验收标准**　常规会话能按配置保存和恢复，旧格式按迁移规则处理。

## CVE-2026-114015

**Apple 平台的 BoringSSL** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-114015) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-114015.json) · [公告](https://support.apple.com/en-us/150281)

登记更新于 2026-12-22，核对于 2026-12-23。

- **原因分类**　证书有效性检查不充分。
- **更新依据**　Apple 改进了证书验证。登记列出的版本包括 iOS 和 iPadOS 18.7.13、27.3.1 及 Safari 27.3.1，其他产品另有版本记录。
- **设计原则**　连接身份应由完整的证书验证流程确认。
- **维护建议**　按系统分支和应用版本记录更新，保留证书信任策略的审批依据。
- **验收标准**　各平台的维护记录与适用版本相符，常规连接的证书状态符合批准的信任策略。

## CVE-2026-111189

**orjson** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-111189) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-111189.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-111189)

登记更新于 2026-12-14，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对依赖锁文件中的 orjson 发行记录，等待维护方给出明确修复说明。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-111186

**orjson** · CWE-122 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-111186) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-111186.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-111186)

登记更新于 2026-12-14，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对依赖锁文件中的 orjson 发行记录，等待维护方给出明确修复说明。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-111182

**orjson** · CWE-1025、CWE-328 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-111182) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-111182.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-111182)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　信任与完整性、数据格式与类型。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　组件来源和完整性应有独立的验证记录。
- **维护建议**　核对依赖锁文件中的 orjson 发行记录，等待维护方给出明确修复说明。
- **验收标准**　正常更新包的来源、签名或摘要与发布方记录相符。

## CVE-2026-111006

**Grafana 预安装插件配置** · CWE-201、CWE-200 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-111006) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-111006.json) · [公告](https://grafana.com/security/security-advisories/cve-2026-111006)

登记更新于 2026-12-09，核对于 2026-12-24。

- **原因分类**　插件地址中的敏感信息被包含在对外展示的数据中。
- **更新依据**　Grafana 公告按分支列出修复版本，包括 13.3.3、13.2.8 和 13.1.12。
- **设计原则**　面向用户的配置摘要只应包含批准公开的字段。
- **维护建议**　将插件来源和敏感配置分开管理。
- **验收标准**　示例配置摘要的字段和内容均符合公开清单。

## CVE-2026-109795

**S4CRM** · CWE-94 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-109795) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-109795.json) · [公告](https://me.sap.com/notes/3834842)

登记更新于 2026-11-11，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 SAP 安全说明编号和实际安装的组件清单。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-109481

**ASP.NET Core** · CWE-352 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-109481) · [公告](https://msrc.microsoft.com/update-guide/vulnerability/CVE-2026-109481)

登记更新于 2026-12-11，核对于 2026-12-15。

- **原因分类**　请求与用户实际意愿的关联检查不足。
- **更新依据**　微软登记列出了补丁入口，按产品和系统版本核对适用更新。
- **设计原则**　重要状态变更应能追溯到使用者的明确操作。
- **维护建议**　优先保留框架的表单保护默认设置。
- **验收标准**　正常提交、取消和返回操作符合界面说明。

## CVE-2026-108145

**Veeam Backup & Replication** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-108145) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-108145.json) · [公告](https://www.veeam.com/kb4948)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　Veeam 的 KB4948 列出 Backup & Replication 的安全修复，请核对实际发行分支。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 Veeam Backup & Replication 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-108144

**Veeam Backup & Replication** · CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-108144) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-108144.json) · [公告](https://www.veeam.com/kb4948)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　身份与操作确认。
- **更新依据**　Veeam 的 KB4948 列出 Backup & Replication 的安全修复，请核对实际发行分支。
- **设计原则**　重要操作应保留身份及意愿确认。
- **维护建议**　核对 Veeam Backup & Replication 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常操作的身份记录与审批流程一致，取消操作不会改变状态。

## CVE-2026-108142

**Veeam Backup & Replication** · CWE-636 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-108142) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-108142.json) · [公告](https://www.veeam.com/kb4948)

登记更新于 2026-11-04，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　Veeam 的 KB4948 列出 Backup & Replication 的安全修复，请核对实际发行分支。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 Veeam Backup & Replication 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-107846

**bitcoinjs-lib** · CWE-354 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-107846) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-107846.json) · [公告](https://github.com/bitcoinjs/bitcoinjs-lib/security/advisories/GHSA-8vv3-6qpc-gpw6)

登记更新于 2026-11-09，核对于 2026-12-16。

- **原因分类**　信任与完整性。
- **更新依据**　维护方在项目安全公告中列出了修复版本，按实际使用的发行分支核对。
- **设计原则**　组件来源和完整性应有独立的验证记录。
- **维护建议**　核对 bitcoinjs-lib 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常更新包的来源、签名或摘要与发布方记录相符。

## CVE-2026-107509

**Grafana SQL Expressions 的内存分配** · CWE-789、CWE-1284、CWE-400 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-107509) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-107509.json) · [公告](https://grafana.com/security/security-advisories/cve-2026-107509)

登记更新于 2026-11-17，核对于 2026-12-24。

- **原因分类**　资源分配缺少合理的容量限制。
- **更新依据**　Grafana 11 月公告列出 13.1.10、13.2.6、13.3.1 等修复版本。
- **设计原则**　计算任务应设定明确的资源预算。
- **维护建议**　分别保存各次公告对应的版本和资源使用基线。
- **验收标准**　常规报表计算结果符合预期，资源用量在维护预算内。

## CVE-2026-107105

**Trellix HX Console** · CWE-288 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-107105) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-107105.json) · [公告](https://support.trellix.com/s/article/000015975)

登记更新于 2026-12-15，核对于 2026-12-25。

- **原因分类**　不同入口的身份核验要求不一致。
- **更新依据**　登记列出 HX Console 10.0.5 及更早版本。Trellix 按设备角色列出安全内容包和热修复要求，需分别核对。
- **设计原则**　各入口应遵循一致的身份确认策略。
- **维护建议**　把设备角色与对应的身份策略一并登记。
- **验收标准**　例行登录流程符合组织策略，各设备的更新记录清晰可查。

## CVE-2026-107101

**Trellix HX Console** · CWE-290 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-107101) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-107101.json) · [公告](https://support.trellix.com/s/article/000015975)

登记更新于 2026-12-15，核对于 2026-12-25。

- **原因分类**　身份来源的真实性检查不足。
- **更新依据**　登记列出 HX Console 10.0.5 及更早版本。Trellix 按设备角色列出安全内容包和热修复要求，需分别核对。
- **设计原则**　身份信息应由可信组件确认。
- **维护建议**　保留身份服务配置和设备维护凭证。
- **验收标准**　日常管理登录记录能对应到已核准的身份。

## CVE-2026-106125

**Sneeit Framework** · CWE-94 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-106125) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-106125.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2026-106125)

登记更新于 2026-11-30，核对于 2026-12-26。

- **原因分类**　动态内容与代码处理之间缺少明确隔离。
- **更新依据**　Wordfence 的公开登记列出截至 8.7 的影响范围。尚未核实厂商修复公告。
- **设计原则**　业务内容应与程序逻辑分开处理。
- **维护建议**　保留组件版本及来源，等待维护方明确的修复说明。
- **验收标准**　维护清单中的版本可追溯到发布方，缺少修复依据时保持待确认状态。

## CVE-2026-105519

**Microsoft IIS** · CWE-41 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-105519) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-105519.json) · [公告](https://msrc.microsoft.com/update-guide/vulnerability/CVE-2026-105519)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　等价路径的处理不一致。
- **更新依据**　微软登记列出了补丁入口，按产品和系统版本核对适用更新。
- **设计原则**　同一资源在各处理层应有一致的名称。
- **维护建议**　用同一份规范维护站点资源映射。
- **验收标准**　升级后，文档中列出的正常链接仍指向预期资源。

## CVE-2026-105479

**Veeam Backup & Replication** · CWE-94 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-105479) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-105479.json) · [公告](https://www.veeam.com/kb4948)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Veeam 的 KB4948 列出 Backup & Replication 的安全修复，请核对实际发行分支。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 Veeam Backup & Replication 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-105134

**AhsayCBS** · CWE-78、CWE-77 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-105134) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-105134.json) · [公告](https://www.ahsay.com/en/company/announcements/patch-cve-105133-105134-update)

登记更新于 2026-10-26，核对于 2026-12-17。

- **原因分类**　业务数据与系统操作的边界处理。
- **更新依据**　Ahsay 说明早期补丁未完全解决问题，已按产品分支发布后续更新。
- **设计原则**　备份任务参数和管理操作应分别定义。
- **维护建议**　复核厂商更新公告的修订日期，保留后续更新的安装凭证。
- **验收标准**　更新后，已批准的样例备份和恢复任务按预期完成。

## CVE-2026-105133

**AhsayCBS** · CWE-287 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-105133) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-105133.json) · [公告](https://www.ahsay.com/en/company/announcements/patch-cve-105133-105134-update)

登记更新于 2026-10-26，核对于 2026-12-17。

- **原因分类**　身份验证约束不足。
- **更新依据**　Ahsay 说明早期补丁未完全解决问题，已按产品分支发布后续更新。
- **设计原则**　备份管理服务应保留一致的身份策略。
- **维护建议**　复核厂商更新公告的修订日期，保留后续更新的安装凭证。
- **验收标准**　更新后的例行管理登录记录与账户基线相符。

## CVE-2026-103596

**Fireware OS** · CWE-20、CWE-918 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-103596) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-103596.json) · [公告](https://psirt.watchguard.com/CVE-2026-103596)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　资源边界、数据格式与类型。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　文件和服务应有明确的允许访问范围。
- **维护建议**　核对 Fireware OS 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　示例工作流使用的资源与审批清单一致。

## CVE-2026-100290

**glibc** · CWE-415 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-100290) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-100290.json) · [公告](https://sourceware.org/git/?p=glibc.git;a=blob_plain;f=advisories/GLIBC-SA-2026-0028)

登记更新于 2026-11-17，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对操作系统维护方的回补说明，区分上游及发行版版本。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-98432

**Linux 内核 IPv4 组件** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-98432) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-98432.json) · [公告](https://ubuntu.com/security/CVE-2026-98432)

登记更新于 2026-12-08，核对于 2026-12-20。

- **原因分类**　共享对象的释放时机不当。
- **更新依据**　Linux 登记列出上游修订，Ubuntu 按内核系列列出修复情况，其他发行版需另查。
- **设计原则**　共享对象应在读者结束使用后释放。
- **维护建议**　按发行版分别核对安装包与运行内核。
- **验收标准**　维护后内核版本符合维护单，日常联网功能正常。

## CVE-2026-93887

**Fireware OS** · CWE-122、CWE-191、CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-93887) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-93887.json) · [公告](https://psirt.watchguard.com/CVE-2026-93887)

登记更新于 2026-12-09，核对于 2026-12-16。

- **原因分类**　内存与长度边界。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　数据长度与对象生命周期都应有清晰约束。
- **维护建议**　核对 Fireware OS 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　例行回归中，标准样本的读取、处理与释放均正常完成，结果与基线一致。

## CVE-2026-93304

**wolfSSL TLS 1.2 客户端** · CWE-696 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-93304) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-93304.json) · [公告](https://www.wolfssl.com/docs/security-vulnerabilities/)

登记更新于 2026-12-25，核对于 2026-12-26。

- **原因分类**　客户端处理步骤的顺序约束不足。
- **更新依据**　wolfSSL 公告列出 5.9.4 为此项修复版本。
- **设计原则**　组件的状态变更应遵循规定的处理顺序。
- **维护建议**　按客户端组件版本保留发布记录和兼容性说明。
- **验收标准**　实际组件与发布清单一致，正常连接的状态记录符合流程规范。

## CVE-2026-93027

**Veeam Backup & Replication** · CWE-862 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-93027) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-93027.json) · [公告](https://www.veeam.com/kb4948)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　Veeam 的 KB4948 列出 Backup & Replication 的安全修复，请核对实际发行分支。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 Veeam Backup & Replication 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-93025

**Veeam Backup & Replication** · CWE-862 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-93025) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-93025.json) · [公告](https://www.veeam.com/kb4948)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　Veeam 的 KB4948 列出 Backup & Replication 的安全修复，请核对实际发行分支。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 Veeam Backup & Replication 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-91403

**Oracle Java SE、Oracle GraalVM for JDK、Oracle GraalVM Enterprise Edition** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-91403) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-91403.json) · [公告](https://www.oracle.com/security-alerts/alert-cve-2026-91403.html)

登记更新于 2026-10-24，核对于 2026-12-16。

- **原因分类**　未确认，见登记分类。
- **更新依据**　Oracle 公告提供了 Java 更新及产品对应的补丁信息。
- **设计原则**　信任配置的变更应经过审核并可追溯。
- **维护建议**　区分 Java SE 与 GraalVM 的维护记录，并核对信任配置的变更说明。
- **验收标准**　更新前后分别保存版本凭证，常用功能的验收结果符合维护基线。

## CVE-2026-87904

**Veeam Backup & Replication** · CWE-862 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-87904) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-87904.json) · [公告](https://www.veeam.com/kb4948)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　Veeam 的 KB4948 列出 Backup & Replication 的安全修复，请核对实际发行分支。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 Veeam Backup & Replication 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-87902

**WordPress 核心页面模板** · CWE-98 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-87902) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-87902.json) · [公告](https://github.com/WordPress/wordpress-develop/security/advisories/GHSA-7hp8-65ch-5whp)

登记更新于 2026-09-26，核对于 2026-12-26。

- **原因分类**　模板文件的选择范围未受到充分限制。
- **更新依据**　WordPress 核心安全公告列出 7.1.2 为修复版本。维护旧分支需另核对回补记录。
- **设计原则**　模板只能从获准的资源范围选取。
- **维护建议**　核对核心维护分支及主题模板清单。
- **验收标准**　常规页面使用预期主题模板，核心版本有对应更新记录。

## CVE-2026-87887

**Acronis Backup 的 cPanel 与 Plesk 组件** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-87887) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-87887.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-12645)

登记更新于 2026-12-04，核对于 2026-12-20。

- **原因分类**　资源访问授权判断不正确。
- **更新依据**　登记列出多个产品的版本范围，cPanel 与 WHM 插件的版本分界是 1.9.3.1031。
- **设计原则**　每项操作应符合所属角色与资源范围。
- **维护建议**　将权限基线与更新记录一并复核。
- **验收标准**　正常操作的可见范围与审批矩阵相符。

## CVE-2026-87886

**Acronis Backup 的 cPanel、Plesk 和 DirectAdmin 组件** · CWE-276 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-87886) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-87886.json) · [公告](https://security-advisory.acronis.com/advisories/SEC-10986)

登记更新于 2026-09-18，核对于 2026-12-20。

- **原因分类**　默认权限分配不当。
- **更新依据**　SEC-10986 涉及多个产品。登记中 cPanel 与 WHM 插件的版本分界是 1.9.3.1021。
- **设计原则**　默认权限仅覆盖必要职责。
- **维护建议**　为新建资源保存批准的权限基线。
- **验收标准**　新建示例资源的权限符合配置说明。

## CVE-2026-86934

**Claris FileMaker Server** · CWE-639 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-86934) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-86934.json) · [公告](https://support.claris.com/s/answerview?anum=000049217&language=en_US)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　资源访问授权判断不正确。
- **更新依据**　厂商说明 FileMaker Server 26.0.3 已包含此项修正。
- **设计原则**　每项操作应符合所属角色与资源范围。
- **维护建议**　将权限基线与更新记录一并复核。
- **验收标准**　正常操作的可见范围与审批矩阵相符。

## CVE-2026-86130

**Dimension** · CWE-306、CWE-441、CWE-502 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-86130) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-86130.json) · [公告](https://psirt.watchguard.com/CVE-2026-86130)

登记更新于 2026-11-19，核对于 2026-12-16。

- **原因分类**　身份与操作确认、资源边界、数据格式与类型。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　重要操作应保留身份及意愿确认。
- **维护建议**　核对 Dimension 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常操作的身份记录与审批流程一致，取消操作不会改变状态。

## CVE-2026-86094

**Dimension** · CWE-200、CWE-285、CWE-532 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-86094) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-86094.json) · [公告](https://psirt.watchguard.com/CVE-2026-86094)

登记更新于 2026-11-19，核对于 2026-12-16。

- **原因分类**　权限管理、最小披露。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 Dimension 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-84322

**Dimension** · CWE-200、CWE-285 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-84322) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-84322.json) · [公告](https://psirt.watchguard.com/CVE-2026-84322)

登记更新于 2026-11-19，核对于 2026-12-16。

- **原因分类**　权限管理、最小披露。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　核对 Dimension 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-82078

**PaperCut NG/MF 数据库连接器** · CWE-470 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-82078) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-82078.json) · [公告](https://www.papercut.com/kb/Main/security-bulletin-27-aug-2026-urgent-security-advisory/)

登记更新于 2026-09-13，核对于 2026-12-25。

- **原因分类**　动态加载组件时对可选范围的限制不足。
- **更新依据**　PaperCut 8 月 27 日的公告列出 NG/MF 24.1.10、25.0.13 和 26.0.5 的历史修复。
- **设计原则**　连接器加载的组件应来自受信任的清单。
- **维护建议**　按版本留存连接器配置与组件来源清单。
- **验收标准**　正常启动记录中的组件来源与批准清单一致。

## CVE-2026-81780

**Hash Form** · CWE-434 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-81780) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-81780.json) · [公告](https://patchstack.com/database/wordpress/plugin/hash-form/vulnerability/wordpress-hash-form-plugin-1-4-2-arbitrary-file-upload-vulnerability?_s_id=cve)

登记更新于 2026-09-01，核对于 2026-12-26。

- **原因分类**　附件类型限制未在所有配置下生效。
- **更新依据**　Patchstack 将 1.4.3 列为修复版本，插件变更日志说明了空许可清单的处理规则。
- **设计原则**　没有获准类型时应默认停止接收附件。
- **维护建议**　复核每份表单的文件类型清单及配置审批。
- **验收标准**　配置记录明确列出许可类型，空清单对应停用附件的策略。

## CVE-2026-81578

**PaperCut NG/MF 管理界面** · CWE-305 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-81578) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-81578.json) · [公告](https://www.papercut.com/kb/Main/security-bulletin-27-aug-2026-urgent-security-advisory/)

登记更新于 2026-09-13，核对于 2026-12-25。

- **原因分类**　身份核验流程未能一致地执行必要检查。
- **更新依据**　PaperCut 8 月 27 日的公告列出 NG/MF 24.1.10、25.0.13 和 26.0.5 的历史修复。
- **设计原则**　管理功能应统一核验用户身份。
- **维护建议**　分别保存历史安全公告和后续维护通知。
- **验收标准**　管理界面正常登录记录符合身份策略，维护单可追溯到适用的公告。

## CVE-2026-80326

**Ping Identity PingIDM** · CWE-281 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-80326) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-80326.json) · [公告](https://support.pingidentity.com/s/article/PingIDM-SECADV202607)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　对象变更时的权限保留不当。
- **更新依据**　公开登记引用 SECADV202607，具体更新要求按 PingIDM 版本核对。
- **设计原则**　更新对象时应保留已批准的访问范围。
- **维护建议**　将字段权限纳入变更评审。
- **验收标准**　常规更新前后字段的访问范围符合审批记录。

## CVE-2026-80325

**Ping Identity PingIDM** · CWE-732 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-80325) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-80325.json) · [公告](https://support.pingidentity.com/s/article/PingIDM-SECADV202607)

登记更新于 2026-12-18，核对于 2026-12-20。

- **原因分类**　默认权限分配不当。
- **更新依据**　公开登记引用 SECADV202607，具体更新要求按 PingIDM 版本核对。
- **设计原则**　默认权限仅覆盖必要职责。
- **维护建议**　为新建资源保存批准的权限基线。
- **验收标准**　新建示例资源的权限符合配置说明。

## CVE-2026-79062

**MediaTek 无线网络组件** · CWE-122 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-79062) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-79062.json) · [公告](https://www.mediatek.com/product-security-bulletin/December-2026)

登记更新于 2026-12-19，核对于 2026-12-22。

- **原因分类**　写入前的边界检查不足。
- **更新依据**　MediaTek 12 月公告和登记对应补丁 WCNCR00549997，整机固件版本需向设备厂商核对。
- **设计原则**　写入长度不得超出已分配容量。
- **维护建议**　按芯片型号和设备型号分别核对固件公告。
- **验收标准**　固件清单包含适用补丁的厂商依据，常规无线连接正常。

## CVE-2026-75604

**Next.js** · CWE-22 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-75604) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-75604.json) · [公告](https://github.com/vercel/next.js/security/advisories/GHSA-p293-qw3h-jr36)

登记更新于 2026-09-04，核对于 2026-12-26。

- **原因分类**　文件路径的范围限制不足。
- **更新依据**　Next.js 项目公告列出 15.5.24 和 16.3.3 两个修复版本。
- **设计原则**　文件操作应限定在批准的目录内。
- **维护建议**　按发行分支维护依赖清单和目录配置。
- **验收标准**　运行版本与依赖清单一致，常规文件处理使用指定目录。

## CVE-2026-65352

**Apple WebKit（iOS、iPadOS、macOS、visionOS）** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-65352) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-65352.json) · [公告](https://support.apple.com/en-us/148282)

登记更新于 2026-09-14，核对于 2026-12-16。

- **原因分类**　隐私状态管理。
- **更新依据**　苹果早前公告说明已改进状态管理，不能由此确定后续报道的问题已解决。
- **设计原则**　隐私偏好应在版本升级后保持一致。
- **维护建议**　分别记录原有 WebKit 修复与后续报道，等待苹果确认新情况。
- **验收标准**　合成配置的隐私设置及正常功能在升级后符合批准基线。

## CVE-2026-65320

**fastcore 归档文件处理** · CWE-22 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-65320) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-65320.json) · [公告](https://github.com/AnswerDotAI/fastcore/pull/973)

登记更新于 2026-12-17，核对于 2026-12-22。

- **原因分类**　文件路径未充分限制在指定目录内。
- **更新依据**　登记列出截至 2.3.20 的受影响版本。项目已合并第 973 号修订，首次包含修订的发行版待确认。
- **设计原则**　解包结果应位于指定目录内。
- **维护建议**　核对发布记录与项目修订的对应关系。
- **验收标准**　示例归档的文件清单和保存位置符合预期。

## CVE-2026-59497

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-59497) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-59497.json) · 待核对（2026-12-22）

Spring Integration 的厂商公告已列出该编号。CVE 服务与官方列表均返回 404，待登记公开后再核对组件范围和原因分类。

## CVE-2026-59493

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-59493) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-59493.json) · 待核对（2026-12-22）

Spring AI 的厂商公告已列出该编号。CVE 服务与官方列表均返回 404，待登记公开后再核对组件范围和原因分类。

## CVE-2026-59491

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-59491) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-59491.json) · 待核对（2026-12-22）

Spring AI 的厂商公告已列出该编号。CVE 服务与官方列表均返回 404，待登记公开后再核对组件范围和原因分类。

## CVE-2026-59490

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-59490) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-59490.json) · 待核对（2026-12-22）

Spring AI 的厂商公告已列出该编号。CVE 服务与官方列表均返回 404，待登记公开后再核对组件范围和原因分类。

## CVE-2026-59486

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-59486) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-59486.json) · 待核对（2026-12-22）

Spring Cloud Gateway 的厂商公告已列出该编号。CVE 服务与官方列表均返回 404，待登记公开后再核对组件范围和原因分类。

## CVE-2026-59484

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-59484) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-59484.json) · 待核对（2026-12-22）

Spring LDAP 的厂商公告已列出该编号。CVE 服务与官方列表均返回 404，待登记公开后再核对组件范围和原因分类。

## CVE-2026-59469

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-59469) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-59469.json) · 待核对（2026-12-22）

Spring LDAP 的厂商公告已列出该编号。CVE 服务与官方列表均返回 404，待登记公开后再核对组件范围和原因分类。

## CVE-2026-59455

[公开登记](https://www.cve.org/CVERecord?id=CVE-2026-59455) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-59455.json) · 待核对（2026-12-22）

Spring LDAP 的厂商公告已列出该编号。CVE 服务与官方列表均返回 404，待登记公开后再核对组件范围和原因分类。

## CVE-2026-58073

**Veeam Service Provider Console** · CWE-288 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-58073) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-58073.json) · [公告](https://www.veeam.com/kb4893)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　不同入口的身份核验要求不一致。
- **更新依据**　Veeam 在 KB4893 中列出 9.3.0.35057 的更新说明。
- **设计原则**　各入口应遵循一致的身份确认要求。
- **维护建议**　按发行分支核对维护公告和身份配置。
- **验收标准**　例行登录流程和角色映射符合现行策略。

## CVE-2026-58072

**Veeam Service Provider Console** · CWE-22 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-58072) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-58072.json) · [公告](https://www.veeam.com/kb4893)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　文件路径或链接的边界处理不充分。
- **更新依据**　Veeam 在 KB4893 中列出 9.3.0.35057 的更新说明。
- **设计原则**　文件访问应限于明确批准的位置。
- **维护建议**　按产品核对目录映射和更新版本。
- **验收标准**　示例文件的存取位置与批准的配置一致。

## CVE-2026-57594

**HikCentral Professional** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-57594) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-57594.json) · [公告](https://www.hikvision.com/en/support/cybersecurity/security-advisory/security-vulnerabilities-in-hikcentral-professional-20261209/)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　未确认，见登记分类。
- **更新依据**　登记指向海康威视的产品安全公告，具体修复状态待核实。
- **设计原则**　更新记录应能追溯到具体组件与发布渠道。
- **维护建议**　确认安装的产品名称和发行渠道与海康威视公告一致。
- **验收标准**　更新前后分别保存版本凭证，常用功能的验收结果符合维护基线。

## CVE-2026-57593

**HikCentral Professional** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-57593) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-57593.json) · [公告](https://www.hikvision.com/en/support/cybersecurity/security-advisory/security-vulnerabilities-in-hikcentral-professional-20261209/)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　未确认，见登记分类。
- **更新依据**　登记指向海康威视的产品安全公告，具体修复状态待核实。
- **设计原则**　更新记录应能追溯到具体组件与发布渠道。
- **维护建议**　确认安装的产品名称和发行渠道与海康威视公告一致。
- **验收标准**　更新前后分别保存版本凭证，常用功能的验收结果符合维护基线。

## CVE-2026-57592

**HikCentral Professional** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-57592) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-57592.json) · [公告](https://www.hikvision.com/en/support/cybersecurity/security-advisory/security-vulnerabilities-in-hikcentral-professional-20261209/)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　未确认，见登记分类。
- **更新依据**　登记指向海康威视的产品安全公告，具体修复状态待核实。
- **设计原则**　更新记录应能追溯到具体组件与发布渠道。
- **维护建议**　确认安装的产品名称和发行渠道与海康威视公告一致。
- **验收标准**　更新前后分别保存版本凭证，常用功能的验收结果符合维护基线。

## CVE-2026-57591

**HikCentral Professional** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-57591) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-57591.json) · [公告](https://www.hikvision.com/en/support/cybersecurity/security-advisory/security-vulnerabilities-in-hikcentral-professional-20261209/)

登记更新于 2026-12-15，核对于 2026-12-16。

- **原因分类**　未确认，见登记分类。
- **更新依据**　登记指向海康威视的产品安全公告，具体修复状态待核实。
- **设计原则**　更新记录应能追溯到具体组件与发布渠道。
- **维护建议**　确认安装的产品名称和发行渠道与海康威视公告一致。
- **验收标准**　更新前后分别保存版本凭证，常用功能的验收结果符合维护基线。

## CVE-2026-53921

**OpenWrt odhcpd** · CWE-121 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-53921) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-53921.json) · [公告](https://github.com/openwrt/odhcpd/security/advisories/GHSA-7fwx-hhrg-3496)

登记更新于 2026-10-29，核对于 2026-12-23。

- **原因分类**　生成 DHCPv6 响应时对栈缓冲区的容量检查不足。
- **更新依据**　OpenWrt 25.12.5 和 24.10.8 的历史发行公告均列出该项修复。组件公告未单列修复版本，当前维护应另查分支支持状态。
- **设计原则**　序列化输出应受可用缓冲区容量限制。
- **维护建议**　分开记录固件发行分支、odhcpd 包版本与管理界面更新。
- **验收标准**　运行固件与组件清单一致，日常 IPv6 地址分配和续期记录正常。

## CVE-2026-52688

**PowerDNS Recursor** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-52688) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-52688.json) · [公告](https://doc.powerdns.com/recursor/security-advisories/powerdns-advisory-2026-10.html)

登记更新于 2026-07-23，核对于 2026-12-24。

- **原因分类**　记录数量与所属范围的一致性检查不足。
- **更新依据**　PowerDNS 公告列出 5.2.12、5.3.9 和 5.4.4。
- **设计原则**　解析服务应只接受符合记录格式与范围要求的数据。
- **维护建议**　按 Recursor 分支核对部署版本，保留更新记录。
- **验收标准**　运行版本符合维护计划，标准域名样例的解析记录与预期一致。

## CVE-2026-51936

**SQLCipher 数据库组件** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-51936) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-51936.json) · [公告](https://www.zetetic.net/blog/2026/04/28/sqlcipher-4.15.0-release/)

登记更新于 2026-10-02，核对于 2026-12-18。

- **原因分类**　数据库语句与数据边界处理不当。
- **更新依据**　SQLCipher 4.15.0 发布说明列有导出功能修正。该版本号仅适用于组件。
- **设计原则**　上游库与下游应用的更新进度应分别记录。
- **维护建议**　对照依赖清单，核实应用实际随附的SQLCipher 版本。
- **验收标准**　依赖版本可追溯，常规导出数据与原始样例一致。

## CVE-2026-50281

**Craft CMS** · CWE-915 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-50281) · [公告](https://github.com/craftcms/cms/security/advisories/GHSA-x5m4-g2cq-52pq)

登记更新于 2026-07-02，核对于 2026-12-15。

- **原因分类**　可变字段范围缺少明确控制。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　可编辑字段应由业务规则明确指定。
- **维护建议**　将用户可编辑字段和系统管理字段分开定义。
- **验收标准**　正常编辑示例内容后，仅预期的业务字段发生变化。

## CVE-2026-49998

**Centrifugo** · CWE-347 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-49998) · [公告](https://github.com/centrifugal/centrifugo/security/advisories/GHSA-g6vg-wj8f-48cj)

登记更新于 2026-07-17，核对于 2026-12-15。

- **原因分类**　数字签名校验不充分。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　消息可信度取决于正确的签名校验。
- **维护建议**　对签名配置实施版本管理并保留变更审核。
- **验收标准**　离线签名测试样例的验证结果与官方说明一致。

## CVE-2026-44690

**NLnet Labs Unbound** · CWE-345 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-44690) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-44690.json) · [公告](https://www.nlnetlabs.nl/downloads/unbound/CVE-2026-44690.txt)

登记更新于 2026-07-22，核对于 2026-12-24。

- **原因分类**　缓存数据的归属与来源检查不充分。
- **更新依据**　NLnet Labs 公告说明 Unbound 1.25.2 包含修复。
- **设计原则**　缓存记录应保留清晰的数据归属。
- **维护建议**　维护解析服务的版本清单与配置基线。
- **验收标准**　正常解析样例的结果与基线一致，更新记录可追溯。

## CVE-2026-43499

**Linux 内核实时互斥锁组件** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-43499) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-43499.json) · [公告](https://ubuntu.com/security/CVE-2026-43499)

登记更新于 2026-12-08，核对于 2026-12-22。

- **原因分类**　等待队列清理时使用的任务上下文不正确。
- **更新依据**　Linux 登记已列出上游修订，Ubuntu 按内核系列列出维护状态。移动设备的补丁状态需另查设备公告。
- **设计原则**　队列操作应与对应任务的生命周期一致。
- **维护建议**　分别核对内核分支和设备厂商更新记录。
- **验收标准**　运行内核与维护记录相符，常规任务调度正常。

## CVE-2026-43284

**Linux 内核 XFRM 网络组件** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-43284) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-43284.json) · [公告](https://ubuntu.com/security/CVE-2026-43284)

登记更新于 2026-10-15，核对于 2026-12-22。

- **原因分类**　网络处理过程中共享数据的可写范围控制不足。
- **更新依据**　Linux 登记列出上游修订，发行版有各自的更新记录。无法据此确认具体移动设备的修复状态。
- **设计原则**　共享数据的修改应有明确的所有权。
- **维护建议**　区分上游修订、发行版回补和设备更新。
- **验收标准**　运行版本有对应的维护凭证，日常网络通信正常。

## CVE-2026-41940

**cPanel 与 WHM** · CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-41940) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-41940.json) · [公告](https://support.cpanel.net/hc/en-us/articles/40073787579671-cPanel-WHM-Security-Update-04-28-2026)

登记更新于 2026-09-30，核对于 2026-12-18。

- **原因分类**　关键操作的身份核验缺失。
- **更新依据**　厂商 4 月 28 日公告按分支列出 cPanel、WHM 及 WP Squared 的更新要求。
- **设计原则**　登录流程的每一步都应保持一致的身份状态。
- **维护建议**　分产品核对版本与配套更新公告，保留变更记录。
- **验收标准**　各面板的版本凭证齐全，正常登录与退出状态符合文档。

## CVE-2026-41225

**F5 BIG-IP** · CWE-648 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-41225) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-41225.json) · [公告](https://my.f5.com/manage/s/article/K000160916)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　高权限接口使用不当。
- **更新依据**　登记按分支列出版本范围，引用 F5 公告 K000160916。具体更新需核对产品分支。
- **设计原则**　管理组件应遵守最小权限原则。
- **维护建议**　记录管理角色和高权限操作的责任人。
- **验收标准**　维护操作日志与审批单中的职责分工一致。

## CVE-2026-40910

**frp** · CWE-287 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-40910) · [公告](https://github.com/fatedier/frp/security/advisories/GHSA-pq96-pwvg-vrr9)

登记更新于 2026-04-21，核对于 2026-12-15。

- **原因分类**　身份验证不充分。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　参与通信的服务需要有明确身份。
- **维护建议**　维护服务身份与部署配置的对应表。
- **验收标准**　部署验收记录中的服务身份与审批清单一致。

## CVE-2026-40477

**thymeleaf** · CWE-917、CWE-1336 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-40477) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-40477.json) · [公告](https://github.com/thymeleaf/thymeleaf/security/advisories/GHSA-r4v4-5mwr-2fwr)

登记更新于 2026-08-17，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　维护方在项目安全公告中列出了修复版本，按实际使用的发行分支核对。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 thymeleaf 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-39386

**Neko** · CWE-20、CWE-269、CWE-284、CWE-639、CWE-862 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-39386) · [公告](https://github.com/m1k1o/neko/security/advisories/GHSA-2gw9-c2r2-f5qf)

登记更新于 2026-04-22，核对于 2026-12-15。

- **原因分类**　输入、授权与权限管理涉及多项约束。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　权限调整应由明确的管理流程批准。
- **维护建议**　区分个人资料设置和角色管理职责。
- **验收标准**　普通资料更新前后，示例账户的角色保持不变。

## CVE-2026-35616

**FortiClient EMS** · CWE-284 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-35616) · [公告](https://fortiguard.fortinet.com/psirt/FG-IR-26-099)

登记更新于 2026-07-08，核对于 2026-12-15。

- **原因分类**　访问控制不足。
- **更新依据**　登记包含厂商解决方案，按具体产品的维护分支核对公告。
- **设计原则**　管理功能应遵守明确的访问控制策略。
- **维护建议**　根据厂商公告单独登记管理服务的维护状态。
- **验收标准**　升级后的管理角色配置与变更审批单一致。

## CVE-2026-35594

**Vikunja** · CWE-613 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-35594) · [公告](https://github.com/go-vikunja/vikunja/security/advisories/GHSA-96q5-xm3p-7m84)

登记更新于 2026-04-14，核对于 2026-12-15。

- **原因分类**　会话有效期管理不充分。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　登录有效期应与账户生命周期一致。
- **维护建议**　记录组织的退出与有效期策略。
- **验收标准**　合成时钟测试显示各状态转换与策略时间表一致。

## CVE-2026-32475

**Elementor Pro** · CWE-434 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-32475) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-32475.json) · [公告](https://patchstack.com/database/wordpress/plugin/elementor-pro/vulnerability/wordpress-elementor-pro-plugin-4-2-1-arbitrary-file-upload-vulnerability?_s_id=cve)

登记更新于 2026-08-20，核对于 2026-12-26。

- **原因分类**　文件上传的类型约束不足。
- **更新依据**　Patchstack 公告给出 4.2.2 或更高版本。厂商变更日志未明确关联此编号。
- **设计原则**　文件接收规则应与组件的实际用途一致。
- **维护建议**　在发布记录中区分 Elementor Pro 与附加插件。
- **验收标准**　主组件及扩展各有对应的更新凭证，常规文件处理符合批准的配置。

## CVE-2026-27826

**MCP Atlassian** · CWE-918 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-27826) · [公告](https://github.com/sooperset/mcp-atlassian/security/advisories/GHSA-7r34-79r5-rcc9)

登记更新于 2026-03-10，核对于 2026-12-15。

- **原因分类**　服务端对外部请求目的地的限制不足。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　外部服务连接应有明确的业务目的。
- **维护建议**　维护经过批准的外部依赖清单。
- **验收标准**　离线配置检查确认每项连接都有批准记录。

## CVE-2026-27825

**MCP Atlassian** · CWE-22、CWE-73 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-27825) · [公告](https://github.com/sooperset/mcp-atlassian/security/advisories/GHSA-xjgw-4wvw-rgm4)

登记更新于 2026-03-10，核对于 2026-12-15。

- **原因分类**　文件路径的范围限制不充分。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　文件操作应限制在预先批准的工作目录。
- **维护建议**　统一管理文件路径和保存位置。
- **验收标准**　本地示例导出的文件都位于指定工作目录。

## CVE-2026-27607

**RustFS** · CWE-20、CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-27607) · [公告](https://github.com/rustfs/rustfs/security/advisories/GHSA-w5fh-f8xh-5x3p)

登记更新于 2026-02-25，核对于 2026-12-15。

- **原因分类**　输入校验与授权判断不充分。
- **更新依据**　项目公告列出预发布修复版本，需核实所属发行渠道。
- **设计原则**　数据格式检查和权限决定各有独立责任。
- **维护建议**　为存储操作记录格式约定和权限基线。
- **验收标准**　正常样例的存储结果和权限元数据都符合基线。

## CVE-2026-25119

**Gogs** · CWE-290 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-25119) · [公告](https://github.com/gogs/gogs/security/advisories/GHSA-w6j9-vw59-27wv)

登记更新于 2026-06-25，核对于 2026-12-15。

- **原因分类**　对身份来源的真实性检查不足。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　身份来源应由受信任的组件确认。
- **维护建议**　明确记录身份服务与应用之间的职责。
- **验收标准**　常规登录产生的审计信息与示例身份一致。

## CVE-2026-22588

**Spree** · CWE-639 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-22588) · [公告](https://github.com/spree/spree/security/advisories/GHSA-g268-72p7-9j6j)

登记更新于 2026-01-08，核对于 2026-12-15。

- **原因分类**　对象的授权约束不足。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　业务对象应遵循明确的归属和权限规则。
- **维护建议**　用业务角色表维护不同数据的可见范围。
- **验收标准**　示例订单视图与角色表中批准的显示范围一致。

## CVE-2026-21643

**FortiClient EMS** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-21643) · [公告](https://fortiguard.fortinet.com/psirt/FG-IR-25-1142)

登记更新于 2026-11-06，核对于 2026-12-15。

- **原因分类**　数据和数据库语句的边界处理不当。
- **更新依据**　登记包含厂商解决方案，按具体产品的维护分支核对公告。
- **设计原则**　数据库查询应使用固定结构处理业务数据。
- **维护建议**　单独核对本次厂商公告与现有更新记录的对应关系。
- **验收标准**　升级验收表应引用本次公告，不能沿用其他年份的结论。

## CVE-2026-19869

**Neo4j GraphQL** · CWE-639 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-19869) · [公告](https://github.com/neo4j/graphql/security/advisories/GHSA-82m8-p9px-c3x5)

登记更新于 2026-08-19，核对于 2026-12-15。

- **原因分类**　对象的授权约束不足。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　数据访问应同时考虑角色和对象归属。
- **维护建议**　把数据所有权规则写进权限设计文档。
- **验收标准**　合成数据的可见范围与已批准的归属表一致。

## CVE-2026-19690

**Synology Central Management System** · CWE-863 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-19690) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-19690.json) · [公告](https://www.synology.com/en-global/security/advisory/Synology_SA_26_24)

登记更新于 2026-12-04，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　Synology 已为 DSM 的 Central Management System 套件发布安全更新。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　单独核对中央管理套件和 DSM 的更新记录。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-19689

**Synology Central Management System** · CWE-22 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-19689) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-19689.json) · [公告](https://www.synology.com/en-global/security/advisory/Synology_SA_26_24)

登记更新于 2026-12-04，核对于 2026-12-16。

- **原因分类**　资源边界。
- **更新依据**　Synology 已为 DSM 的 Central Management System 套件发布安全更新。
- **设计原则**　文件和服务应有明确的允许访问范围。
- **维护建议**　单独核对中央管理套件和 DSM 的更新记录。
- **验收标准**　示例工作流使用的资源与审批清单一致。

## CVE-2026-19621

**Mattermost** · CWE-200 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-19621) · [公告](https://mattermost.com/security-updates)

登记更新于 2026-10-16，核对于 2026-12-15。

- **原因分类**　信息披露范围过宽。
- **更新依据**　登记包含厂商解决方案，按具体产品的维护分支核对公告。
- **设计原则**　信息展示应遵守最小披露原则。
- **维护建议**　用明确的字段清单管理用户可见数据。
- **验收标准**　用示例数据生成的界面快照只包含批准展示的字段。

## CVE-2026-19216

**Synology Central Management System** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-19216) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-19216.json) · [公告](https://www.synology.com/en-global/security/advisory/Synology_SA_26_24)

登记更新于 2026-12-04，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Synology 已为 DSM 的 Central Management System 套件发布安全更新。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　单独核对中央管理套件和 DSM 的更新记录。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-19215

**Synology Central Management System** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-19215) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-19215.json) · [公告](https://www.synology.com/en-global/security/advisory/Synology_SA_26_24)

登记更新于 2026-12-04，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Synology 已为 DSM 的 Central Management System 套件发布安全更新。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　单独核对中央管理套件和 DSM 的更新记录。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-19214

**Synology Central Management System** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-19214) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-19214.json) · [公告](https://www.synology.com/en-global/security/advisory/Synology_SA_26_24)

登记更新于 2026-12-04，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Synology 已为 DSM 的 Central Management System 套件发布安全更新。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　单独核对中央管理套件和 DSM 的更新记录。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-18963

**Red Hat Keycloak 相关发行版** · CWE-640 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-18963) · [公告](https://access.redhat.com/security/cve/CVE-2026-18963)

登记更新于 2026-11-12，核对于 2026-12-15。

- **原因分类**　账户恢复机制的保障不足。
- **更新依据**　登记列有 Red Hat 更新公告，核对当前发行版对应的勘误记录。
- **设计原则**　账户恢复应保持与正常使用相称的身份保障。
- **维护建议**　为恢复流程设置清晰的责任人与审核要求。
- **验收标准**　演练记录显示正常恢复流程按顺序完成各项批准步骤。

## CVE-2026-18919

**Synology Central Management System** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-18919) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-18919.json) · [公告](https://www.synology.com/en-global/security/advisory/Synology_SA_26_24)

登记更新于 2026-12-08，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　Synology 已为 DSM 的 Central Management System 套件发布安全更新。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　单独核对中央管理套件和 DSM 的更新记录。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-18543

**GoAnywhere MFT** · CWE-79 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-18543) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-18543.json) · [公告](https://www.fortra.com/security/advisories/product-security/fi-2026-021)

登记更新于 2026-12-07，核对于 2026-12-16。

- **原因分类**　结构与数据分离。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　数据应按其用途编码，与操作指令分开处理。
- **维护建议**　核对 GoAnywhere MFT 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准样例中的引号、标点和多语言文本均按预期保留。

## CVE-2026-18351

**Drag and Drop File Upload for Elementor Forms** · CWE-434 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-18351) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-18351.json) · [公告](https://www.wordfence.com/threat-intel/vulnerabilities/id/03e853be-510f-4957-a227-17ca9f825b12?source=cve)

登记更新于 2026-09-10，核对于 2026-12-26。

- **原因分类**　上传文件的类型限制不足。
- **更新依据**　Wordfence 建议更新至 1.6.1 或更高的已修补版本。插件目录的变更日志未单列该版本。
- **设计原则**　表单应明确各附件字段允许的文件类型。
- **维护建议**　分别维护拖放扩展和表单组件的更新凭证。
- **验收标准**　各表单的附件字段配置与审批记录一致，正常附件保存成功。

## CVE-2026-16549

**Synology Central Management System** · CWE-862 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-16549) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-16549.json) · [公告](https://www.synology.com/en-global/security/advisory/Synology_SA_26_24)

登记更新于 2026-12-04，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　Synology 已为 DSM 的 Central Management System 套件发布安全更新。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　单独核对中央管理套件和 DSM 的更新记录。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-15748

**Forminator Forms** · CWE-434 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-15748) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-15748.json) · [公告](https://www.wordfence.com/threat-intel/vulnerabilities/id/263ac05d-f1ca-46e3-a43e-3b45eb8066d4?source=cve)

登记更新于 2026-08-18，核对于 2026-12-26。

- **原因分类**　表单附件的类型校验不足。
- **更新依据**　Wordfence 建议更新到 1.56.2 或更高的已修补版本。
- **设计原则**　表单附件应受统一的接收和存储策略约束。
- **维护建议**　核对插件维护记录及表单附件策略。
- **验收标准**　日常附件记录与批准的类型和保存位置一致。

## CVE-2026-13660

**Synology Central Management System** · CWE-862 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-13660) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-13660.json) · [公告](https://www.synology.com/en-global/security/advisory/Synology_SA_26_24)

登记更新于 2026-12-04，核对于 2026-12-16。

- **原因分类**　权限管理。
- **更新依据**　Synology 已为 DSM 的 Central Management System 套件发布安全更新。
- **设计原则**　权限分配应遵循已批准的角色及职责范围。
- **维护建议**　单独核对中央管理套件和 DSM 的更新记录。
- **验收标准**　升级前后的示例角色与授权清单一致，权限变化均有审批记录。

## CVE-2026-13403

**Trellix HX Console** · CWE-918 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-13403) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-13403.json) · [公告](https://support.trellix.com/s/article/000015975)

登记更新于 2026-12-15，核对于 2026-12-25。

- **原因分类**　服务端连接目的地的约束不足。
- **更新依据**　登记列出 HX Console 10.0.5 及更早版本。Trellix 按设备角色列出安全内容包和热修复要求，需分别核对。
- **设计原则**　服务连接应限于获批的业务依赖。
- **维护建议**　按设备角色维护外部服务清单及更新记录。
- **验收标准**　常规服务连接配置与审批清单相符，设备维护凭证完整。

## CVE-2026-13341

**mcp-konnect** · CWE-20 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-13341) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-13341.json) · [公告](https://github.com/Kong/mcp-konnect/security/advisories/GHSA-7767-3m3w-2p44)

登记更新于 2026-07-06，核对于 2026-12-16。

- **原因分类**　数据格式与类型。
- **更新依据**　维护方在项目安全公告中列出了修复版本，按实际使用的发行分支核对。
- **设计原则**　数据类型和格式应由清楚的接口契约定义。
- **维护建议**　核对 mcp-konnect 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　标准数据样例经过转换后，字段类型与约定一致。

## CVE-2026-13001

**Podlove Podcast Publisher** · CWE-20 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-13001) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-13001.json) · [公告](https://www.wordfence.com/threat-intel/vulnerabilities/id/f81a3429-f378-4295-adbe-ad6f1df59701?source=cve)

登记更新于 2026-07-14，核对于 2026-12-26。

- **原因分类**　图片缓存处理中的输入校验不足。
- **更新依据**　插件发布日志确认 4.5.2 修复此项。
- **设计原则**　图片资料应符合明确的格式要求。
- **维护建议**　维护插件版本和媒体缓存配置，按编号核对发布记录。
- **验收标准**　正常节目封面可以显示，缓存目录和文件格式与配置一致。

## CVE-2026-11800

**Red Hat Keycloak 相关发行版** · CWE-347 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-11800) · [公告](https://access.redhat.com/security/cve/CVE-2026-11800)

登记更新于 2026-07-15，核对于 2026-12-15。

- **原因分类**　数字签名校验不充分。
- **更新依据**　登记列有 Red Hat 更新公告，核对当前发行版对应的勘误记录。
- **设计原则**　签名验证应使用明确的信任配置。
- **维护建议**　维护批准使用的签名方案和更新责任人。
- **验收标准**　在离线测试中核对官方示例的签名验证结果。

## CVE-2026-11721

**ISC BIND 9** · CWE-1284 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-11721) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-11721.json) · [公告](https://kb.isc.org/docs/cve-2026-11721)

登记更新于 2026-07-22，核对于 2026-12-24。

- **原因分类**　记录中数量字段的一致性校验不足。
- **更新依据**　ISC 公告列出的维护版本包括 9.20.26、9.21.24 和 9.20.26-S1。
- **设计原则**　记录的计数应与所描述的数据一致。
- **维护建议**　按发行渠道记录软件版本和配置变更。
- **验收标准**　例行解析结果符合标准样本，运行版本与所选渠道公告一致。

## CVE-2026-9800

**Red Hat Keycloak 相关发行版** · CWE-1025 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-9800) · [公告](https://access.redhat.com/security/cve/CVE-2026-9800)

登记更新于 2026-10-20，核对于 2026-12-15。

- **原因分类**　比较操作选择了不恰当的判断因素。
- **更新依据**　登记列有 Red Hat 更新公告，核对当前发行版对应的勘误记录。
- **设计原则**　比较值之前应统一类型和表示方式。
- **维护建议**　在数据契约中规定字段类型及比较语义。
- **验收标准**　用标准数据样例核对类型转换前后的预期比较结果。

## CVE-2026-9795

**Red Hat Keycloak 相关发行版** · CWE-266 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-9795) · [公告](https://access.redhat.com/security/cve/CVE-2026-9795)

登记更新于 2026-07-15，核对于 2026-12-15。

- **原因分类**　权限分配不准确。
- **更新依据**　登记列有 Red Hat 更新公告，核对当前发行版对应的勘误记录。
- **设计原则**　权限分配应符合角色的最小职责。
- **维护建议**　按发行版保存角色与权限的审批基线。
- **验收标准**　更新前后对照权限清单，确认每项调整都有变更记录。

## CVE-2026-5718

**Drag and Drop Multiple File Upload for Contact Form 7** · CWE-434 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-5718) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-5718.json) · [公告](https://www.wordfence.com/threat-intel/vulnerabilities/id/38f95d40-a6d4-429c-9872-9d2531e942eb?source=cve)

登记更新于 2026-05-27，核对于 2026-12-26。

- **原因分类**　上传文件的类型检查不足。
- **更新依据**　Wordfence 列出 1.3.9.8 为修复版本，扩展的同版日志记录了上传安全修复。
- **设计原则**　各附件入口应使用统一的类型规则。
- **维护建议**　将扩展版本及允许的附件类型一并留档。
- **验收标准**　常规多附件表单的保存结果与批准的文件类型和数量规则一致。

## CVE-2026-0740

**Ninja Forms – File Uploads** · CWE-434 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-0740) · [新闻正文](layer1-sources/SRC-THN-CVE-2026-0740.json) · [公告](https://www.wordfence.com/threat-intel/vulnerabilities/id/0b606ded-ab50-486a-9337-97ee9f452f12?source=cve)

登记更新于 2026-04-08，核对于 2026-12-26。

- **原因分类**　上传的文件类型限制不足。
- **更新依据**　Wordfence 建议更新至 3.3.27 或更高的已修补版本。
- **设计原则**　仅接收业务明确允许的文件类型。
- **维护建议**　分别记录表单主插件和文件上传扩展的版本。
- **验收标准**　扩展更新凭证与实际版本一致，常规附件类型符合表单配置。

## CVE-2026-0342

**Cloud NGFW、PAN-OS、Prisma Access** · CWE-347 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2026-0342) · [新闻背景](layer1-sources/SRC-THN-CVE-2026-0342.json) · [公告](https://security.paloaltonetworks.com/CVE-2026-0342)

登记更新于 2026-12-11，核对于 2026-12-16。

- **原因分类**　信任与完整性。
- **更新依据**　公开登记列出了解决方案，具体更新要求以对应产品的公告为准。
- **设计原则**　组件来源和完整性应有独立的验证记录。
- **维护建议**　核对 Cloud NGFW、PAN-OS、Prisma Access 所属发行渠道的公告，保留对应的更新凭证。
- **验收标准**　正常更新包的来源、签名或摘要与发布方记录相符。

## CVE-2025-65107

**Langfuse** · CWE-285、CWE-352 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-65107) · [公告](https://github.com/langfuse/langfuse/security/advisories/GHSA-w9pw-c549-5m6w)

登记更新于 2025-11-24，核对于 2026-12-15。

- **原因分类**　授权与请求意愿检查均存在不足。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　用户意愿和操作权限都需要独立确认。
- **维护建议**　为重要设置变更保留确认和审计记录。
- **验收标准**　正常保存和取消操作在审计记录中可以清楚区分。

## CVE-2025-54249

**Adobe Experience Manager** · CWE-918 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-54249) · [新闻正文](layer1-sources/SRC-THN-CVE-2025-54249.json) · [公告](https://helpx.adobe.com/security/products/experience-manager/apsb25-90.html)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　服务端请求的目的地约束不充分。
- **更新依据**　Adobe 在 APSB25-90 中按云服务和本地产品分别列出更新要求。
- **设计原则**　外部连接应限于批准的服务范围。
- **维护建议**　审核外部集成清单并记录配置变更。
- **验收标准**　日常同步记录对应已批准的服务。

## CVE-2025-46337

**ADOdb** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-46337) · [新闻正文](layer1-sources/SRC-THN-CVE-2025-46337.json) · [公告](https://github.com/ADOdb/ADOdb/security/advisories/GHSA-8x27-jwjr-8545)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　数据库指令和数据未充分分离。
- **更新依据**　项目安全公告列出的修复版本为 5.22.9。
- **设计原则**　查询结构和数据值应由独立接口管理。
- **维护建议**　维护参数化查询规范与依赖版本清单。
- **验收标准**　带标点的标准名称能正常保存和读取。

## CVE-2025-43520

**Apple iOS、iPadOS 等系统的内核组件** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-43520) · [新闻背景](layer1-sources/SRC-THN-CVE-2025-43520.json) · [公告](https://support.apple.com/en-us/125632)

登记更新于 2026-09-21，核对于 2026-12-22。

- **原因分类**　内存管理不当。
- **更新依据**　Apple 登记列出的修复版本包括 iOS 和 iPadOS 18.7.2、26.1，其他系统需分别核对。
- **设计原则**　内存使用应符合对象的生命周期。
- **维护建议**　按设备型号和系统分支保存更新记录。
- **验收标准**　系统版本与适用公告相符，设备重启后常规应用可正常使用。

## CVE-2025-42884

**SAP NetWeaver Enterprise Portal** · CWE-943 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-42884) · [新闻背景](layer1-sources/SRC-THN-CVE-2025-42884.json) · [公告](https://support.sap.com/en/my-support/knowledge-base/security-notes-news/bulletin-2025.html)

登记更新于 2026-11-21，核对于 2026-12-17。

- **原因分类**　查询表达式与数据的边界。
- **更新依据**　SAP 2025 年补丁公告列有安全说明 3660969。
- **设计原则**　不同产品的维护状态应分别确认。
- **维护建议**　将门户组件的更新凭证单独归档。
- **验收标准**　门户应用版本与对应维护记录一致，标准页面正常显示。

## CVE-2025-32756

**FortiNDR、FortiCamera、FortiRecorder、FortiVoice、FortiMail** · CWE-121 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-32756) · [公告](https://fortiguard.fortinet.com/psirt/FG-IR-25-254)

登记更新于 2026-02-26，核对于 2026-12-15。

- **原因分类**　栈内存的容量边界处理不当。
- **更新依据**　登记包含厂商解决方案，按具体产品的维护分支核对公告。
- **设计原则**　组件处理数据时应遵守内存容量限制。
- **维护建议**　按产品分别核对厂商维护分支。
- **验收标准**　维护记录中每个产品都有独立版本凭证和健康检查结果。

## CVE-2025-29927

**Next.js** · CWE-285 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-29927) · [新闻正文](layer1-sources/SRC-THN-CVE-2025-29927.json) · [公告](https://github.com/vercel/next.js/security/advisories/GHSA-f82v-jwr5-mffw)

登记更新于 2025-04-08，核对于 2026-12-15。

- **原因分类**　授权检查不充分。
- **更新依据**　项目公告列出了修复版本，按实际使用的发行分支核对更新。
- **设计原则**　受保护数据应有明确的服务端授权责任人。
- **维护建议**　为应用和框架分别记录权限职责。
- **验收标准**　升级后核对不同角色的正常页面内容与预期一致。

## CVE-2025-14546

**fastapi-sso** · CWE-285 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-14546) · [公告](https://security.snyk.io/vuln/SNYK-PYTHON-FASTAPISSO-14386403)

登记更新于 2025-12-19，核对于 2026-12-15。

- **原因分类**　登记的文字分类与 CWE 标注侧重点不同，具体原因需对照原公告。
- **更新依据**　Snyk 公告建议升级 fastapi-sso，按公告核对依赖版本。
- **设计原则**　身份确认、用户意愿和业务权限应分别确认。
- **维护建议**　依赖升级时复核应用自身的角色规则。
- **验收标准**　示例角色的菜单和可用功能与已审批权限表一致。

## CVE-2025-4576

**Liferay Portal 与 DXP** · CWE-79 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-4576) · [新闻正文](layer1-sources/SRC-THN-CVE-2025-4576.json) · [公告](https://liferay.dev/portal/security/known-vulnerabilities/-/asset_publisher/jekt/content/CVE-2025-4576)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　页面内容与显示上下文隔离不充分。
- **更新依据**　公告列出 Portal 主分支修正以及 DXP 2025.Q2.0、2025.Q1.5 和 2024.Q1.16。
- **设计原则**　展示文本应和页面结构分开处理。
- **维护建议**　核对模板与默认输出编码配置。
- **验收标准**　标准页面按预期显示多语言文本和标点。

## CVE-2025-4388

**Liferay Portal 与 DXP** · CWE-79 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-4388) · [新闻正文](layer1-sources/SRC-THN-CVE-2025-4388.json) · [公告](https://liferay.dev/portal/security/known-vulnerabilities/-/asset_publisher/jekt/content/CVE-2025-4388)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　页面内容与显示上下文隔离不充分。
- **更新依据**　厂商列出 Portal 7.4.3.132 和 DXP 2024.Q1.13 等修复版本。
- **设计原则**　展示文本应和页面结构分开处理。
- **维护建议**　核对模板与默认输出编码配置。
- **验收标准**　标准页面按预期显示多语言文本和标点。

## CVE-2025-4123

**Grafana** · CWE-601、CWE-79 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-4123) · [新闻正文](layer1-sources/SRC-THN-CVE-2025-4123.json) · [公告](https://grafana.com/security/security-advisories/cve-2025-4123/)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　页面输出处理与跳转目的地约束不足。
- **更新依据**　Grafana 公告按发行分支列出安全构建，需核实具体版本及安全更新后缀。
- **设计原则**　展示文本应和页面结构分开处理。
- **维护建议**　核对模板与默认输出编码配置。
- **验收标准**　标准页面按预期显示多语言文本和标点。

## CVE-2025-2749

**Kentico Xperience 13 的媒体文件同步** · CWE-22、CWE-434 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-2749) · [新闻背景](layer1-sources/SRC-THN-CVE-2025-2749.json) · [公告](https://devnet.kentico.com/download/hotfixes)

登记更新于 2026-04-21，核对于 2026-12-24。

- **原因分类**　媒体文件的类型和保存路径限制不充分。
- **更新依据**　登记列出截至 13.0.178 的受影响版本，具体修复版本仍需核对厂商公告。
- **设计原则**　文件同步应遵守批准的类型与目录规则。
- **维护建议**　按文件类别维护同步目录清单，记录适用的修补包。
- **验收标准**　正常媒体样本同步后，文件类型与保存位置符合清单。

## CVE-2025-2747

**Kentico Xperience 13 的同步身份验证** · CWE-288 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-2747) · [新闻背景](layer1-sources/SRC-THN-CVE-2025-2747.json) · [公告](https://devnet.kentico.com/download/hotfixes)

登记更新于 2026-02-26，核对于 2026-12-24。

- **原因分类**　不同身份验证路径的要求不一致。
- **更新依据**　Kentico 将 13.0.178 列为修复版本，公开登记仍将该版本列入影响范围。需向厂商核实适用的后续修补包。
- **设计原则**　身份策略应在所有同步流程中一致生效。
- **维护建议**　保留版本差异说明，并核对厂商最新修补记录。
- **验收标准**　维护档案含厂商对版本范围的确认，同步账户配置与审批记录一致。

## CVE-2025-2746

**Kentico Xperience 13 的内容同步服务** · CWE-288 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2025-2746) · [新闻背景](layer1-sources/SRC-THN-CVE-2025-2746.json) · [公告](https://devnet.kentico.com/download/hotfixes)

登记更新于 2026-02-26，核对于 2026-12-24。

- **原因分类**　同步服务的身份检查存在不一致。
- **更新依据**　登记列出截至 13.0.172 的版本。Kentico 的修补记录列出 13.0.173。
- **设计原则**　同步服务应遵循一致的身份确认要求。
- **维护建议**　对照同步服务配置核实产品修补记录。
- **验收标准**　例行同步记录对应已批准的服务身份和维护版本。

## CVE-2024-51567

**CyberPanel** · CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-51567) · [新闻背景](layer1-sources/SRC-THN-CVE-2024-51567.json) · [公告](https://cyberpanel.net/blog/detials-and-fix-of-recent-security-issue-and-patch-of-cyberpanel)

登记更新于 2026-08-04，核对于 2026-12-18。

- **原因分类**　登记补充分类指向缺少身份验证。
- **更新依据**　登记引用 CyberPanel 历史补丁，厂商说明了维护方式，暂不推定具体发行版。
- **设计原则**　管理功能应统一核验操作人身份。
- **维护建议**　保留面板更新记录和管理员角色审批记录。
- **验收标准**　安装包来源、补丁标识及管理角色清单均可追溯。

## CVE-2024-38474

**Apache HTTP Server** · CWE-116 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-38474) · [新闻正文](layer1-sources/SRC-THN-CVE-2024-38474.json) · [公告](https://httpd.apache.org/security/vulnerabilities_24.html)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　输出编码与使用环境不匹配。
- **更新依据**　Apache 的 2.4 分支公告将此项列在 2.4.60 修正中。
- **设计原则**　文本编码应符合接收组件的约定。
- **维护建议**　同步检查字符处理设置和组件版本。
- **验收标准**　标准多语言样例与标点保留预期含义。

## CVE-2024-37152

**Argo CD** · CWE-287、CWE-306 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-37152) · [新闻正文](layer1-sources/SRC-THN-CVE-2024-37152.json) · [公告](https://github.com/argoproj/argo-cd/security/advisories/GHSA-87p9-x75h-p4j2)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　身份验证缺失或不充分。
- **更新依据**　项目公告列出 2.9.17、2.10.12 和 2.11.3 的历史修复。
- **设计原则**　各入口应遵循一致的身份确认要求。
- **维护建议**　按发行分支核对维护公告和身份配置。
- **验收标准**　例行登录流程和角色映射符合现行策略。

## CVE-2024-25608

**Liferay Portal 与 DXP** · CWE-601 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-25608) · [新闻正文](layer1-sources/SRC-THN-CVE-2024-25608.json) · [公告](https://liferay.dev/portal/security/known-vulnerabilities/-/asset_publisher/jekt/content/cve-2024-25608)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　跳转目的地限制不充分。
- **更新依据**　Liferay 公告列明 Portal 7.4.3.19 和 DXP 7.4 Update 19 等分支修正。
- **设计原则**　跳转位置应受应用配置约束。
- **维护建议**　维护获批的站点和跳转目标清单。
- **验收标准**　正常页面导航指向文档列明的位置。

## CVE-2024-23497

**Intel 800 系列以太网控制器的 Linux 驱动** · CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-23497) · [新闻正文](layer1-sources/SRC-THN-CVE-2024-23497.json) · [公告](https://www.intel.com/content/www/us/en/security-center/advisory/intel-sa-00918.html)

登记更新于 2024-08-16，核对于 2026-12-25。

- **原因分类**　驱动写入时的内存边界检查不足。
- **更新依据**　Intel 公告 INTEL-SA-00918 建议为适用产品更新至 Ethernet Adapter Complete Driver Pack 28.3 或更高版本。
- **设计原则**　写入操作应遵守已分配的内存边界。
- **维护建议**　将网卡型号、驱动包和运行版本分别登记。
- **验收标准**　运行驱动与适用的维护清单一致，日常网络连接正常。

## CVE-2024-8928

**PHP 临时文件管理** · CWE-400、CWE-459 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-8928) · [新闻正文](layer1-sources/SRC-THN-CVE-2024-8928.json) · [公告](https://github.com/php/php-src/security/advisories/GHSA-626f-5vcj-8h2p)

登记更新于 2026-12-17，核对于 2026-12-18。

- **原因分类**　中止后的清理不完整，可能导致资源积累。
- **更新依据**　PHP 变更记录列出 8.2.37、8.3.38、8.4.29、8.5.14 和 8.6.1 的修正。
- **设计原则**　临时文件应有明确的回收责任和期限。
- **维护建议**　核对临时目录清理策略和磁盘用量告警。
- **验收标准**　日常任务结束后临时文件按策略清理，空间使用回到预期范围。

## CVE-2024-5967

**Keycloak** · CWE-276 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-5967) · [公告](https://access.redhat.com/security/cve/CVE-2024-5967)

登记更新于 2026-03-26，核对于 2026-12-15。

- **原因分类**　默认权限设置不当。
- **更新依据**　登记列有 Red Hat 更新公告，核对当前发行版对应的勘误记录。
- **设计原则**　管理功能也应遵守最小可见原则。
- **维护建议**　把敏感配置与可展示字段分开管理。
- **验收标准**　管理界面的示例数据快照只包含允许展示的字段。

## CVE-2024-5436

**Snapchat Lenscore** · CWE-704 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-5436) · [新闻背景](layer1-sources/SRC-THN-CVE-2024-5436.json) · [公告](https://cveawg.mitre.org/api/cve/CVE-2024-5436)

登记更新于 2024-08-01，核对于 2026-12-16。

- **原因分类**　数据格式与类型。
- **更新依据**　具体修复内容待核对，见公告。
- **设计原则**　数据类型和格式应由清楚的接口契约定义。
- **维护建议**　对历史公告与当前版本分别留档，保留原始发布日期。
- **验收标准**　标准数据样例经过转换后，字段类型与约定一致。

## CVE-2024-4671

**Google Chrome** · CWE-416 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-4671) · [新闻背景](layer1-sources/SRC-THN-CVE-2024-4671.json) · [公告](https://chromereleases.googleblog.com/2024/05/stable-channel-update-for-desktop_9.html)

登记更新于 2025-10-21，核对于 2026-12-20。

- **原因分类**　对象释放后仍被使用。
- **更新依据**　Chrome 桌面稳定版公告列出 124.0.6367.201 系列的历史更新。
- **设计原则**　对象的有效期应覆盖其使用过程。
- **维护建议**　按平台核对浏览器更新并保留版本凭证。
- **验收标准**　常用页面在正常打开和关闭后运行稳定。

## CVE-2024-4629

**Keycloak** · CWE-837 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-4629) · [公告](https://access.redhat.com/security/cve/CVE-2024-4629)

登记更新于 2026-11-27，核对于 2026-12-15。

- **原因分类**　对操作唯一性的约束不充分。
- **更新依据**　登记列有 Red Hat 更新公告，核对当前发行版对应的勘误记录。
- **设计原则**　同一状态变化只能生效一次。
- **维护建议**　统一维护登录流程的状态计数规则。
- **验收标准**　用合成事件做单元测试，核对一次事件只产生一次状态变化。

## CVE-2024-4577

**PHP-CGI（Windows）** · CWE-78 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-4577) · [新闻背景](layer1-sources/SRC-THN-CVE-2024-4577.json) · [公告](https://github.com/php/php-src/security/advisories/GHSA-3qgc-jrrr-25jv)

登记更新于 2025-10-21，核对于 2026-12-18。

- **原因分类**　命令参数与数据的区分不充分。
- **更新依据**　PHP 变更记录列有 8.1.29、8.2.20 和 8.3.8 的历史修正，当前维护应选受支持版本。
- **设计原则**　参数含义应在不同字符编码下保持一致。
- **维护建议**　核对 Windows 主机的 PHP 运行方式及维护分支。
- **验收标准**　部署清单标明运行方式，标准多语言页面的输出符合预期。

## CVE-2024-3157

**Google Chrome 合成组件** · CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-3157) · [新闻正文](layer1-sources/SRC-THN-CVE-2024-3157.json) · [公告](https://chromereleases.googleblog.com/2024/04/stable-channel-update-for-desktop_10.html)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　内存写入范围检查不足。
- **更新依据**　Chrome 桌面稳定版公告列出 123.0.6312.122 系列更新，构建号按平台核对。
- **设计原则**　写入长度必须受可用空间限制。
- **维护建议**　核对组件所属系统的安全更新与构建号。
- **验收标准**　版本符合维护清单，日常图形显示结果符合基线。

## CVE-2024-0646

**Linux 内核（Red Hat Enterprise Linux）** · CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2024-0646) · [新闻背景](layer1-sources/SRC-THN-CVE-2024-0646.json) · [公告](https://access.redhat.com/security/cve/CVE-2024-0646)

登记更新于 2026-11-26，核对于 2026-12-17。

- **原因分类**　内存写入边界管理。
- **更新依据**　Red Hat 为旧问题提供单独的安全勘误。
- **设计原则**　每项变更只引用适用的发行版与公告。
- **维护建议**　保留原补丁记录，另行记录后续更新的依据。
- **验收标准**　历史维护单与当前维护单各自对应正确的公告和版本。

## CVE-2023-48788

**FortiClient EMS** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2023-48788) · [公告](https://fortiguard.com/psirt/FG-IR-24-007)

登记更新于 2025-10-21，核对于 2026-12-15。

- **原因分类**　数据和数据库语句的边界处理不当。
- **更新依据**　登记包含厂商解决方案，按具体产品的维护分支核对公告。
- **设计原则**　数据库操作应将指令和数据分开。
- **维护建议**　将服务端管理组件单独纳入更新清单。
- **验收标准**　更新后，标准报表仍能正确显示带标点的样例名称。

## CVE-2023-45648

**Apache Tomcat** · CWE-20 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2023-45648) · [新闻正文](layer1-sources/SRC-THN-CVE-2023-45648.json) · [公告](https://lists.apache.org/thread/2pv8yz1pyp088tsxfb7ogltk9msk0jdp)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　输入约束不完整。
- **更新依据**　Apache 登记列出 8.5.94、9.0.81、10.1.14、11.0.0-M12 等历史修订，现行版本另核对支持周期。
- **设计原则**　业务字段应有明确的允许范围。
- **维护建议**　维护受支持的输入格式及字段清单。
- **验收标准**　标准表单与接口样例按约定处理。

## CVE-2023-34939

**ONLYOFFICE Community Server** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2023-34939) · [新闻背景](layer1-sources/SRC-THN-CVE-2023-34939.json) · [公告](https://github.com/ONLYOFFICE/CommunityServer/blob/master/CHANGELOG.md#version-1252)

登记更新于 2024-12-06，核对于 2026-12-17。

- **原因分类**　未确认，见登记分类。
- **更新依据**　登记引用 Community Server 的历史变更记录，当前部署情况未知。
- **设计原则**　组件历史与套件版本应分开维护。
- **维护建议**　依据组件变更日志核对历史维护状态。
- **验收标准**　历史更新记录具有独立的组件名、版本和出处。

## CVE-2023-4762

**Google Chrome** · CWE-843 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2023-4762) · [新闻背景](layer1-sources/SRC-THN-CVE-2023-4762.json) · [公告](https://chromereleases.googleblog.com/2023/09/stable-channel-update-for-desktop.html)

登记更新于 2025-10-21，核对于 2026-12-20。

- **原因分类**　数据类型处理不一致。
- **更新依据**　Chrome 桌面稳定版公告列出 116.0.5845.179 和 116.0.5845.180 的历史更新。
- **设计原则**　组件间应遵守清晰的数据类型约定。
- **维护建议**　核对浏览器发行渠道和更新状态。
- **验收标准**　标准样例的字段类型与预期显示结果一致。

## CVE-2022-32793

**Apple macOS Monterey、watchOS、tvOS、iOS 和 iPadOS** · CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2022-32793) · [新闻正文](layer1-sources/SRC-THN-CVE-2022-32793.json) · [公告](https://support.apple.com/en-us/HT213345)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　内存写入范围检查不足。
- **更新依据**　Apple 登记列出 macOS Monterey 12.5、watchOS 8.7、tvOS 15.6、iOS 和 iPadOS 15.6 的历史修复。
- **设计原则**　写入长度必须受可用空间限制。
- **维护建议**　核对组件所属系统的安全更新与构建号。
- **验收标准**　版本符合维护清单，日常图形显示结果符合基线。

## CVE-2022-26771

**Apple watchOS、tvOS、iOS 和 iPadOS** · CWE-787 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2022-26771) · [新闻正文](layer1-sources/SRC-THN-CVE-2022-26771.json) · [公告](https://support.apple.com/en-us/HT213258)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　内存写入范围检查不足。
- **更新依据**　Apple 登记列出 watchOS 8.6、tvOS 15.5、iOS 和 iPadOS 15.5 的历史修复。
- **设计原则**　写入长度必须受可用空间限制。
- **维护建议**　核对组件所属系统的安全更新与构建号。
- **验收标准**　各设备的系统版本与维护记录一致，常规显示正常。

## CVE-2022-0434

**WordPress 的 Page View Count 插件** · CWE-89 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2022-0434) · [新闻背景](layer1-sources/SRC-THN-CVE-2022-0434.json) · [公告](https://nvd.nist.gov/vuln/detail/CVE-2022-0434)

登记更新于 2024-08-02，核对于 2026-12-24。

- **原因分类**　数据库查询结构与输入值未充分分离。
- **更新依据**　公开登记列出的影响范围为早于 2.4.15 的插件版本，当前维护版本需按发布渠道核对。
- **设计原则**　统计查询应使用固定结构处理数据。
- **维护建议**　将统计插件的版本与数据访问规范一并复核。
- **验收标准**　示例文章的浏览统计与预期汇总一致，插件版本有维护凭证。

## CVE-2022-0342

**Zyxel USG、ZyWALL、USG FLEX、ATP、VPN 和 NSG 防火墙** · CWE-287 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2022-0342) · [新闻正文](layer1-sources/SRC-THN-CVE-2022-0342.json) · [公告](https://www.zyxel.com/support/Zyxel-security-advisory-for-authentication-bypass-vulnerability-of-firewalls.shtml)

登记更新于 2026-12-17，核对于 2026-12-20。

- **原因分类**　身份核验不充分。
- **更新依据**　Zyxel 按产品列出不同固件，例如 USG FLEX 和 ATP 的 ZLD V5.21 Patch 1。其他型号需分别核对。
- **设计原则**　各入口应遵循一致的身份确认要求。
- **维护建议**　按发行分支核对维护公告和身份配置。
- **验收标准**　例行登录流程和角色映射符合现行策略。

## CVE-2021-21311

**Adminer** · CWE-918 · [公开登记](https://www.cve.org/CVERecord?id=CVE-2021-21311) · [新闻背景](layer1-sources/SRC-THN-CVE-2021-21311.json) · [公告](https://github.com/vrana/adminer/security/advisories/GHSA-x5r2-hj5c-8jx6)

登记更新于 2025-10-21，核对于 2026-12-26。

- **原因分类**　服务连接的目的地限制不足。
- **更新依据**　Adminer 项目公告将 4.7.9 列为本项历史修复版本。
- **设计原则**　服务连接应限于经批准的依赖。
- **维护建议**　将历史版本记录与本次发布的更新要求分开维护。
- **验收标准**　连接配置符合依赖清单，各次更新分别有对应的公告凭证。

## CVE-2014-1266

**Apple Secure Transport** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2014-1266) · [新闻背景](layer1-sources/SRC-THN-CVE-2014-1266.json) · [公告](https://support.apple.com/kb/HT6147)

登记更新于 2024-08-06，核对于 2026-12-23。

- **原因分类**　连接真实性验证缺少必要步骤。
- **更新依据**　Apple 在 iOS 7.0.6 的历史公告中说明已恢复缺失的验证步骤。其他受影响分支需核对各自公告。
- **设计原则**　只有完成全部必需的身份检查才能认定连接可信。
- **维护建议**　按组件区分历史 Secure Transport 记录和后续系统更新。
- **验收标准**　维护档案中的组件、系统版本和公告相互对应，历史修复与当前维护各有凭证。

## CVE-2011-0228

**Apple iOS 的证书链验证组件** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2011-0228) · [新闻背景](layer1-sources/SRC-THN-CVE-2011-0228.json) · [公告](https://support.apple.com/kb/HT4824)

登记更新于 2024-08-06，核对于 2026-12-23。

- **原因分类**　证书链验证未完整检查证书的基本约束。
- **更新依据**　Apple 历史公告列出 iOS 4.3.5，登记还列出 4.2.10 对应的分支。
- **设计原则**　证书链中每一层的授权范围都应得到核实。
- **维护建议**　将历史证书更新与具体系统分支对应归档。
- **验收标准**　旧版系统的维护档案引用正确的分支和公告，当前系统的证书策略有独立记录。

## CVE-2010-1802

**Apple Mac OS X 的 libsecurity** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2010-1802) · [新闻背景](layer1-sources/SRC-THN-CVE-2010-1802.json) · [公告](https://support.apple.com/kb/HT4312)

登记更新于 2024-09-16，核对于 2026-12-23。

- **原因分类**　证书主机名比较不完整。
- **更新依据**　Apple 的 Security Update 2010-005 列出此项，涉及当时的 Mac OS X 及 Server 10.5.8、10.6.4。
- **设计原则**　证书名称核验应覆盖完整主机名。
- **维护建议**　按产品和年份保存历史公告，单独核对当前系统的支持状态。
- **验收标准**　档案中的系统版本与历史公告一致，当前系统的更新另有对应凭证。

## CVE-2008-2051

**PHP 早期多字节字符处理** · 未列出 CWE · [公开登记](https://www.cve.org/CVERecord?id=CVE-2008-2051) · [新闻背景](layer1-sources/SRC-THN-CVE-2008-2051.json) · [公告](https://www.php.net/ChangeLog-5.php)

登记更新于 2024-08-07，核对于 2026-12-18。

- **原因分类**　多字节字符处理不完整，原登记未明确具体影响。
- **更新依据**　PHP 5.2.6 变更记录列出相关历史修正，该分支已属旧版。
- **设计原则**　历史修正应对应当时的版本与组件。
- **维护建议**　保留旧版本变更依据，现行维护另核对受支持分支。
- **验收标准**　历史修复与本轮更新在版本台账中分开列示。

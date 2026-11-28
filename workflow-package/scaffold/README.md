# Hope Part3 Coding Workflow

版本：3.0.0-rc.3（单源试用版）。

本包包含 12 个项目技能、共享规则和模板、离线管理工具。技能正文来自本机通用源，构建时只转换名称和相对路径，不再维护独立精简副本。模型自主选择方法，按任务影响缩放计划、验证与自审；只有关键决定或授权缺口才询问。失败无进展时调整策略，长任务按需保留可恢复进度。

解压后在目标项目的 Codex 中发送：

> 按照 hope-part3-coding-workflow/INSTALL.md，将此工作流导入当前项目。

包在项目外时使用 INSTALL.md 的完整路径。导入管理需要现有 Python 3.9+ 标准库，日常读取技能不需要额外运行时。全部技能一次性离线交付，不自动下载、不安装全局技能、不调整模型或安全设置。

安装、升级、卸载与恢复见 [INSTALL.md](INSTALL.md)。已有通用生命周期时先决定沿用哪一个入口，不静默叠加。本包不是原生 Marketplace 插件，也不声称支持任意 ZIP 拖入安装。

版本与未验证环境见 [COMPATIBILITY.md](COMPATIBILITY.md)，验证边界见 [VERIFICATION.md](VERIFICATION.md)。来源摘要和名称/路径映射见 [PROVENANCE.json](PROVENANCE.json)，全文件完整性清单为 SHA256SUMS。内部协作候选包，不推断源材料的公开再分发许可。

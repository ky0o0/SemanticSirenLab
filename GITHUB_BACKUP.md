# 私有备份与本地历史

唯一授权远端：[ky0o0/SemanticSirenLab](https://github.com/ky0o0/SemanticSirenLab)，必须保持private。本项目不执行强制推送，不删除提交历史，不操作其他仓库。

原本地main历史中曾包含公开警笛音频。为保留原历史，同时确保远端不包含音频历史，远端main采用独立的`github-backup`线性快照分支；每个备份提交注明对应本地源码提交。原main及其所有旧提交继续保留在本机，没有reset、过滤或改写。

阶段步骤：运行必要测试→导出脱敏CSV/JSON→更新文档→本地main创建commit→执行`scripts/backup.ps1 -Message '阶段说明'`。脚本先审计**HEAD已提交的真实blob字节**，不以可能不同的工作区文件代替；然后检查账号、指定remote、private状态与远端SHA，仅做普通fast-forward push。若发现音频、模型、常见凭证格式、私人绝对路径，或认证/远端状态不符合预期，保留本地commit并停止这次推送。`scripts/release_check.py --zip 路径`还可独立检查源码/数据包的CRC与同样的排除规则；这些检查不替代对新加入数据的来源审阅。

上传代码、依赖、脚本、非敏感数值实验、图表及文档；不上传音频、模型、虚拟环境、缓存、原始私人路径日志或凭据。`scripts/export_research.py`只制作研究发布副本：删除绝对用户路径，不修改数值；Test数据须同时匹配公开素材清单路径及输入SHA256，未知文件、缺失/错误哈希均不导出；Live会话默认不导出。原始录音和实验文件仍留本地。模型通过官方地址和校验值重新下载。

当前同步结果保存在本地`BACKUP_STATUS.json`；此文件不进入Git，避免为记录最新SHA而反复产生提交。GitHub凭据仅保存在本机`.runtime/github`的当前用户DPAPI加密文件中，排除于Git及源码包。不设置全局Git凭据助手，不把Token写入命令参数或文档。

新电脑如需继续备份，可由本人运行GitHubLogin.cmd。它优先复用有效的本机授权；缺失时使用GitHub官方设备授权，只请求repo，不请求gist/read:org。OAuth的repo范围本身可能覆盖该账号其他仓库，授权页面须由本人审阅；备份脚本仍硬性限定本项目仓库。只下载校验过的官方CLI，保留其许可，不修改系统环境。超时/拒绝后停止，不无限重试。Setup和测试不会自动触发登录，也不会迁移加密凭据。

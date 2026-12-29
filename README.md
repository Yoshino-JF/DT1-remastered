# 死亡扳机 1 · Janfors

面向 Android ARM64 的 Dead Trigger 2.3.5 社区离线版。非官方项目，与原开发商无隶属关系。

[下载正式版](https://github.com/Yoshino-JF/DT1-remastered/releases/tag/v2.3.5) · [构建与测试](BUILD.md)

在 Releases 中选择 **Dead-Trigger-2.3.5-Janfors-arm64.apk**。它包含游戏数据，无需另装 OBB。可用同页的 SHA256SUMS.txt 核对文件。自行签名的版本无法直接覆盖不同签名的安装包，卸载前请注意本地进度会丢失。

### 这版改了什么

- 使用经典图标和中文界面。新档播放开场影片后直接进入第一关，长按可跳过影片。
- 使用本地服务和离线奖励。任务结算可见本局金币。
- 连续三次爆头击杀加 3 金，一次爆炸击杀至少五个敌人加 5 金。无伤过关加 10 金，纯近战过关加 15 金。竞技场每完成五波加 10 金。

### 源码入口

| 文件 | 用途 |
| --- | --- |
| [offline_manifest.py](tests/offline_manifest.py) 和 [Java 组件](tests/offline/) | Android 组件、本地服务、依赖清理与启动流程 |
| [edition.py](tests/edition.py)、[zh_cn.txt](tests/zh_cn.txt) | 中文文本、字体、画面和帧率配置 |
| [rewards.S](tests/offline/rewards.S)、[progression.S](tests/offline/progression.S) | 战斗收益与成长 |
| [gold_display.S](tests/offline/gold_display.S)、[round.S](tests/offline/round.S) | 结算、战斗事件和首关过渡 |
| [check_round.py](tests/offline/check_round.py) | 对构建产物中的 ARM64 代码进行模拟测试 |

这里提供 Janfors 版的改动源码和测试。原游戏的 Unity 工程、引擎源码、原始素材与私人签名密钥不在源码树中。源码快照随正式版附在 Release 中，文件名为 **DT1-Janfors-2.3.5-source.zip**。GitHub 自动生成的 Source code 链接对应最初的发行标签，早于本次源码补录。

### 反馈问题

请在 Issues 写明手机型号、Android 版本、关卡、操作步骤和能否复现。附日志前请移除账号、设备标识和其他个人信息。首关流程已在离线模拟器验证，实际帧率和兼容性仍依设备而异。

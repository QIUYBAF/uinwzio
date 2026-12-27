# CODEX_SYNC_BACK_TEMPLATE

在已有交接、回执或答复里只写本轮变化。简短任务可合为一句。不另建一套台账。

```text
RESULT     本轮已经成立的事实，注明作品或对象与版本
CHANGED    改动位置和原因，涉及长期规则时更新项目卡 CHANGES
TEST       实际核对的对象、范围和结论，标明复用的证据
OPEN       仍未核实或受阻之处，没有则 NONE
NEXT       一项可接续动作，必要时写负责端和触发条件，已收尾则 NONE
SYNC_BACK  按需列出目标位置、实测写入结果和待补项
```

例子（仅示意）

> 投递源已对上换源回执，沿用同一稿件。已核本地文件与回执摘要，未复看平台全片。私有交接已回读。运营端下一步核实实际公开时间。

- 仅相关目标需同步。已写未能确认时保留原件并标 `UNSYNCED`。用途或归属确实不明时标 `NEEDS-HUMAN`。技术验收、主创终审和公开状态分别记录。
- 旧交接中的 TESTED 对应 TEST，KNOWN ISSUES 对应 OPEN。CURRENT ACTIVE、PROJECT RULE CHANGES 和 LOCATIONS 并入相应字段，保留原记录。
- 公开项目卡只放可公开的结论和定位方法。私有路径、直链及投递凭证留在授权位置。详见[制度 §6](README.md#6-标准交接协议)和[发布流程](workflows/PUBLISH.md)。

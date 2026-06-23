# 一键隐藏 NPK

批量生成同名透明 IMG NPK，用于隐藏原 NPK 的可见内容。

## 功能

- 一键隐藏 NPK：读取原 NPK 的 IMG 条目名，输出同名透明 IMG NPK。
- 支持批量选择文件和递归导入文件夹。
- 默认输出到 `npk_hider_output`，文件名为原文件名前加 `%`，不直接修改原文件。

## 工具信息

- 工具 ID：`dnf_npk_hider`
- 分类：`资源工具`
- 版本：`1.0.0`

## 命令

```powershell
E:\DNFAutoPlay\DNFtoolall\.build-venvs\dnf_npk_hider\Scripts\python.exe main.py --smoke-test
E:\DNFAutoPlay\DNFtoolall\.build-venvs\dnf_npk_hider\Scripts\python.exe main.py --same-name-transparent source.npk output.npk
```

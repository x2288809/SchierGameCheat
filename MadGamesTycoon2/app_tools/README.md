# Schier Built-in Mod

BepInEx 内置修改器：时间锁定、事件锁、储藏室/服务器容量、发售热度。

## 功能

### 修改器窗口（F7）
- 打开统一窗口，并**暂停游戏**、同步锁定年/月/周为当前日期。
- **常用**：时间锁定、事件锁、研发速度（默认 ×10）、最佳搭配标绿（类型/主题；DLC 按母作类型）、储藏室/服务器容量。
- **发售热度**：制作中/发售中的游戏与游戏机，可单项或全部设热度（默认 200，上限 999）。
- **游戏制作**：正在制作的游戏，可改开发点数，以及媒体评价（玩法/画面/音效/操控/总分，1-100；改后锁定，发售重算仍保留）。

### Configuration Manager（F1）
- 打开全模组配置列表。
- 本模组仅显示名称 +「打开修改器窗口」开关。

### 锁定时间（F8）
- 锁定年/月/周，公司运转照常（不是整局暂停）。
- **事件锁**（默认开，可关）：时间锁定时挡全球/趋势/研发随机事件；销量等周结算仍继续。

### 研发速度
- 默认启用，倍率 10：加快员工开发、研究等任务进度。

### 容量
- 储藏室：可选手动启用倍率。
- 服务器：默认启用，倍率 100。

## 安装

```powershell
cd app_tools
powershell -ExecutionPolicy Bypass -File tools\deploy.ps1
```

或只编译：

```bat
app_tools\build.bat
```

插件输出：`app_tools\bin\SchierBuiltinMod.dll`  
安装位置：`BepInEx\plugins\SchierBuiltinMod\`

## 验证

1. 启动游戏，日志中出现 `Schier Built-in Mod`。
2. 按 `F7`：标签为「常用」「发售热度」「游戏制作」。
3. 按 `F8`：时间锁定；事件锁开启时应不再弹全球/趋势事件。

## 说明

- 依赖：BepInEx 5 + HarmonyX。
- 与 `GameDevAssistant` / `MGT2_Highlight` / ConfigurationManager 并行。

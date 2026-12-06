using System;
using System.Reflection;
using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using HarmonyLib;
using MGT2RuntimeMod.Patches;
using UnityEngine;

namespace MGT2RuntimeMod
{
    [BepInPlugin(PluginInfo.PLUGIN_GUID, PluginInfo.PLUGIN_NAME, PluginInfo.PLUGIN_VERSION)]
    [BepInProcess("Mad Games Tycoon 2.exe")]
    [BepInDependency("com.bepis.bepinex.configurationmanager", BepInDependency.DependencyFlags.SoftDependency)]
    public class Plugin : BaseUnityPlugin
    {
        public static Plugin Instance;
        public static ManualLogSource Log;

        public static ConfigEntry<bool> LockTimeEnabled;
        public static ConfigEntry<KeyboardShortcut> LockTimeHotkey;
        public static ConfigEntry<int> LockedYear;
        public static ConfigEntry<int> LockedMonth;
        public static ConfigEntry<int> LockedWeek;
        public static ConfigEntry<bool> CaptureDateOnEnable;
        public static ConfigEntry<bool> EventLockEnabled;

        public static ConfigEntry<bool> LagerCapEnabled;
        public static ConfigEntry<int> LagerCapMultiplier;
        public static ConfigEntry<bool> ServerCapEnabled;
        public static ConfigEntry<int> ServerCapMultiplier;

        public static ConfigEntry<bool> WorkSpeedEnabled;
        public static ConfigEntry<float> WorkSpeedMultiplier;

        public static ConfigEntry<bool> ThemeFitHighlightEnabled;

        public static ConfigEntry<int> HypeValue;
        public static ConfigEntry<bool> ModPanelVisible;
        public static ConfigEntry<KeyboardShortcut> ModPanelHotkey;

        private Harmony _harmony;
        private bool _modPanelToggleFromHotkey;

        private static ConfigDescription Hidden(string desc)
        {
            return new ConfigDescription(
                desc,
                null,
                new ConfigurationManagerAttributes { Browsable = false });
        }

        private void Awake()
        {
            Instance = this;
            Log = Logger;

            // F1 Configuration Manager 仅显示「打开修改器窗口」；其余配置隐藏，改在 F7 窗口操作
            LockTimeEnabled = Config.Bind(
                "时间锁定",
                "启用锁定",
                false,
                Hidden("锁定游戏日历（年/月/周）。公司仍会正常运转，不会整局暂停。"));
            LockTimeHotkey = Config.Bind(
                "时间锁定",
                "热键",
                new KeyboardShortcut(KeyCode.F8),
                Hidden("切换时间锁定的热键。"));
            LockedYear = Config.Bind("时间锁定", "锁定年份", -1, Hidden("锁定的年份；-1 表示启用时抓取当前年。"));
            LockedMonth = Config.Bind("时间锁定", "锁定月份", -1, Hidden("锁定的月份 1-12；-1 表示启用时抓取。"));
            LockedWeek = Config.Bind("时间锁定", "锁定周", -1, Hidden("锁定的周 1-4；-1 表示启用时抓取。"));
            CaptureDateOnEnable = Config.Bind(
                "时间锁定",
                "开启时抓取当前日期",
                true,
                Hidden("每次手动开启锁定时，重新抓取当前日期作为锁定值。"));
            EventLockEnabled = Config.Bind(
                "时间锁定",
                "事件锁",
                true,
                Hidden("时间锁定开启时，同步阻挡全球/趋势/研发随机事件。可手动关闭。"));

            LagerCapEnabled = Config.Bind(
                "储藏室",
                "启用容量修改",
                false,
                Hidden("放大所有储藏室的库存上限（按货架总容量 × 倍率）。"));
            LagerCapMultiplier = Config.Bind(
                "储藏室",
                "容量倍率",
                100,
                Hidden("储藏室库存上限倍率。1=原版，100=一百倍。修改后会立即重算。"));

            ServerCapEnabled = Config.Bind(
                "服务器",
                "启用容量修改",
                true,
                Hidden("放大所有服务器机房的容量上限。"));
            ServerCapMultiplier = Config.Bind(
                "服务器",
                "容量倍率",
                100,
                Hidden("服务器容量倍率。1=原版，100=一百倍。修改后会立即重算。"));

            WorkSpeedEnabled = Config.Bind(
                "研发速度",
                "启用速度修改",
                true,
                Hidden("放大员工开发/研究等项目进度速度。"));
            WorkSpeedMultiplier = Config.Bind(
                "研发速度",
                "速度倍率",
                10f,
                Hidden("项目进度与研发速度倍率。1=原版，10=十倍。"));

            ThemeFitHighlightEnabled = Config.Bind(
                "主题高亮",
                "最佳搭配标绿",
                true,
                Hidden("开发时将最佳搭配的类型/子类型、主题/副主题标绿；DLC 按母作类型标主题（含未做过的搭配）。"));

            LagerCapEnabled.SettingChanged += OnCapacitySettingChanged;
            LagerCapMultiplier.SettingChanged += OnCapacitySettingChanged;
            ServerCapEnabled.SettingChanged += OnCapacitySettingChanged;
            ServerCapMultiplier.SettingChanged += OnCapacitySettingChanged;

            HypeValue = Config.Bind(
                "游戏热度",
                "热度数值",
                200,
                Hidden("设置热度时使用的数值（0-999，默认 200）。"));
            ModPanelHotkey = Config.Bind(
                "修改器窗口",
                "窗口热键",
                new KeyboardShortcut(KeyCode.F7),
                Hidden("切换修改器窗口。打开时会暂停并同步当前日期。"));
            ModPanelVisible = Config.Bind(
                "修改器窗口",
                "打开修改器窗口",
                false,
                "打开 Schier 修改器（F7）。时间锁定、储藏室、热度均在该窗口中设置。");

            Config.Remove(new ConfigDefinition("游戏热度", "显示热度窗口"));
            Config.Remove(new ConfigDefinition("游戏热度", "窗口热键"));
            Config.Remove(new ConfigDefinition("修改器窗口", "显示窗口"));

            HypeValue.SettingChanged += delegate
            {
                ModPanel.SyncHypeFromConfig();
            };
            ModPanelVisible.SettingChanged += OnModPanelVisibleChanged;
            ModPanel.SyncBasicFromConfig();
            ModPanel.SyncHypeFromConfig();

            _harmony = new Harmony(PluginInfo.PLUGIN_GUID);
            ApplyPatches();
            ConfigManagerChinese.Apply(_harmony);

            Log.LogInfo(PluginInfo.PLUGIN_NAME + " " + PluginInfo.PLUGIN_VERSION + " loaded.");
        }

        private void OnModPanelVisibleChanged(object sender, EventArgs e)
        {
            if (_modPanelToggleFromHotkey) return;
            if (ModPanelVisible.Value)
            {
                PauseAndSyncLockedDate();
                ModPanel.OnOpened();
            }
            else
            {
                ModPanel.OnClosed();
            }
        }

        private void ApplyPatches()
        {
            PatchPostfix(typeof(mainScript), "UpdateTime", 0, typeof(TimeLockPatch), "Postfix");
            PatchPostfix(typeof(roomScript), "UpdateListInventar", 0, typeof(StorageCapacityPatch), "Postfix");

            // 时间锁定时同步挡事件
            PatchPrefix(typeof(mainScript), "UpdateGlobalEvent", 0, typeof(EventLockPatch), "Prefix_UpdateGlobalEvent");
            PatchPrefix(typeof(mainScript), "UpdateTrend", 1, typeof(EventLockPatch), "Prefix_UpdateTrend");
            PatchPrefix(typeof(mainScript), "ShowTrendNews", 0, typeof(EventLockPatch), "Prefix_ShowTrendNews");
            PatchPrefix(typeof(Menu_RandomEventGlobal), "Init", 1, typeof(EventLockPatch), "Prefix_RandomEventGlobalInit");
            PatchPrefix(typeof(Menu_RandomEventDev), "Init", 1, typeof(EventLockPatch), "Prefix_RandomEventDevInit");

            // 发售/完成重算评价后，写回修改器锁定的分数
            PatchPostfix(typeof(gameScript), "CalcReview", 1, typeof(ReviewLockPatch), "Postfix_CalcReview");

            // 员工工作速度（开发/研究等项目进度）
            PatchPostfix(typeof(characterScript), "GetWorkSpeed", 0, typeof(WorkSpeedPatch), "Postfix_GetWorkSpeed");

            // 最佳搭配标绿：类型/子类型 + 主题/副主题；DLC 按入口记录母作类型
            PatchPrefix(typeof(Menu_DevGame), "BUTTON_Thema", 1, typeof(ThemeFitPatch), "Prefix_DevGameThema");
            PatchPrefix(typeof(Menu_Dev_AddonDo), "BUTTON_Thema", 1, typeof(ThemeFitPatch), "Prefix_AddonThema");
            PatchPrefix(typeof(Menu_Dev_MMOAddon), "BUTTON_Thema", 1, typeof(ThemeFitPatch), "Prefix_MmoAddonThema");
            PatchPostfixLate(typeof(Menu_DevGame_Theme), "SetData", 1, typeof(ThemeFitPatch), "Postfix_ThemeSetData");
            PatchPostfixLate(typeof(Menu_DevGame_Theme), "Init", 1, typeof(ThemeFitPatch), "Postfix_ThemeInit");
            PatchPostfixLate(typeof(Menu_DevGame_Theme), "BUTTON_Search", 0, typeof(ThemeFitPatch), "Postfix_ThemeSearch");
            PatchPostfixLate(typeof(Menu_DevGame_Genre), "SetData", 1, typeof(ThemeFitPatch), "Postfix_GenreSetData");
        }

        private static void OnCapacitySettingChanged(object sender, EventArgs e)
        {
            RefreshAllCapacities();
        }

        public static void RefreshAllCapacities()
        {
            mainScript ms = UnityEngine.Object.FindObjectOfType<mainScript>();
            if (ms == null || ms.arrayRoomScripts == null) return;

            int lagerCount = 0;
            int serverCount = 0;
            for (int i = 0; i < ms.arrayRoomScripts.Length; i++)
            {
                roomScript room = ms.arrayRoomScripts[i];
                if (room == null) continue;
                if (room.typ == StorageCapacityPatch.RoomTypLager)
                {
                    room.UpdateListInventar();
                    lagerCount++;
                }
                else if (room.typ == StorageCapacityPatch.RoomTypServer)
                {
                    room.UpdateListInventar();
                    serverCount++;
                }
            }

            if (Log != null)
            {
                Log.LogInfo(string.Format(
                    "容量已重算：储藏室 {0} 间（{1}），服务器 {2} 间（{3}）",
                    lagerCount,
                    LagerCapEnabled.Value ? "倍率 " + LagerCapMultiplier.Value : "关闭",
                    serverCount,
                    ServerCapEnabled.Value ? "倍率 " + ServerCapMultiplier.Value : "关闭"));
            }
        }

        private static MethodInfo FindTarget(Type type, string name, int paramCount)
        {
            MethodInfo byName = null;

            try
            {
                System.Collections.Generic.List<MethodInfo> declared =
                    AccessTools.GetDeclaredMethods(type);
                if (declared != null)
                {
                    MethodInfo hit = PickMethod(declared.ToArray(), name, paramCount, ref byName);
                    if (hit != null) return hit;
                }
            }
            catch
            {
            }

            BindingFlags[] flagSets = new BindingFlags[]
            {
                BindingFlags.Instance
                    | BindingFlags.Static
                    | BindingFlags.Public
                    | BindingFlags.NonPublic
                    | BindingFlags.DeclaredOnly,
                BindingFlags.Instance
                    | BindingFlags.Static
                    | BindingFlags.Public
                    | BindingFlags.NonPublic
            };

            for (int f = 0; f < flagSets.Length; f++)
            {
                MethodInfo hit = PickMethod(type.GetMethods(flagSets[f]), name, paramCount, ref byName);
                if (hit != null) return hit;
            }

            return byName;
        }

        private static MethodInfo PickMethod(
            MethodInfo[] methods,
            string name,
            int paramCount,
            ref MethodInfo byName)
        {
            if (methods == null) return null;
            for (int i = 0; i < methods.Length; i++)
            {
                MethodInfo method = methods[i];
                if (method == null || method.Name != name) continue;
                if (byName == null) byName = method;
                try
                {
                    if (method.GetParameters().Length == paramCount)
                        return method;
                }
                catch
                {
                    return method;
                }
            }
            return null;
        }

        private static MethodInfo FindPatch(Type patchType, string name)
        {
            return patchType.GetMethod(
                name,
                BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
        }

        private void PatchPostfix(Type targetType, string targetName, int argc, Type patchType, string patchName)
        {
            PatchPostfixCore(targetType, targetName, argc, patchType, patchName, false);
        }

        private void PatchPostfixLate(Type targetType, string targetName, int argc, Type patchType, string patchName)
        {
            PatchPostfixCore(targetType, targetName, argc, patchType, patchName, true);
        }

        private void PatchPostfixCore(
            Type targetType,
            string targetName,
            int argc,
            Type patchType,
            string patchName,
            bool runLast)
        {
            MethodInfo target = FindTarget(targetType, targetName, argc);
            MethodInfo patch = FindPatch(patchType, patchName);
            if (target == null || patch == null)
            {
                Log.LogError(
                    "Patch failed: "
                    + targetType.Name
                    + "."
                    + targetName
                    + " -> "
                    + patchType.Name
                    + "."
                    + patchName
                    + " (target="
                    + (target != null)
                    + ", patch="
                    + (patch != null)
                    + ")");
                return;
            }
            HarmonyMethod hm = new HarmonyMethod(patch);
            if (runLast)
                hm.priority = Priority.Last;
            _harmony.Patch(target, null, hm);
            Log.LogInfo("Patched postfix " + targetType.Name + "." + targetName);
        }

        private void PatchPrefix(Type targetType, string targetName, int argc, Type patchType, string patchName)
        {
            MethodInfo target = FindTarget(targetType, targetName, argc);
            MethodInfo patch = FindPatch(patchType, patchName);
            if (target == null || patch == null)
            {
                Log.LogError(
                    "Prefix patch failed: "
                    + targetType.Name
                    + "."
                    + targetName
                    + " -> "
                    + patchType.Name
                    + "."
                    + patchName
                    + " (target="
                    + (target != null)
                    + ", patch="
                    + (patch != null)
                    + ")");
                return;
            }
            _harmony.Patch(target, new HarmonyMethod(patch), null);
            Log.LogInfo("Patched prefix " + targetType.Name + "." + targetName);
        }

        private void Update()
        {
            if (LockTimeHotkey.Value.IsDown())
            {
                ToggleTimeLock();
            }

            if (ModPanelHotkey.Value.IsDown())
            {
                bool next = !ModPanelVisible.Value;
                _modPanelToggleFromHotkey = true;
                ModPanelVisible.Value = next;
                _modPanelToggleFromHotkey = false;
                if (next)
                {
                    PauseAndSyncLockedDate();
                    ModPanel.OnOpened();
                }
                else
                {
                    ModPanel.OnClosed();
                }
            }
        }

        private void OnGUI()
        {
            ModPanel.Draw();
        }

        public void PauseAndSyncLockedDate()
        {
            try
            {
                mainScript ms = UnityEngine.Object.FindObjectOfType<mainScript>();
                if (ms == null)
                    return;

                ms.PauseGame(true);

                LockedYear.Value = ms.year;
                LockedMonth.Value = ms.month;
                LockedWeek.Value = ms.week;
                ModPanel.SyncBasicFromConfig();

                Log.LogInfo(string.Format(
                    "已暂停并同步锁定日期：{0}.{1} 第{2}周",
                    LockedYear.Value,
                    LockedMonth.Value,
                    LockedWeek.Value));
            }
            catch (Exception ex)
            {
                Log.LogWarning("打开修改器时暂停/同步失败：" + ex.Message);
            }
        }

        public void ToggleTimeLock()
        {
            bool next = !LockTimeEnabled.Value;
            if (next)
            {
                mainScript ms = UnityEngine.Object.FindObjectOfType<mainScript>();
                if (ms != null && CaptureDateOnEnable.Value)
                {
                    LockedYear.Value = ms.year;
                    LockedMonth.Value = ms.month;
                    LockedWeek.Value = ms.week;
                    ModPanel.SyncBasicFromConfig();
                }
                else if (ms != null)
                {
                    EnsureCapturedDate(ms);
                    ModPanel.SyncBasicFromConfig();
                }
            }

            LockTimeEnabled.Value = next;
            string msg = next
                ? string.Format("时间已锁定：{0}.{1} 第{2}周", LockedYear.Value, LockedMonth.Value, LockedWeek.Value)
                : "时间锁定已关闭";
            Log.LogInfo(msg);
            if (next)
            {
                ShowGameHint(
                    EventLockEnabled != null && EventLockEnabled.Value
                        ? "时间已锁定（事件同步阻挡）"
                        : "时间已锁定");
            }
            else
            {
                ShowGameHint("时间锁定已关闭");
            }
        }

        public static void ShowGameHint(string text)
        {
            if (string.IsNullOrEmpty(text)) return;
            try
            {
                mainScript ms = UnityEngine.Object.FindObjectOfType<mainScript>();
                if (ms == null || ms.guiMain_ == null) return;
                ms.guiMain_.CreateTopNewsInfo(text);
            }
            catch (Exception ex)
            {
                if (Log != null)
                    Log.LogWarning("界面提示失败：" + ex.Message);
            }
        }

        public static void EnsureCapturedDate(mainScript ms)
        {
            if (ms == null) return;
            if (LockedYear.Value < 0) LockedYear.Value = ms.year;
            if (LockedMonth.Value < 1 || LockedMonth.Value > 12) LockedMonth.Value = ms.month;
            if (LockedWeek.Value < 1 || LockedWeek.Value > 5) LockedWeek.Value = ms.week;
        }
    }

    internal static class PluginInfo
    {
        public const string PLUGIN_GUID = "com.mgt2tools.runtimemod";
        public const string PLUGIN_NAME = "Schier Built-in Mod";
        public const string PLUGIN_VERSION = "1.11.2";
    }
}

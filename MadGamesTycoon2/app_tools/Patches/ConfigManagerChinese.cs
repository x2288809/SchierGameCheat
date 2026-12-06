using System;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;

namespace MGT2RuntimeMod.Patches
{
    /// <summary>
    /// 汉化 F1 Configuration Manager 界面，以及列表里各模组设置的显示名。
    /// </summary>
    internal static class ConfigManagerChinese
    {
        private static readonly Dictionary<string, string> UiStrings = CreateUiMap();
        private static readonly Dictionary<string, string> SettingNames = CreateSettingMap();

        private static Dictionary<string, string> CreateUiMap()
        {
            Dictionary<string, string> d = new Dictionary<string, string>();
            d["Plugin / mod settings"] = "插件 / 模组设置";
            d["Show: "] = "显示：";
            d["Normal settings"] = "普通设置";
            d["Keyboard shortcuts"] = "快捷键";
            d["Advanced settings"] = "高级设置";
            d["Debug mode"] = "调试模式";
            d["Log"] = "日志";
            d["Search settings: "] = "搜索设置：";
            d["Clear"] = "清除";
            d["Collapse"] = "全部折叠";
            d["Expand"] = "全部展开";
            d["Reset"] = "重置";
            d["Enabled"] = "开启";
            d["Disabled"] = "关闭";
            d["Press any key combination"] = "请按下任意快捷键组合";
            d["Cancel"] = "取消";
            d["GUID: "] = "GUID：";
            d["URL"] = "网址";
            d["Plugins with no options available: "] = "无可用选项的插件：";
            d["Tip: Click plugin names to expand. Click setting and group names to see their descriptions."] =
                "提示：点击插件名展开/折叠。点击设置名或分组名可查看说明。";
            d["Failed to draw setting {0} - {1}"] = "绘制设置失败 {0} - {1}";
            d["Failed to draw this field, check log for details."] = "无法绘制此字段，详情请查看日志。";
            return d;
        }

        private static Dictionary<string, string> CreateSettingMap()
        {
            Dictionary<string, string> d = new Dictionary<string, string>();

            // Configuration Manager 自身
            d["Filtering"] = "筛选";
            d["General"] = "常规";
            d["Show advanced"] = "显示高级选项";
            d["Show keybinds"] = "显示快捷键";
            d["Show settings"] = "显示设置项";
            d["Show config manager"] = "打开配置窗口快捷键";
            d["Hide single sections"] = "隐藏单分组标题";
            d["Plugin collapsed default"] = "默认折叠插件";
            d["The shortcut used to toggle the config manager window on and off.\nThe key can be overridden by a game-specific plugin if necessary, in that case this setting is ignored."] =
                "用于打开/关闭配置窗口的快捷键。\n若被游戏专用插件覆盖，则此项无效。";
            d["Show section title for plugins with only one section"] = "仅有一个分组时仍显示分组标题";
            d["If set to true plugins will be collapsed when opening the configuration manager window"] =
                "打开配置窗口时默认折叠各插件";

            // GameDev Assistant
            d["0. MOD Settings"] = "0. 模组设置";
            d["1. General Setting"] = "1. 常规设置";
            d["Activate the MOD"] = "启用模组";
            d["Assist Topics(Themes)"] = "辅助题材选择";
            d["Assist Genres"] = "辅助类型选择";
            d["Assist Age Target Group"] = "辅助年龄目标群";
            d["Assist Auto Design Slider"] = "辅助自动设计滑条";
            d["Assist Platform"] = "辅助平台选择";
            d["Assist Licence"] = "辅助授权选择";
            d["Assist License"] = "辅助授权选择";
            d["Assist Random Name"] = "辅助随机命名";
            d["2. Coloring Settings"] = "2. 配色设置";
            d["3. Assist Button Settings"] = "3. 辅助按钮设置";
            d["4. Miscellaneous Settings"] = "4. 杂项设置";
            d["Fit Color"] = "契合颜色";
            d["Normal Color"] = "普通颜色";
            d["Fit Color When Selected"] = "选中时契合颜色";
            d["Normal Color When Selected"] = "选中时普通颜色";
            d["Platform Filter"] = "平台筛选";
            d["Platform Type"] = "平台类型";
            d["Licence Filter"] = "授权筛选";
            d["Pinned Main Genre"] = "固定主类型";
            d["Set Licence Name"] = "授权名用于游戏名";
            d["Assist Engine Features"] = "辅助引擎特性";
            d["Assist All Language Support"] = "辅助全语言支持";
            d["Toggle 'Enabled' to activate the mod"] = "勾选以启用此模组";
            d["Enabling this option assists with the Topics(Themes) selection with the assist button."] =
                "启用后，辅助按钮可帮助选择题材。";
            d["Enabling this option assists with the Genre selection with the assist button."] =
                "启用后，辅助按钮可帮助选择游戏类型。";
            d["Enabling this option assists with the Age Target Group selection with the assist button."] =
                "启用后，辅助按钮可帮助选择目标年龄群。";
            d["Enabling this option assists with adjusting the Concept Slider in the concept slider menu with the assist button."] =
                "启用后，辅助按钮可帮助调整概念滑条。";
            d["Enabling this option assists with the Platform selection with the assist button."] =
                "启用后，辅助按钮可帮助选择平台。";
            d["Enabling this option assists with the License selection with the assist button."] =
                "启用后，辅助按钮可帮助选择授权。";
            d["Color indicating a good fit with the genre"] = "与类型契合良好时的颜色";
            d["Color indicating a normal or neutral fit with the genre"] = "与类型契合一般时的颜色";
            d["Color indicating a good fit with the genre when selected"] = "选中时契合良好的颜色";
            d["Color indicating a normal or neutral fit with the genre when selected"] = "选中时契合一般的颜色";
            d["Filter for the platform selection in the game dev of platform selection menu"] =
                "研发界面中平台列表的筛选方式";
            d["Platform type for the platform selection in the game dev of platform selection menu"] =
                "研发界面中平台列表的平台类型";
            d["Filter for the licence selection in the game dev of licence selection menu"] =
                "研发界面中授权列表的筛选方式";
            d["Enabling this option assists with the Random Name with the assist button."] =
                "启用后，辅助按钮可随机生成游戏名。";
            d["Enabling this option, the main genre in the genre menu is no longer changed when you're pushed the assist button."] =
                "启用后，按辅助按钮时不再改动主类型。";
            d["Enabling this option assists with the Licence Name set to your game's name with the assist button."] =
                "启用后，辅助按钮可将授权名写入游戏名。";
            d["Enabling this option assists with the Engine Features selection with the assist button."] =
                "启用后，辅助按钮可帮助选择引擎特性。";
            d["Enabling this option assists with the All Language Support selection with the assist button."] =
                "启用后，辅助按钮可帮助勾选全语言支持。";

            // Script Engine
            d["Reload on F6"] = "按 F6 重新加载";
            d["Auto reload scripts"] = "自动重载脚本";

            // 插件显示名
            d["Configuration Manager"] = "配置管理器";
            d["GameDev Assistant"] = "研发助手";
            d["Script Engine"] = "脚本引擎";
            d["高亮游戏组合"] = "高亮游戏组合";
            d["MGT2 Runtime Mod"] = "Schier Built-in Mod";
            d["MGT2运行时修改器"] = "Schier Built-in Mod";
            d["Schier内置修改器"] = "Schier Built-in Mod";
            d["Schier Built-in Mod"] = "Schier Built-in Mod";

            return d;
        }

        public static void Apply(Harmony harmony)
        {
            Assembly cmAsm = FindAssembly("ConfigurationManager");
            if (cmAsm == null)
            {
                if (Plugin.Log != null)
                    Plugin.Log.LogInfo("未找到 ConfigurationManager，跳过 F1 界面汉化。");
                return;
            }

            Type cmType = cmAsm.GetType("ConfigurationManager.ConfigurationManager");
            Type entryType = cmAsm.GetType("ConfigurationManager.ConfigSettingEntry");
            Type drawerType = cmAsm.GetType("ConfigurationManager.SettingFieldDrawer");

            string[] cmMethods = new string[]
            {
                "OnGUI",
                "DrawWindowHeader",
                "DrawTips",
                "SettingsWindow",
                "DrawSinglePlugin",
                "DrawSingleSetting",
                ".ctor"
            };
            PatchTranspilers(harmony, cmType, cmMethods);
            PatchTranspilers(
                harmony,
                drawerType,
                new string[] { "DrawBoolField", "DrawKeyboardShortcut", "DrawUnknownField" });

            // Reset 按钮在嵌套方法里
            if (cmType != null)
            {
                MethodInfo[] methods = cmType.GetMethods(
                    BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
                for (int i = 0; i < methods.Length; i++)
                {
                    if (methods[i].Name.IndexOf("DefaultButton", StringComparison.Ordinal) >= 0)
                        PatchTranspiler(harmony, methods[i]);
                }
            }

            if (entryType != null)
            {
                ConstructorInfo[] ctors = entryType.GetConstructors(
                    BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
                for (int i = 0; i < ctors.Length; i++)
                {
                    if (ctors[i].GetParameters().Length >= 1)
                    {
                        harmony.Patch(
                            ctors[i],
                            null,
                            new HarmonyMethod(typeof(ConfigManagerChinese).GetMethod(
                                "PostfixConfigEntry",
                                BindingFlags.Static | BindingFlags.NonPublic)));
                    }
                }
            }

            if (Plugin.Log != null)
                Plugin.Log.LogInfo("Configuration Manager 界面汉化已启用");
        }

        private static void PatchTranspilers(Harmony harmony, Type type, string[] methodNames)
        {
            if (type == null) return;
            MethodInfo[] methods = type.GetMethods(
                BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
            for (int m = 0; m < methodNames.Length; m++)
            {
                string want = methodNames[m];
                for (int i = 0; i < methods.Length; i++)
                {
                    if (methods[i].Name == want)
                        PatchTranspiler(harmony, methods[i]);
                }

                if (want == ".ctor")
                {
                    ConstructorInfo[] ctors = type.GetConstructors(
                        BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
                    for (int i = 0; i < ctors.Length; i++)
                        PatchTranspiler(harmony, ctors[i]);
                }
            }
        }

        private static void PatchTranspiler(Harmony harmony, MethodBase method)
        {
            if (method == null) return;
            try
            {
                harmony.Patch(
                    method,
                    null,
                    null,
                    new HarmonyMethod(typeof(ConfigManagerChinese).GetMethod(
                        "TranspileStrings",
                        BindingFlags.Static | BindingFlags.Public)));
            }
            catch (Exception ex)
            {
                if (Plugin.Log != null)
                    Plugin.Log.LogWarning("汉化补丁失败 " + method.Name + ": " + ex.Message);
            }
        }

        public static IEnumerable<CodeInstruction> TranspileStrings(IEnumerable<CodeInstruction> instructions)
        {
            foreach (CodeInstruction ins in instructions)
            {
                if (ins.opcode == OpCodes.Ldstr)
                {
                    string s = ins.operand as string;
                    if (s != null)
                    {
                        string zh;
                        if (UiStrings.TryGetValue(s, out zh))
                            ins.operand = zh;
                        else if (SettingNames.TryGetValue(s, out zh))
                            ins.operand = zh;
                    }
                }
                yield return ins;
            }
        }

        private static void PostfixConfigEntry(object __instance)
        {
            if (__instance == null) return;
            try
            {
                Type t = __instance.GetType();
                while (t != null && t.Name != "SettingEntryBase")
                    t = t.BaseType;
                if (t == null) t = __instance.GetType().BaseType;

                TranslateProp(__instance, t, "DispName");
                TranslateProp(__instance, t, "Category");
                TranslateProp(__instance, t, "Description");
            }
            catch
            {
            }
        }

        private static void TranslateProp(object instance, Type type, string propName)
        {
            if (type == null) return;
            PropertyInfo prop = type.GetProperty(
                propName,
                BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
            if (prop == null || !prop.CanRead || !prop.CanWrite) return;
            object cur = prop.GetValue(instance, null);
            string s = cur as string;
            if (string.IsNullOrEmpty(s)) return;
            string zh;
            if (SettingNames.TryGetValue(s, out zh) || UiStrings.TryGetValue(s, out zh))
                prop.SetValue(instance, zh, null);
        }

        private static Assembly FindAssembly(string name)
        {
            Assembly[] asms = AppDomain.CurrentDomain.GetAssemblies();
            for (int i = 0; i < asms.Length; i++)
            {
                try
                {
                    if (asms[i].GetName().Name == name)
                        return asms[i];
                }
                catch
                {
                }
            }
            return null;
        }
    }
}

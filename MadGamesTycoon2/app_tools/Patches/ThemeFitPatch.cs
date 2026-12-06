using System;
using System.Reflection;
using HarmonyLib;
using UnityEngine;
using UnityEngine.UI;

namespace MGT2RuntimeMod.Patches
{
    /// <summary>
    /// 开发选单最佳搭配标绿（对齐 MGT2_Highlight，并修复 DLC）：
    /// - 类型/子类型：Menu_DevGame_Genre.SetData + IsGenreCombination
    /// - 主题/副主题：Menu_DevGame_Theme.SetData + IsThemesFitWithGenre
    /// DLC 不读可能已隐藏的新作菜单，而按 BUTTON_Thema 来源取母作 maingenre。
    /// </summary>
    internal static class ThemeFitPatch
    {
        private enum ThemeSource
        {
            Unknown = 0,
            DevGame = 1,
            Addon = 2,
            MmoAddon = 3
        }

        private static ThemeSource _themeSource = ThemeSource.Unknown;

        private static readonly FieldInfo ThemeThemesField = typeof(Menu_DevGame_Theme).GetField(
            "themes_", BindingFlags.Instance | BindingFlags.NonPublic);
        private static readonly FieldInfo ThemeDevGameField = typeof(Menu_DevGame_Theme).GetField(
            "mDevGame_", BindingFlags.Instance | BindingFlags.NonPublic);
        private static readonly FieldInfo ThemeAddonField = typeof(Menu_DevGame_Theme).GetField(
            "mDevAddon_", BindingFlags.Instance | BindingFlags.NonPublic);
        private static readonly FieldInfo ThemeMmoField = typeof(Menu_DevGame_Theme).GetField(
            "mDevMMOAddon_", BindingFlags.Instance | BindingFlags.NonPublic);

        private static readonly FieldInfo GenreGenresField = typeof(Menu_DevGame_Genre).GetField(
            "genres_", BindingFlags.Instance | BindingFlags.NonPublic);
        private static readonly FieldInfo GenreDevGameField = typeof(Menu_DevGame_Genre).GetField(
            "mDevGame_", BindingFlags.Instance | BindingFlags.NonPublic);

        // 记录主题菜单是从哪打开的（开主题后父菜单可能 activeSelf=false）
        public static void Prefix_DevGameThema()
        {
            _themeSource = ThemeSource.DevGame;
        }

        public static void Prefix_AddonThema()
        {
            _themeSource = ThemeSource.Addon;
        }

        public static void Prefix_MmoAddonThema()
        {
            _themeSource = ThemeSource.MmoAddon;
        }

        public static void Postfix_ThemeSetData(Menu_DevGame_Theme __instance)
        {
            ColorThemes(__instance);
        }

        public static void Postfix_ThemeInit(Menu_DevGame_Theme __instance)
        {
            ColorThemes(__instance);
        }

        public static void Postfix_ThemeSearch(Menu_DevGame_Theme __instance)
        {
            ColorThemes(__instance);
        }

        public static void Postfix_GenreSetData(Menu_DevGame_Genre __instance)
        {
            ColorGenres(__instance);
        }

        private static void ColorThemes(Menu_DevGame_Theme menu)
        {
            if (!IsEnabled()) return;
            if (menu == null || menu.uiObjects == null || menu.uiObjects.Length == 0 || menu.uiObjects[0] == null)
                return;

            try
            {
                themes themesData = ThemeThemesField != null
                    ? ThemeThemesField.GetValue(menu) as themes
                    : null;
                if (themesData == null) return;

                int genre = ResolveThemeMainGenre(menu);
                if (genre < 0) return;

                Transform root = menu.uiObjects[0].transform;
                int count = root.childCount;
                for (int i = 0; i < count; i++)
                {
                    GameObject go = root.GetChild(i).gameObject;
                    if (go == null) continue;

                    Item_DevGame_Theme item = go.GetComponent<Item_DevGame_Theme>();
                    if (item == null) continue;

                    if (!themesData.IsThemesFitWithGenre(item.myID, genre))
                        continue;

                    Image img = go.GetComponent<Image>();
                    if (img != null)
                        img.color = Color.green;
                }
            }
            catch (Exception ex)
            {
                if (Plugin.Log != null)
                    Plugin.Log.LogWarning("主题高亮失败：" + ex.Message);
            }
        }

        private static void ColorGenres(Menu_DevGame_Genre menu)
        {
            if (!IsEnabled()) return;
            if (menu == null || menu.uiObjects == null || menu.uiObjects.Length == 0 || menu.uiObjects[0] == null)
                return;

            try
            {
                genres genresData = GenreGenresField != null
                    ? GenreGenresField.GetValue(menu) as genres
                    : null;
                Menu_DevGame dev = GenreDevGameField != null
                    ? GenreDevGameField.GetValue(menu) as Menu_DevGame
                    : null;
                if (genresData == null || dev == null) return;
                if (dev.g_GameMainGenre < 0) return;

                Transform root = menu.uiObjects[0].transform;
                int count = root.childCount;
                for (int i = 0; i < count; i++)
                {
                    GameObject go = root.GetChild(i).gameObject;
                    if (go == null) continue;

                    Item_DevGame_Genre item = go.GetComponent<Item_DevGame_Genre>();
                    if (item == null) continue;

                    // 与 MGT2_Highlight 相同：主类型已选时，可搭配的子类型标绿
                    if (!genresData.IsGenreCombination(dev.g_GameMainGenre, item.myID))
                        continue;

                    Image img = go.GetComponent<Image>();
                    if (img != null)
                        img.color = Color.green;
                }
            }
            catch (Exception ex)
            {
                if (Plugin.Log != null)
                    Plugin.Log.LogWarning("类型高亮失败：" + ex.Message);
            }
        }

        private static int ResolveThemeMainGenre(Menu_DevGame_Theme menu)
        {
            Menu_DevGame dev = ThemeDevGameField != null
                ? ThemeDevGameField.GetValue(menu) as Menu_DevGame
                : null;
            Menu_Dev_AddonDo addon = ThemeAddonField != null
                ? ThemeAddonField.GetValue(menu) as Menu_Dev_AddonDo
                : null;
            Menu_Dev_MMOAddon mmo = ThemeMmoField != null
                ? ThemeMmoField.GetValue(menu) as Menu_Dev_MMOAddon
                : null;

            // 1) 以打开主题菜单时的来源为准（开主题后父菜单可能已隐藏）
            if (_themeSource == ThemeSource.Addon && addon != null && addon.gS_ != null)
                return addon.gS_.maingenre;
            if (_themeSource == ThemeSource.MmoAddon && mmo != null && mmo.gS_ != null)
                return mmo.gS_.maingenre;
            if (_themeSource == ThemeSource.DevGame && dev != null)
                return dev.g_GameMainGenre;

            // 2) 来源未知：看父菜单是否还在层级中激活（比 activeSelf 更稳）
            try
            {
                if (addon != null && addon.gS_ != null && addon.gameObject != null
                    && addon.gameObject.activeInHierarchy)
                    return addon.gS_.maingenre;
                if (mmo != null && mmo.gS_ != null && mmo.gameObject != null
                    && mmo.gameObject.activeInHierarchy)
                    return mmo.gS_.maingenre;
            }
            catch
            {
            }

            if (dev != null && dev.g_GameMainGenre >= 0)
                return dev.g_GameMainGenre;
            if (addon != null && addon.gS_ != null)
                return addon.gS_.maingenre;
            if (mmo != null && mmo.gS_ != null)
                return mmo.gS_.maingenre;

            return -1;
        }

        private static bool IsEnabled()
        {
            return Plugin.ThemeFitHighlightEnabled != null && Plugin.ThemeFitHighlightEnabled.Value;
        }

        /// <summary>保证排在其它高亮插件 Postfix 之后执行。</summary>
        public static HarmonyMethod Late(string methodName)
        {
            HarmonyMethod hm = new HarmonyMethod(typeof(ThemeFitPatch).GetMethod(
                methodName,
                BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic));
            hm.priority = Priority.Last;
            return hm;
        }
    }
}

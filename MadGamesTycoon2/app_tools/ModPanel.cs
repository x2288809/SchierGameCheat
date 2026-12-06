using System;
using System.Collections.Generic;
using MGT2RuntimeMod.Patches;
using UnityEngine;

namespace MGT2RuntimeMod
{
    /// <summary>
    /// F7 统一修改器窗口：常用 / 发售热度 / 游戏制作。
    /// </summary>
    internal static class ModPanel
    {
        private const int TabBasic = 0;
        private const int TabHype = 1;
        private const int TabDevPoints = 2;

        private static Rect _windowRect = new Rect(50f, 40f, 680f, 600f);
        private static int _tab;
        private static Vector2 _hypeScroll;
        private static Vector2 _devScroll;

        private static string _yearInput = "";
        private static string _monthInput = "";
        private static string _weekInput = "";
        private static string _lagerMultInput = "100";
        private static string _serverMultInput = "100";
        private static string _workSpeedMultInput = "10";
        private static string _hypeInput = "200";
        private static string _gpInput = "10000";
        private static string _gfxInput = "10000";
        private static string _sndInput = "10000";
        private static string _techInput = "10000";
        private static string _revGpInput = "99";
        private static string _revGfxInput = "99";
        private static string _revSndInput = "99";
        private static string _revCtrlInput = "99";
        private static string _revTotalInput = "99";

        private static Texture2D _windowTex;
        private static Texture2D _buttonTex;
        private static Texture2D _buttonOnTex;
        private static GUIStyle _windowStyle;
        private static GUIStyle _tabStyle;
        private static bool _stylesReady;

        private struct HypeItem
        {
            public string Kind;
            public string Name;
            public float Current;
            public gameScript Game;
            public platformScript Platform;
        }

        public static void Draw()
        {
            if (Plugin.ModPanelVisible == null || !Plugin.ModPanelVisible.Value)
                return;

            try
            {
                EnsureStyles();
                if (_windowStyle == null)
                    return;

                Color oldBg = GUI.backgroundColor;
                GUI.backgroundColor = Color.white;
                _windowRect = GUI.Window(
                    583201,
                    _windowRect,
                    new GUI.WindowFunction(DrawWindowSafe),
                    "Schier Built-in Mod",
                    _windowStyle);
                GUI.backgroundColor = oldBg;

                // 不关 EventSystem（关了会让游戏 UI 狂抛空引用）。
                // 鼠标在窗口上时清输入轴，减少点穿。
                Vector2 mouseGui = new Vector2(
                    Input.mousePosition.x,
                    Screen.height - Input.mousePosition.y);
                if (_windowRect.Contains(mouseGui))
                    Input.ResetInputAxes();
            }
            catch (Exception ex)
            {
                if (Plugin.Log != null)
                    Plugin.Log.LogWarning("ModPanel.Draw：" + ex.GetType().Name + ": " + ex.Message);
            }
        }

        private static void DrawWindowSafe(int id)
        {
            try
            {
                DrawWindow(id);
            }
            catch (Exception ex)
            {
                GUILayout.Label("面板绘制异常：" + ex.Message);
                if (Plugin.Log != null)
                    Plugin.Log.LogWarning("ModPanel.DrawWindow：" + ex.GetType().Name + ": " + ex.Message);
            }
        }

        public static void OnOpened()
        {
            SyncBasicFromConfig();
            SyncHypeFromConfig();
            _tab = TabBasic;
        }

        public static void OnClosed()
        {
        }

        private static void EnsureStyles()
        {
            if (_stylesReady && _windowTex != null && _windowStyle != null) return;
            if (GUI.skin == null) return;

            _windowTex = MakeTex(new Color(0.16f, 0.17f, 0.2f, 1f));
            _buttonTex = MakeTex(new Color(0.28f, 0.3f, 0.36f, 1f));
            _buttonOnTex = MakeTex(new Color(0.35f, 0.55f, 0.85f, 1f));

            _windowStyle = new GUIStyle(GUI.skin.window);
            SetBg(_windowStyle, _windowTex);
            _windowStyle.padding = new RectOffset(12, 12, 28, 12);
            _windowStyle.border = new RectOffset(6, 6, 6, 6);

            _tabStyle = new GUIStyle(GUI.skin.button);
            _stylesReady = true;
        }

        private static void SetBg(GUIStyle style, Texture2D tex)
        {
            style.normal.background = tex;
            style.onNormal.background = tex;
            style.hover.background = tex;
            style.onHover.background = tex;
            style.active.background = tex;
            style.onActive.background = tex;
            style.focused.background = tex;
            style.onFocused.background = tex;
        }

        private static Texture2D MakeTex(Color color)
        {
            Texture2D tex = new Texture2D(1, 1, TextureFormat.RGBA32, false);
            tex.SetPixel(0, 0, color);
            tex.Apply(false, true);
            return tex;
        }

        private static void DrawWindow(int id)
        {
            // 窗口内容区再铺一层不透明底，避免皮肤半透明
            if (_windowTex != null)
            {
                Rect inner = new Rect(4f, 22f, _windowRect.width - 8f, _windowRect.height - 26f);
                GUI.DrawTexture(inner, _windowTex, ScaleMode.StretchToFill);
            }

            GUILayout.BeginHorizontal();
            if (TabButton("常用", _tab == TabBasic))
                _tab = TabBasic;
            if (TabButton("发售热度", _tab == TabHype))
                _tab = TabHype;
            if (TabButton("游戏制作", _tab == TabDevPoints))
                _tab = TabDevPoints;
            GUILayout.EndHorizontal();

            GUILayout.Space(6f);

            if (_tab == TabBasic)
                DrawBasicTab();
            else if (_tab == TabHype)
                DrawHypeTab();
            else
                DrawDevPointsTab();

            GUILayout.FlexibleSpace();
            GUILayout.BeginHorizontal();
            if (GUILayout.Button("关闭", GUILayout.Height(28f)))
            {
                Plugin.ModPanelVisible.Value = false;
                OnClosed();
            }
            GUILayout.EndHorizontal();

            GUI.DragWindow(new Rect(0f, 0f, 10000f, 20f));
        }

        private static bool TabButton(string label, bool selected)
        {
            GUIStyle style = _tabStyle != null ? new GUIStyle(_tabStyle) : new GUIStyle(GUI.skin.button);
            if (_buttonTex != null)
            {
                style.normal.background = selected ? _buttonOnTex : _buttonTex;
                style.hover.background = _buttonOnTex;
                style.active.background = _buttonOnTex;
            }
            return GUILayout.Button(label, style, GUILayout.Height(28f));
        }

        private static void DrawBasicTab()
        {
            mainScript ms = null;
            try { ms = UnityEngine.Object.FindObjectOfType<mainScript>(); }
            catch { }
            string now = ms != null
                ? string.Format("当前游戏时间：{0}.{1} 第{2}周", ms.year, ms.month, ms.week)
                : "当前游戏时间：（未开档）";
            GUILayout.Label(now);

            GUILayout.Space(8f);
            GUILayout.Label("时间锁定");
            bool lockOn = Plugin.LockTimeEnabled.Value;
            bool lockNext = GUILayout.Toggle(
                lockOn,
                "启用时间锁定（热键 F8；日历不前进）");
            if (lockNext != lockOn)
            {
                if (lockNext && Plugin.Instance != null)
                    Plugin.Instance.ToggleTimeLock();
                else if (Plugin.Instance != null && lockOn)
                    Plugin.Instance.ToggleTimeLock();
                else
                    Plugin.LockTimeEnabled.Value = false;
            }

            Plugin.EventLockEnabled.Value = GUILayout.Toggle(
                Plugin.EventLockEnabled.Value,
                "事件锁（时间锁定时挡全球/趋势/研发随机事件，默认开）");

            Plugin.CaptureDateOnEnable.Value = GUILayout.Toggle(
                Plugin.CaptureDateOnEnable.Value,
                "开启锁定时抓取当前日期");

            GUILayout.BeginHorizontal();
            GUILayout.Label("锁定年份", GUILayout.Width(70f));
            _yearInput = GUILayout.TextField(_yearInput, GUILayout.Width(70f));
            GUILayout.Label("月份", GUILayout.Width(40f));
            _monthInput = GUILayout.TextField(_monthInput, GUILayout.Width(40f));
            GUILayout.Label("周", GUILayout.Width(24f));
            _weekInput = GUILayout.TextField(_weekInput, GUILayout.Width(40f));
            if (GUILayout.Button("应用日期", GUILayout.Width(80f)))
                ApplyLockedDateInputs();
            if (GUILayout.Button("同步当前", GUILayout.Width(80f)))
            {
                if (Plugin.Instance != null)
                    Plugin.Instance.PauseAndSyncLockedDate();
                SyncBasicFromConfig();
            }
            GUILayout.EndHorizontal();

            GUILayout.Space(12f);
            GUILayout.Label("研发速度");
            bool workOn = Plugin.WorkSpeedEnabled.Value;
            bool workNext = GUILayout.Toggle(workOn, "启用速度修改（默认开，×10）");
            if (workNext != workOn)
                Plugin.WorkSpeedEnabled.Value = workNext;

            GUILayout.BeginHorizontal();
            GUILayout.Label("速度倍率", GUILayout.Width(70f));
            _workSpeedMultInput = GUILayout.TextField(_workSpeedMultInput, GUILayout.Width(70f));
            if (GUILayout.Button("应用倍率", GUILayout.Width(80f)))
                ApplyWorkSpeedMultiplierInput();
            GUILayout.EndHorizontal();
            GUILayout.Label("影响员工开发、研究等任务推进速度。1=原版。");

            GUILayout.Space(12f);
            GUILayout.Label("开发高亮");
            Plugin.ThemeFitHighlightEnabled.Value = GUILayout.Toggle(
                Plugin.ThemeFitHighlightEnabled.Value,
                "最佳搭配标绿：类型/子类型、主题/副主题（DLC 按母作，默认开）");

            GUILayout.Space(12f);
            GUILayout.Label("储藏室容量");
            bool lagerOn = Plugin.LagerCapEnabled.Value;
            bool lagerNext = GUILayout.Toggle(lagerOn, "启用容量修改");
            if (lagerNext != lagerOn)
                Plugin.LagerCapEnabled.Value = lagerNext;

            GUILayout.BeginHorizontal();
            GUILayout.Label("容量倍率", GUILayout.Width(70f));
            _lagerMultInput = GUILayout.TextField(_lagerMultInput, GUILayout.Width(70f));
            if (GUILayout.Button("应用倍率", GUILayout.Width(80f)))
                ApplyLagerMultiplierInput();
            GUILayout.EndHorizontal();

            GUILayout.Space(12f);
            GUILayout.Label("服务器容量");
            bool serverOn = Plugin.ServerCapEnabled.Value;
            bool serverNext = GUILayout.Toggle(serverOn, "启用容量修改（默认开，×100）");
            if (serverNext != serverOn)
                Plugin.ServerCapEnabled.Value = serverNext;

            GUILayout.BeginHorizontal();
            GUILayout.Label("容量倍率", GUILayout.Width(70f));
            _serverMultInput = GUILayout.TextField(_serverMultInput, GUILayout.Width(70f));
            if (GUILayout.Button("应用倍率", GUILayout.Width(80f)))
                ApplyServerMultiplierInput();
            GUILayout.EndHorizontal();
            GUILayout.Label("1=原版；改完会立即重算。");
        }

        private static void DrawHypeTab()
        {
            float target = ParseHypeInput();

            GUILayout.BeginHorizontal();
            GUILayout.Label("设置热度为：", GUILayout.Width(90f));
            _hypeInput = GUILayout.TextField(_hypeInput, GUILayout.Width(60f));
            GUILayout.Label("（0-999）", GUILayout.Width(70f));
            if (GUILayout.Button("全部制作中", GUILayout.Width(90f)))
                ApplyToList(Collect(true, false), target);
            if (GUILayout.Button("全部发售中", GUILayout.Width(90f)))
                ApplyToList(Collect(false, true), target);
            if (GUILayout.Button("全部", GUILayout.Width(50f)))
                ApplyToList(Collect(true, true), target);
            GUILayout.EndHorizontal();

            GUILayout.Space(6f);
            _hypeScroll = GUILayout.BeginScrollView(_hypeScroll);

            DrawHypeSection("正在制作", Collect(true, false), target);
            GUILayout.Space(8f);
            DrawHypeSection("正在发售", Collect(false, true), target);

            GUILayout.EndScrollView();

            if (GUILayout.Button("刷新列表", GUILayout.Width(100f)))
            {
                if (Plugin.Log != null)
                    Plugin.Log.LogInfo("热度列表已刷新");
            }
        }

        private static void DrawDevPointsTab()
        {
            GUILayout.Label("开发点数（仅正在制作的自有游戏）");
            GUILayout.BeginHorizontal();
            GUILayout.Label("玩法", GUILayout.Width(32f));
            _gpInput = GUILayout.TextField(_gpInput, GUILayout.Width(70f));
            GUILayout.Label("画面", GUILayout.Width(32f));
            _gfxInput = GUILayout.TextField(_gfxInput, GUILayout.Width(70f));
            GUILayout.Label("音效", GUILayout.Width(32f));
            _sndInput = GUILayout.TextField(_sndInput, GUILayout.Width(70f));
            GUILayout.Label("技术", GUILayout.Width(32f));
            _techInput = GUILayout.TextField(_techInput, GUILayout.Width(70f));
            if (GUILayout.Button("全部应用点数", GUILayout.Width(100f)))
                ApplyDevPointsToAll(CollectInDevGames());
            GUILayout.EndHorizontal();

            GUILayout.Space(8f);
            GUILayout.Label("媒体评价（1-100；修改后会锁定，发售重算时仍保留）");
            GUILayout.BeginHorizontal();
            GUILayout.Label("玩法", GUILayout.Width(32f));
            _revGpInput = GUILayout.TextField(_revGpInput, GUILayout.Width(40f));
            GUILayout.Label("画面", GUILayout.Width(32f));
            _revGfxInput = GUILayout.TextField(_revGfxInput, GUILayout.Width(40f));
            GUILayout.Label("音效", GUILayout.Width(32f));
            _revSndInput = GUILayout.TextField(_revSndInput, GUILayout.Width(40f));
            GUILayout.Label("操控", GUILayout.Width(32f));
            _revCtrlInput = GUILayout.TextField(_revCtrlInput, GUILayout.Width(40f));
            GUILayout.Label("总分", GUILayout.Width(32f));
            _revTotalInput = GUILayout.TextField(_revTotalInput, GUILayout.Width(40f));
            if (GUILayout.Button("全部应用评价", GUILayout.Width(100f)))
                ApplyReviewsToAll(CollectInDevGames());
            GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            if (GUILayout.Button("总分填到四项", GUILayout.Width(100f)))
                FillReviewCatsFromTotal();
            if (GUILayout.Button("从当前评价填入", GUILayout.Width(120f)))
                FillReviewInputsFromFirst(CollectInDevGames());
            GUILayout.EndHorizontal();
            GUILayout.Label("提示：开发中评价常为 0；在此修改并应用后会锁定，发售结算时仍保留。");

            GUILayout.Space(6f);
            List<gameScript> games = CollectInDevGames();
            _devScroll = GUILayout.BeginScrollView(_devScroll);
            GUILayout.Label(string.Format("正在制作（{0}）", games.Count));
            if (games.Count == 0)
            {
                GUILayout.Label("  （无）");
            }
            else
            {
                for (int i = 0; i < games.Count; i++)
                {
                    gameScript g = games[i];
                    if (g == null) continue;
                    GUILayout.BeginVertical(GUI.skin.box);
                    GUILayout.BeginHorizontal();
                    string lockTag = ReviewLockPatch.IsLocked(g) ? " [评价已锁]" : "";
                    GUILayout.Label(SafeGameName(g) + lockTag, GUILayout.ExpandWidth(true));
                    if (GUILayout.Button("应用点数", GUILayout.Width(70f)))
                        ApplyDevPoints(g);
                    if (GUILayout.Button("应用评价", GUILayout.Width(70f)))
                        ApplyReviews(g);
                    if (ReviewLockPatch.IsLocked(g) && GUILayout.Button("解锁", GUILayout.Width(50f)))
                    {
                        ReviewLockPatch.Unlock(g);
                        if (Plugin.Log != null)
                            Plugin.Log.LogInfo("已解锁评价锁定：" + SafeGameName(g));
                    }
                    GUILayout.EndHorizontal();
                    GUILayout.Label(string.Format(
                        "点数  玩法 {0:0.#}  |  画面 {1:0.#}  |  音效 {2:0.#}  |  技术 {3:0.#}",
                        g.points_gameplay,
                        g.points_grafik,
                        g.points_sound,
                        g.points_technik));
                    GUILayout.Label(string.Format(
                        "评价  玩法 {0}  |  画面 {1}  |  音效 {2}  |  操控 {3}  |  总分 {4}",
                        g.reviewGameplay,
                        g.reviewGrafik,
                        g.reviewSound,
                        g.reviewSteuerung,
                        g.reviewTotal));
                    GUILayout.EndVertical();
                    GUILayout.Space(4f);
                }
            }
            GUILayout.EndScrollView();

            if (GUILayout.Button("刷新列表", GUILayout.Width(100f)))
            {
                if (Plugin.Log != null)
                    Plugin.Log.LogInfo("游戏制作列表已刷新");
            }
        }

        private static void DrawHypeSection(string title, List<HypeItem> items, float target)
        {
            GUILayout.Label(string.Format("{0}（{1}）", title, items.Count));
            if (items.Count == 0)
            {
                GUILayout.Label("  （无）");
                return;
            }

            for (int i = 0; i < items.Count; i++)
            {
                HypeItem item = items[i];
                GUILayout.BeginHorizontal();
                GUILayout.Label(
                    string.Format("[{0}] {1}  |  当前 {2:0.#}", item.Kind, item.Name, item.Current),
                    GUILayout.ExpandWidth(true));
                if (GUILayout.Button("设置", GUILayout.Width(50f)))
                    SetHype(item, target);
                GUILayout.EndHorizontal();
            }
        }

        private static void ApplyLockedDateInputs()
        {
            int y, m, w;
            if (int.TryParse(_yearInput, out y))
                Plugin.LockedYear.Value = y;
            if (int.TryParse(_monthInput, out m))
                Plugin.LockedMonth.Value = Mathf.Clamp(m, 1, 12);
            if (int.TryParse(_weekInput, out w))
                Plugin.LockedWeek.Value = Mathf.Clamp(w, 1, 5);
            SyncBasicFromConfig();
            if (Plugin.Log != null)
            {
                Plugin.Log.LogInfo(string.Format(
                    "锁定日期已设为：{0}.{1} 第{2}周",
                    Plugin.LockedYear.Value,
                    Plugin.LockedMonth.Value,
                    Plugin.LockedWeek.Value));
            }
        }

        private static void ApplyLagerMultiplierInput()
        {
            int mult;
            if (!int.TryParse(_lagerMultInput, out mult) || mult < 1)
                mult = 1;
            Plugin.LagerCapMultiplier.Value = mult;
            _lagerMultInput = Plugin.LagerCapMultiplier.Value.ToString();
        }

        private static void ApplyServerMultiplierInput()
        {
            int mult;
            if (!int.TryParse(_serverMultInput, out mult) || mult < 1)
                mult = 1;
            Plugin.ServerCapMultiplier.Value = mult;
            _serverMultInput = Plugin.ServerCapMultiplier.Value.ToString();
        }

        private static void ApplyWorkSpeedMultiplierInput()
        {
            float mult;
            if (!float.TryParse(_workSpeedMultInput, out mult) || mult <= 0f)
                mult = 1f;
            if (mult > 1000f) mult = 1000f;
            Plugin.WorkSpeedMultiplier.Value = mult;
            _workSpeedMultInput = FormatFloat(Plugin.WorkSpeedMultiplier.Value);
            if (Plugin.Log != null)
                Plugin.Log.LogInfo("研发速度倍率已设为 ×" + _workSpeedMultInput);
        }

        private static string FormatFloat(float v)
        {
            if (Mathf.Approximately(v, Mathf.Round(v)))
                return Mathf.RoundToInt(v).ToString();
            return v.ToString("0.##");
        }

        public static void SyncBasicFromConfig()
        {
            if (Plugin.LockedYear != null)
                _yearInput = Plugin.LockedYear.Value.ToString();
            if (Plugin.LockedMonth != null)
                _monthInput = Plugin.LockedMonth.Value.ToString();
            if (Plugin.LockedWeek != null)
                _weekInput = Plugin.LockedWeek.Value.ToString();
            if (Plugin.LagerCapMultiplier != null)
                _lagerMultInput = Plugin.LagerCapMultiplier.Value.ToString();
            if (Plugin.ServerCapMultiplier != null)
                _serverMultInput = Plugin.ServerCapMultiplier.Value.ToString();
            if (Plugin.WorkSpeedMultiplier != null)
                _workSpeedMultInput = FormatFloat(Plugin.WorkSpeedMultiplier.Value);
        }

        public static void SyncHypeFromConfig()
        {
            if (Plugin.HypeValue != null)
                _hypeInput = Plugin.HypeValue.Value.ToString();
        }

        private static List<gameScript> CollectInDevGames()
        {
            List<gameScript> list = new List<gameScript>();
            try
            {
                mainScript ms = UnityEngine.Object.FindObjectOfType<mainScript>();
                if (ms == null || ms.games_ == null || ms.games_.arrayGamesScripts == null)
                    return list;

                gameScript[] arr = ms.games_.arrayGamesScripts;
                for (int i = 0; i < arr.Length; i++)
                {
                    gameScript g = arr[i];
                    if (g == null || g.mS_ == null) continue;
                    if (!g.inDevelopment) continue;
                    if (!SafeIsMyGame(g)) continue;
                    list.Add(g);
                }
            }
            catch (Exception ex)
            {
                if (Plugin.Log != null)
                    Plugin.Log.LogWarning("收集制作中游戏失败：" + ex.Message);
            }
            return list;
        }

        private static bool SafeIsMyGame(gameScript g)
        {
            try
            {
                if (g == null || g.mS_ == null) return false;
                return g.IsMyGame();
            }
            catch
            {
                return false;
            }
        }

        private static void ApplyDevPointsToAll(List<gameScript> games)
        {
            int n = 0;
            for (int i = 0; i < games.Count; i++)
            {
                if (games[i] == null) continue;
                ApplyDevPoints(games[i]);
                n++;
            }
            if (Plugin.Log != null)
                Plugin.Log.LogInfo(string.Format("已为 {0} 款开发中游戏设置点数", n));
        }

        private static void ApplyDevPoints(gameScript g)
        {
            if (g == null) return;
            g.points_gameplay = ParseDevPoint(_gpInput);
            g.points_grafik = ParseDevPoint(_gfxInput);
            g.points_sound = ParseDevPoint(_sndInput);
            g.points_technik = ParseDevPoint(_techInput);
            if (Plugin.Log != null)
            {
                Plugin.Log.LogInfo(string.Format(
                    "已设置 [{0}] 玩法={1:0.#} 画面={2:0.#} 音效={3:0.#} 技术={4:0.#}",
                    SafeGameName(g),
                    g.points_gameplay,
                    g.points_grafik,
                    g.points_sound,
                    g.points_technik));
            }
        }

        private static float ParseDevPoint(string input)
        {
            float v;
            if (!float.TryParse(input, out v))
                return 0f;
            if (v < 0f) return 0f;
            if (v > 999999f) return 999999f;
            return v;
        }

        private static void FillReviewCatsFromTotal()
        {
            string t = _revTotalInput;
            _revGpInput = t;
            _revGfxInput = t;
            _revSndInput = t;
            _revCtrlInput = t;
        }

        private static void ApplyReviewsToAll(List<gameScript> games)
        {
            int n = 0;
            for (int i = 0; i < games.Count; i++)
            {
                if (games[i] == null) continue;
                ApplyReviews(games[i]);
                n++;
            }
            if (Plugin.Log != null)
                Plugin.Log.LogInfo(string.Format("已为 {0} 款开发中游戏设置评价", n));
        }

        private static void ApplyReviews(gameScript g)
        {
            if (g == null) return;
            ReviewLockPatch.Snapshot snap = new ReviewLockPatch.Snapshot();
            snap.Gameplay = ParseReview(_revGpInput);
            snap.Grafik = ParseReview(_revGfxInput);
            snap.Sound = ParseReview(_revSndInput);
            snap.Steuerung = ParseReview(_revCtrlInput);
            snap.Total = ParseReview(_revTotalInput);
            ReviewLockPatch.ApplySnapshot(g, snap);
            ReviewLockPatch.Lock(g, snap);
            // CalcReview 会写入发售日期；制作中保持 0，避免其它系统误判已发售而空引用
            if (g.inDevelopment)
            {
                g.date_month = 0;
                g.date_year = 0;
            }
            if (Plugin.Log != null)
            {
                Plugin.Log.LogInfo(string.Format(
                    "已设置评价 [{0}] 玩法={1} 画面={2} 音效={3} 操控={4} 总分={5}（已锁定）",
                    SafeGameName(g),
                    snap.Gameplay,
                    snap.Grafik,
                    snap.Sound,
                    snap.Steuerung,
                    snap.Total));
            }
        }

        private static void FillReviewInputsFromFirst(List<gameScript> games)
        {
            if (games == null || games.Count == 0 || games[0] == null) return;
            gameScript g = games[0];
            _revGpInput = g.reviewGameplay.ToString();
            _revGfxInput = g.reviewGrafik.ToString();
            _revSndInput = g.reviewSound.ToString();
            _revCtrlInput = g.reviewSteuerung.ToString();
            _revTotalInput = g.reviewTotal.ToString();
        }

        private static int ParseReview(string input)
        {
            int v;
            if (!int.TryParse(input, out v))
                return 0;
            if (v < 0) return 0;
            if (v > 100) return 100;
            return v;
        }

        private static List<HypeItem> Collect(bool inDev, bool onMarket)
        {
            List<HypeItem> list = new List<HypeItem>();
            mainScript ms = UnityEngine.Object.FindObjectOfType<mainScript>();
            if (ms == null) return list;
            CollectGames(ms, inDev, onMarket, list);
            CollectPlatforms(ms, inDev, onMarket, list);
            return list;
        }

        private static void CollectGames(mainScript ms, bool inDev, bool onMarket, List<HypeItem> list)
        {
            if (ms.games_ == null || ms.games_.arrayGamesScripts == null) return;
            gameScript[] arr = ms.games_.arrayGamesScripts;
            for (int i = 0; i < arr.Length; i++)
            {
                gameScript g = arr[i];
                if (g == null || g.mS_ == null || !SafeIsMyGame(g)) continue;

                bool match = false;
                if (inDev && g.inDevelopment) match = true;
                if (onMarket && g.isOnMarket) match = true;
                if (!match || ContainsGame(list, g)) continue;

                HypeItem item = new HypeItem();
                item.Kind = "游戏";
                item.Name = SafeGameName(g);
                item.Current = g.hype;
                item.Game = g;
                list.Add(item);
            }
        }

        private static void CollectPlatforms(mainScript ms, bool inDev, bool onMarket, List<HypeItem> list)
        {
            if (ms.arrayPlatformsScripts == null) return;
            platformScript[] arr = ms.arrayPlatformsScripts;
            for (int i = 0; i < arr.Length; i++)
            {
                platformScript p = arr[i];
                if (p == null || p.ownerID != ms.myID) continue;

                bool isDev = !p.isUnlocked && !p.vomMarktGenommen;
                bool isMarket = p.isUnlocked && !p.vomMarktGenommen;
                bool match = false;
                if (inDev && isDev) match = true;
                if (onMarket && isMarket) match = true;
                if (!match || ContainsPlatform(list, p)) continue;

                HypeItem item = new HypeItem();
                item.Kind = "游戏机";
                item.Name = SafePlatformName(p);
                item.Current = p.hype;
                item.Platform = p;
                list.Add(item);
            }
        }

        private static bool ContainsGame(List<HypeItem> list, gameScript g)
        {
            for (int i = 0; i < list.Count; i++)
            {
                if (list[i].Game == g) return true;
            }
            return false;
        }

        private static bool ContainsPlatform(List<HypeItem> list, platformScript p)
        {
            for (int i = 0; i < list.Count; i++)
            {
                if (list[i].Platform == p) return true;
            }
            return false;
        }

        private static void ApplyToList(List<HypeItem> items, float target)
        {
            int n = 0;
            for (int i = 0; i < items.Count; i++)
            {
                SetHype(items[i], target);
                n++;
            }
            if (Plugin.Log != null)
                Plugin.Log.LogInfo(string.Format("已为 {0} 项设置热度 {1:0.#}", n, ClampHype(target)));
        }

        private static void SetHype(HypeItem item, float target)
        {
            float v = ClampHype(target);
            if (item.Game != null)
                item.Game.hype = v;
            if (item.Platform != null)
                item.Platform.hype = v;
            if (Plugin.HypeValue != null)
                Plugin.HypeValue.Value = Mathf.RoundToInt(v);
        }

        private static float ParseHypeInput()
        {
            float v;
            if (!float.TryParse(_hypeInput, out v))
            {
                if (Plugin.HypeValue != null)
                    return Plugin.HypeValue.Value;
                return 200f;
            }
            return ClampHype(v);
        }

        private static float ClampHype(float v)
        {
            if (v < 0f) return 0f;
            if (v > 999f) return 999f;
            return v;
        }

        private static string SafeGameName(gameScript g)
        {
            try
            {
                string n = g.GetNameSimple();
                if (!string.IsNullOrEmpty(n)) return n;
            }
            catch
            {
            }
            if (!string.IsNullOrEmpty(g.myName)) return g.myName;
            return "(未命名游戏)";
        }

        private static string SafePlatformName(platformScript p)
        {
            try
            {
                string n = p.GetName();
                if (!string.IsNullOrEmpty(n)) return n;
            }
            catch
            {
            }
            if (!string.IsNullOrEmpty(p.myName)) return p.myName;
            return "(未命名游戏机)";
        }
    }
}

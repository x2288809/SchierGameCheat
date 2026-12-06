namespace MGT2RuntimeMod.Patches
{
    /// <summary>
    /// 时间锁定 + 事件锁均开启时：挡全球随机事件、趋势切换、研发随机事件。
    /// 销量/榜单等周结算仍会执行。
    /// </summary>
    internal static class EventLockPatch
    {
        private static bool ShouldBlock()
        {
            return Plugin.LockTimeEnabled != null
                && Plugin.LockTimeEnabled.Value
                && Plugin.EventLockEnabled != null
                && Plugin.EventLockEnabled.Value;
        }

        public static bool Prefix_UpdateGlobalEvent()
        {
            return !ShouldBlock();
        }

        public static bool Prefix_UpdateTrend()
        {
            return !ShouldBlock();
        }

        public static bool Prefix_ShowTrendNews()
        {
            return !ShouldBlock();
        }

        public static bool Prefix_RandomEventGlobalInit()
        {
            return !ShouldBlock();
        }

        public static bool Prefix_RandomEventDevInit()
        {
            return !ShouldBlock();
        }
    }
}

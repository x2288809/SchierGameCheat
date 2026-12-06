namespace MGT2RuntimeMod.Patches
{
    /// <summary>
    /// 在 UpdateTime 末尾把日历写回锁定值。
    /// 周结算仍会执行（销售、工资等）；全球/趋势等事件由 EventLockPatch 同步阻挡。
    /// </summary>
    internal static class TimeLockPatch
    {
        public static void Postfix(mainScript __instance)
        {
            if (__instance == null) return;
            if (Plugin.LockTimeEnabled == null || !Plugin.LockTimeEnabled.Value) return;

            Plugin.EnsureCapturedDate(__instance);

            __instance.year = Plugin.LockedYear.Value;
            __instance.month = Plugin.LockedMonth.Value;
            __instance.week = Plugin.LockedWeek.Value;
        }
    }
}

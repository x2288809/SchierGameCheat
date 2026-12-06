namespace MGT2RuntimeMod.Patches
{
    /// <summary>
    /// 员工工作速度倍率：作用于开发/研究等所有走 GetWorkSpeed 的项目进度。
    /// </summary>
    internal static class WorkSpeedPatch
    {
        public static void Postfix_GetWorkSpeed(ref float __result)
        {
            if (Plugin.WorkSpeedEnabled == null || !Plugin.WorkSpeedEnabled.Value)
                return;

            float mult = Plugin.WorkSpeedMultiplier != null
                ? Plugin.WorkSpeedMultiplier.Value
                : 1f;
            if (mult <= 0f || mult == 1f)
                return;

            __result *= mult;
        }
    }
}

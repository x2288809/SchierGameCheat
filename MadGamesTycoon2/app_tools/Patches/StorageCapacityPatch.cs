using System;
using System.Reflection;

namespace MGT2RuntimeMod.Patches
{
    /// <summary>
    /// UpdateListInventar 算出容量后，按配置倍率放大储藏室 / 服务器容量。
    /// </summary>
    internal static class StorageCapacityPatch
    {
        public const int RoomTypLager = 9;
        public const int RoomTypServer = 15;

        private static readonly FieldInfo LagerplatzField = typeof(roomScript).GetField(
            "lagerplatz",
            BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);

        private static readonly FieldInfo ServerplatzField = typeof(roomScript).GetField(
            "serverplatz",
            BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);

        public static void Postfix(roomScript __instance)
        {
            if (__instance == null) return;
            ApplyLager(__instance);
            ApplyServer(__instance);
        }

        private static void ApplyLager(roomScript room)
        {
            if (Plugin.LagerCapEnabled == null || !Plugin.LagerCapEnabled.Value) return;
            if (room.typ != RoomTypLager) return;
            if (LagerplatzField == null) return;

            int mult = Plugin.LagerCapMultiplier != null ? Plugin.LagerCapMultiplier.Value : 1;
            if (mult <= 1) return;

            long current = (long)LagerplatzField.GetValue(room);
            LagerplatzField.SetValue(room, current * mult);
        }

        private static void ApplyServer(roomScript room)
        {
            if (Plugin.ServerCapEnabled == null || !Plugin.ServerCapEnabled.Value) return;
            if (room.typ != RoomTypServer) return;
            if (ServerplatzField == null) return;

            int mult = Plugin.ServerCapMultiplier != null ? Plugin.ServerCapMultiplier.Value : 1;
            if (mult <= 1) return;

            long current = (long)ServerplatzField.GetValue(room);
            ServerplatzField.SetValue(room, current * mult);
        }
    }
}

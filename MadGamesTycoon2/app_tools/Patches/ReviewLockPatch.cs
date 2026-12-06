using System.Collections.Generic;

namespace MGT2RuntimeMod.Patches
{
    /// <summary>
    /// 修改器改过的评价，在 CalcReview 重算后写回，避免发售/完成时被覆盖。
    /// </summary>
    internal static class ReviewLockPatch
    {
        public struct Snapshot
        {
            public int Gameplay;
            public int Grafik;
            public int Sound;
            public int Steuerung;
            public int Total;
        }

        private static readonly Dictionary<int, Snapshot> Locked = new Dictionary<int, Snapshot>();

        public static void Lock(gameScript g, Snapshot snap)
        {
            if (g == null) return;
            Locked[g.myID] = snap;
        }

        public static void Unlock(gameScript g)
        {
            if (g == null) return;
            Locked.Remove(g.myID);
        }

        public static bool IsLocked(gameScript g)
        {
            return g != null && Locked.ContainsKey(g.myID);
        }

        public static void ClearAll()
        {
            Locked.Clear();
        }

        public static void Postfix_CalcReview(gameScript __instance)
        {
            try
            {
                if (__instance == null) return;
                Snapshot snap;
                if (!Locked.TryGetValue(__instance.myID, out snap)) return;
                ApplySnapshot(__instance, snap);
            }
            catch
            {
            }
        }

        public static void ApplySnapshot(gameScript g, Snapshot snap)
        {
            if (g == null) return;
            try
            {
                g.reviewGameplay = snap.Gameplay;
                g.reviewGrafik = snap.Grafik;
                g.reviewSound = snap.Sound;
                g.reviewSteuerung = snap.Steuerung;
                g.reviewTotal = snap.Total;
                g.reviewGameplayText = snap.Gameplay;
                g.reviewGrafikText = snap.Grafik;
                g.reviewSoundText = snap.Sound;
                g.reviewSteuerungText = snap.Steuerung;
                g.reviewTotalText = snap.Total;
            }
            catch
            {
            }
        }
    }
}

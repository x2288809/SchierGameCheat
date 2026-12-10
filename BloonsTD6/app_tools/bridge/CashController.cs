using System;
using BTD_Mod_Helper.Extensions;
using Il2CppAssets.Scripts.Unity.UI_New.InGame;
using MelonLoader;
using Newtonsoft.Json.Linq;

namespace SchierBTD6Bridge
{
    /// <summary>
    /// In-match cash helpers. Apply mutations on the game thread in OnUpdate.
    /// </summary>
    internal sealed class CashController
    {
        private readonly object _gate = new object();
        private bool _lockEnabled;
        private double _lockAmount = 999999;
        private double? _pendingAdd;
        private double? _pendingSet;
        private bool? _pendingLockEnabled;
        private double? _pendingLockAmount;

        // Cached on game thread for safe pipe-thread reads.
        private bool _inGame;
        private double _cash;
        private bool _hasCash;

        public void OnUpdate()
        {
            var ig = InGame.instance;
            var inGame = ig != null && ig.bridge != null;

            double? add;
            double? set;
            bool? lockEn;
            double? lockAmt;
            bool locked;
            double lockedValue;

            lock (_gate)
            {
                add = _pendingAdd;
                set = _pendingSet;
                lockEn = _pendingLockEnabled;
                lockAmt = _pendingLockAmount;
                _pendingAdd = null;
                _pendingSet = null;
                _pendingLockEnabled = null;
                _pendingLockAmount = null;

                if (lockEn.HasValue)
                    _lockEnabled = lockEn.Value;
                if (lockAmt.HasValue)
                    _lockAmount = lockAmt.Value;

                locked = _lockEnabled;
                lockedValue = _lockAmount;
            }

            if (!inGame)
            {
                lock (_gate)
                {
                    _inGame = false;
                    _hasCash = false;
                }
                return;
            }

            try
            {
                if (set.HasValue)
                    ig.SetCash(set.Value);
                if (add.HasValue)
                    ig.AddCash(add.Value);
                if (locked)
                    ig.SetCash(lockedValue);

                var cash = ig.GetCash();
                lock (_gate)
                {
                    _inGame = true;
                    _cash = cash;
                    _hasCash = true;
                }
            }
            catch (Exception ex)
            {
                MelonLogger.Warning($"Cash apply failed: {ex.Message}");
            }
        }

        public JObject Snapshot()
        {
            bool inGame;
            bool hasCash;
            double cash;
            bool locked;
            double lockAmt;

            lock (_gate)
            {
                inGame = _inGame;
                hasCash = _hasCash;
                cash = _cash;
                locked = _lockEnabled;
                lockAmt = _lockAmount;
            }

            var o = new JObject
            {
                ["in_game"] = inGame,
                ["lock_enabled"] = locked,
                ["lock_amount"] = lockAmt,
                ["message"] = inGame ? "ok" : "not in match",
            };
            if (hasCash)
                o["cash"] = cash;
            return o;
        }

        public JObject AddCash(double amount)
        {
            if (amount < 0)
                throw new ArgumentOutOfRangeException(nameof(amount));
            lock (_gate) { _pendingAdd = amount; }
            return QueuedSnapshot("add queued");
        }

        public JObject SetCash(double amount)
        {
            if (amount < 0)
                throw new ArgumentOutOfRangeException(nameof(amount));
            lock (_gate) { _pendingSet = amount; }
            return QueuedSnapshot("set queued");
        }

        public JObject SetLock(bool enabled, double? amount)
        {
            if (enabled && amount.HasValue && amount.Value < 0)
                throw new ArgumentOutOfRangeException(nameof(amount));

            lock (_gate)
            {
                _pendingLockEnabled = enabled;
                if (amount.HasValue)
                    _pendingLockAmount = amount.Value;
                else if (enabled && _hasCash)
                    _pendingLockAmount = _cash;
            }
            return QueuedSnapshot(enabled ? "lock on" : "lock off");
        }

        private JObject QueuedSnapshot(string message)
        {
            var o = Snapshot();
            o["message"] = message;
            return o;
        }
    }
}

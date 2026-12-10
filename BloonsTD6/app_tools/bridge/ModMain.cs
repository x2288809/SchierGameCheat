using System;
using System.IO;
using System.IO.Pipes;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using MelonLoader;

[assembly: MelonInfo(typeof(SchierBTD6Bridge.ModMain), "Schier BTD6 Bridge", "0.2.0", "Schier")]
[assembly: MelonGame("Ninja Kiwi", "BloonsTD6")]

namespace SchierBTD6Bridge
{
    /// <summary>
    /// MelonLoader bridge with reflection (no compile-time Il2Cpp / Mod Helper refs).
    /// Speaks JSON lines on \\.\pipe\SchierBTD6
    /// </summary>
    public class ModMain : MelonMod
    {
        public const string PipeName = "SchierBTD6";

        private static readonly object Gate = new object();
        private static bool LockEnabled;
        private static double LockAmount = 999999;
        private static double? PendingAdd;
        private static double? PendingSet;
        private static bool? PendingLock;
        private static double? PendingLockAmount;
        private static bool InGame;
        private static double Cash;
        private static bool HasCash;

        private CancellationTokenSource _cts;

        public override void OnInitializeMelon()
        {
            _cts = new CancellationTokenSource();
            Task.Run(() => PipeLoop(_cts.Token));
            MelonLogger.Msg("Schier BTD6 Bridge ready (pipe SchierBTD6)");
        }

        public override void OnApplicationQuit()
        {
            try { _cts?.Cancel(); } catch { /* ignore */ }
        }

        public override void OnUpdate()
        {
            try { TickCash(); }
            catch (Exception ex) { MelonLogger.Warning("cash tick: " + ex.Message); }
        }

        private static void TickCash()
        {
            object inGame = GetInGameInstance();
            if (inGame == null)
            {
                lock (Gate) { InGame = false; HasCash = false; }
                return;
            }

            double? add;
            double? set;
            bool? lockEn;
            double? lockAmt;
            bool locked;
            double lockedValue;

            lock (Gate)
            {
                add = PendingAdd;
                set = PendingSet;
                lockEn = PendingLock;
                lockAmt = PendingLockAmount;
                PendingAdd = null;
                PendingSet = null;
                PendingLock = null;
                PendingLockAmount = null;
                if (lockEn.HasValue) LockEnabled = lockEn.Value;
                if (lockAmt.HasValue) LockAmount = lockAmt.Value;
                locked = LockEnabled;
                lockedValue = LockAmount;
            }

            if (set.HasValue) CallCash(inGame, "SetCash", set.Value);
            if (add.HasValue) CallCash(inGame, "AddCash", add.Value);
            if (locked) CallCash(inGame, "SetCash", lockedValue);

            double? cash = CallGetCash(inGame);
            lock (Gate)
            {
                InGame = true;
                if (cash.HasValue)
                {
                    Cash = cash.Value;
                    HasCash = true;
                }
            }
        }

        private static object GetInGameInstance()
        {
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                Type t = asm.GetType("Il2CppAssets.Scripts.Unity.UI_New.InGame.InGame", false);
                if (t == null) continue;
                PropertyInfo prop = t.GetProperty("instance", BindingFlags.Public | BindingFlags.Static);
                if (prop != null)
                {
                    object v = prop.GetValue(null, null);
                    if (v != null && HasBridge(v)) return v;
                }
                FieldInfo field = t.GetField("instance", BindingFlags.Public | BindingFlags.Static);
                if (field != null)
                {
                    object v = field.GetValue(null);
                    if (v != null && HasBridge(v)) return v;
                }
            }
            return null;
        }

        private static bool HasBridge(object inGame)
        {
            try
            {
                PropertyInfo p = inGame.GetType().GetProperty("bridge");
                if (p != null) return p.GetValue(inGame, null) != null;
                FieldInfo f = inGame.GetType().GetField("bridge");
                if (f != null) return f.GetValue(inGame) != null;
            }
            catch { /* ignore */ }
            return true;
        }

        private static void CallCash(object inGame, string method, double amount)
        {
            // Prefer Mod Helper extension methods if loaded.
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                Type ext = asm.GetType("BTD_Mod_Helper.Extensions.InGameExt", false);
                if (ext == null) continue;
                MethodInfo mi = ext.GetMethod(method, BindingFlags.Public | BindingFlags.Static);
                if (mi == null) continue;
                ParameterInfo[] ps = mi.GetParameters();
                if (ps.Length >= 2)
                {
                    mi.Invoke(null, new object[] { inGame, amount });
                    return;
                }
            }

            // Fallback: InGame.bridge.SetCash / GetCash style
            object bridge = null;
            PropertyInfo bp = inGame.GetType().GetProperty("bridge");
            if (bp != null) bridge = bp.GetValue(inGame, null);
            if (bridge == null)
            {
                FieldInfo bf = inGame.GetType().GetField("bridge");
                if (bf != null) bridge = bf.GetValue(inGame);
            }
            if (bridge == null) return;

            string bridgeMethod = method == "AddCash" ? "SetCash" : method;
            if (method == "AddCash")
            {
                double? cur = CallGetCash(inGame);
                if (!cur.HasValue) return;
                amount = cur.Value + amount;
            }

            foreach (MethodInfo mi in bridge.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance))
            {
                if (!string.Equals(mi.Name, "SetCash", StringComparison.Ordinal)) continue;
                ParameterInfo[] ps = mi.GetParameters();
                if (ps.Length == 1 && (ps[0].ParameterType == typeof(double) || ps[0].ParameterType == typeof(float)))
                {
                    mi.Invoke(bridge, new object[] { Convert.ChangeType(amount, ps[0].ParameterType) });
                    return;
                }
                if (ps.Length == 2 && (ps[0].ParameterType == typeof(double) || ps[0].ParameterType == typeof(float)))
                {
                    object id = 0;
                    if (ps[1].ParameterType != typeof(int) && ps[1].ParameterType != typeof(long))
                    {
                        MethodInfo gid = bridge.GetType().GetMethod("GetInputId", Type.EmptyTypes);
                        if (gid != null) id = gid.Invoke(bridge, null);
                    }
                    mi.Invoke(bridge, new object[] { Convert.ChangeType(amount, ps[0].ParameterType), id });
                    return;
                }
            }
        }

        private static double? CallGetCash(object inGame)
        {
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                Type ext = asm.GetType("BTD_Mod_Helper.Extensions.InGameExt", false);
                if (ext == null) continue;
                MethodInfo mi = ext.GetMethod("GetCash", BindingFlags.Public | BindingFlags.Static);
                if (mi == null) continue;
                object r = mi.Invoke(null, new object[] { inGame });
                if (r == null) continue;
                return Convert.ToDouble(r);
            }

            object bridge = null;
            PropertyInfo bp = inGame.GetType().GetProperty("bridge");
            if (bp != null) bridge = bp.GetValue(inGame, null);
            if (bridge == null) return null;

            foreach (MethodInfo mi in bridge.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance))
            {
                if (!string.Equals(mi.Name, "GetCash", StringComparison.Ordinal)) continue;
                ParameterInfo[] ps = mi.GetParameters();
                object r;
                if (ps.Length == 0) r = mi.Invoke(bridge, null);
                else if (ps.Length == 1) r = mi.Invoke(bridge, new object[] { -1 });
                else continue;
                if (r == null) continue;
                return Convert.ToDouble(r);
            }
            return null;
        }

        private async Task PipeLoop(CancellationToken token)
        {
            while (!token.IsCancellationRequested)
            {
                try
                {
                    using (var server = new NamedPipeServerStream(
                               PipeName, PipeDirection.InOut, 1,
                               PipeTransmissionMode.Byte, PipeOptions.Asynchronous))
                    {
                        await server.WaitForConnectionAsync(token).ConfigureAwait(false);
                        using (var reader = new StreamReader(server, Encoding.UTF8, false, 1024, true))
                        using (var writer = new StreamWriter(server, new UTF8Encoding(false), 1024, true) { AutoFlush = true })
                        {
                            string line = await reader.ReadLineAsync().ConfigureAwait(false);
                            string resp = Handle(line);
                            await writer.WriteLineAsync(resp).ConfigureAwait(false);
                        }
                    }
                }
                catch (OperationCanceledException) { break; }
                catch (Exception ex)
                {
                    MelonLogger.Warning("pipe: " + ex.Message);
                    try { await Task.Delay(200, token).ConfigureAwait(false); } catch { break; }
                }
            }
        }

        private static string Handle(string line)
        {
            try
            {
                if (string.IsNullOrWhiteSpace(line)) return Err("empty");
                // Minimal JSON parse without Newtonsoft.
                string cmd = GetJsonString(line, "cmd");
                if (cmd == "ping") return "{\"ok\":true,\"pong\":true}";
                if (cmd == "status") return OkStatus("ok");
                if (cmd == "add_cash")
                {
                    double amount = GetJsonDouble(line, "amount");
                    lock (Gate) { PendingAdd = amount; }
                    return OkStatus("add queued");
                }
                if (cmd == "set_cash")
                {
                    double amount = GetJsonDouble(line, "amount");
                    lock (Gate) { PendingSet = amount; }
                    return OkStatus("set queued");
                }
                if (cmd == "set_lock")
                {
                    bool enabled = GetJsonBool(line, "enabled");
                    double? amount = TryGetJsonDouble(line, "amount");
                    lock (Gate)
                    {
                        PendingLock = enabled;
                        if (amount.HasValue) PendingLockAmount = amount.Value;
                        else if (enabled && HasCash) PendingLockAmount = Cash;
                    }
                    return OkStatus(enabled ? "lock on" : "lock off");
                }
                return Err("unknown cmd");
            }
            catch (Exception ex)
            {
                return Err(ex.Message);
            }
        }

        private static string OkStatus(string message)
        {
            bool inGame;
            bool hasCash;
            double cash;
            bool locked;
            double lockAmt;
            lock (Gate)
            {
                inGame = InGame;
                hasCash = HasCash;
                cash = Cash;
                locked = LockEnabled;
                lockAmt = LockAmount;
            }
            var sb = new StringBuilder();
            sb.Append("{\"ok\":true");
            sb.Append(",\"in_game\":").Append(inGame ? "true" : "false");
            sb.Append(",\"lock_enabled\":").Append(locked ? "true" : "false");
            sb.Append(",\"lock_amount\":").Append(lockAmt.ToString(System.Globalization.CultureInfo.InvariantCulture));
            sb.Append(",\"message\":\"").Append(Escape(message)).Append("\"");
            if (hasCash)
                sb.Append(",\"cash\":").Append(cash.ToString(System.Globalization.CultureInfo.InvariantCulture));
            sb.Append("}");
            return sb.ToString();
        }

        private static string Err(string message)
        {
            return "{\"ok\":false,\"error\":\"" + Escape(message) + "\"}";
        }

        private static string Escape(string s)
        {
            return (s ?? "").Replace("\\", "\\\\").Replace("\"", "\\\"");
        }

        private static string GetJsonString(string json, string key)
        {
            string needle = "\"" + key + "\"";
            int i = json.IndexOf(needle, StringComparison.Ordinal);
            if (i < 0) return "";
            i = json.IndexOf(':', i);
            if (i < 0) return "";
            i = json.IndexOf('"', i);
            if (i < 0) return "";
            int j = json.IndexOf('"', i + 1);
            if (j < 0) return "";
            return json.Substring(i + 1, j - i - 1);
        }

        private static double GetJsonDouble(string json, string key)
        {
            double? v = TryGetJsonDouble(json, key);
            if (!v.HasValue) throw new Exception(key + " required");
            return v.Value;
        }

        private static double? TryGetJsonDouble(string json, string key)
        {
            string needle = "\"" + key + "\"";
            int i = json.IndexOf(needle, StringComparison.Ordinal);
            if (i < 0) return null;
            i = json.IndexOf(':', i);
            if (i < 0) return null;
            i++;
            while (i < json.Length && char.IsWhiteSpace(json[i])) i++;
            int j = i;
            while (j < json.Length && "0123456789.-+eE".IndexOf(json[j]) >= 0) j++;
            if (j <= i) return null;
            if (double.TryParse(json.Substring(i, j - i), System.Globalization.NumberStyles.Float,
                    System.Globalization.CultureInfo.InvariantCulture, out double v))
                return v;
            return null;
        }

        private static bool GetJsonBool(string json, string key)
        {
            string needle = "\"" + key + "\"";
            int i = json.IndexOf(needle, StringComparison.Ordinal);
            if (i < 0) return false;
            i = json.IndexOf(':', i);
            if (i < 0) return false;
            string rest = json.Substring(i + 1).TrimStart();
            return rest.StartsWith("true", StringComparison.OrdinalIgnoreCase);
        }
    }
}

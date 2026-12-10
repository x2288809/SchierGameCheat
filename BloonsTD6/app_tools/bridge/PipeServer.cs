using System;
using System.IO;
using System.IO.Pipes;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using MelonLoader;
using Newtonsoft.Json.Linq;

namespace SchierBTD6Bridge
{
    /// <summary>
    /// Named-pipe JSON server: \\.\pipe\SchierBTD6
    /// One request/response line per connection.
    /// </summary>
    internal sealed class PipeServer
    {
        public const string PipeName = "SchierBTD6";

        private readonly CashController _cash;
        private CancellationTokenSource _cts;
        private Task _loop;

        public PipeServer(CashController cash)
        {
            _cash = cash;
        }

        public void Start()
        {
            if (_loop != null)
                return;
            _cts = new CancellationTokenSource();
            _loop = Task.Run(() => RunAsync(_cts.Token));
            MelonLogger.Msg($"Pipe listening: \\\\.\\pipe\\{PipeName}");
        }

        public void Stop()
        {
            try { _cts?.Cancel(); } catch { /* ignore */ }
            _cts = null;
            _loop = null;
        }

        private async Task RunAsync(CancellationToken token)
        {
            while (!token.IsCancellationRequested)
            {
                try
                {
                    using (var server = new NamedPipeServerStream(
                               PipeName,
                               PipeDirection.InOut,
                               1,
                               PipeTransmissionMode.Byte,
                               PipeOptions.Asynchronous))
                    {
                        await server.WaitForConnectionAsync(token).ConfigureAwait(false);
                        using (var reader = new StreamReader(server, Encoding.UTF8, false, 1024, true))
                        using (var writer = new StreamWriter(server, Encoding.UTF8, 1024, true) { AutoFlush = true })
                        {
                            var line = await reader.ReadLineAsync().ConfigureAwait(false);
                            var response = HandleLine(line);
                            await writer.WriteLineAsync(response).ConfigureAwait(false);
                        }
                    }
                }
                catch (OperationCanceledException)
                {
                    break;
                }
                catch (Exception ex)
                {
                    MelonLogger.Warning($"Pipe error: {ex.Message}");
                    try { await Task.Delay(200, token).ConfigureAwait(false); } catch { break; }
                }
            }
        }

        private string HandleLine(string line)
        {
            try
            {
                if (string.IsNullOrWhiteSpace(line))
                    return Err("empty");

                var req = JObject.Parse(line);
                var cmd = (string)req["cmd"] ?? "";
                switch (cmd)
                {
                    case "ping":
                        return Ok(new JObject { ["pong"] = true });
                    case "status":
                        return Ok(_cash.Snapshot());
                    case "add_cash":
                        return Ok(_cash.AddCash(ReadAmount(req)));
                    case "set_cash":
                        return Ok(_cash.SetCash(ReadAmount(req)));
                    case "set_lock":
                    {
                        var enabled = req["enabled"] != null && req["enabled"].Type != JTokenType.Null
                            && req["enabled"].Value<bool>();
                        double? amount = null;
                        if (req["amount"] != null && req["amount"].Type != JTokenType.Null)
                            amount = req["amount"].Value<double>();
                        return Ok(_cash.SetLock(enabled, amount));
                    }
                    default:
                        return Err($"unknown cmd: {cmd}");
                }
            }
            catch (Exception ex)
            {
                return Err(ex.Message);
            }
        }

        private static double ReadAmount(JObject req)
        {
            if (req["amount"] == null || req["amount"].Type == JTokenType.Null)
                throw new ArgumentException("amount required");
            return req["amount"].Value<double>();
        }

        private static string Ok(JObject body)
        {
            body["ok"] = true;
            return body.ToString(Newtonsoft.Json.Formatting.None);
        }

        private static string Err(string message)
        {
            var o = new JObject { ["ok"] = false, ["error"] = message };
            return o.ToString(Newtonsoft.Json.Formatting.None);
        }
    }
}

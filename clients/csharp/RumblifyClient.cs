// Rumblify ModKit: single-file zero-dependency C# UDP client (MIT).
// Compatible with BepInEx, MelonLoader, ScriptHookVDotNet, and .NET 6/8/10.

using System;
using System.Globalization;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;

namespace Rumblify.ModKit
{
    public sealed class TriggerPick
    {
        public string Preset { get; set; } = "off";
        public int? Strength { get; set; }
        public int? Start { get; set; }
        public int? End { get; set; }
    }

    public readonly struct TriggerSide
    {
        public enum Mode { Keep, Off, Pick }

        public Mode Kind { get; }
        public TriggerPick? Value { get; }

        private TriggerSide(Mode kind, TriggerPick? value)
        {
            Kind = kind;
            Value = value;
        }

        public static TriggerSide Keep => new TriggerSide(Mode.Keep, null);
        public static TriggerSide Off => new TriggerSide(Mode.Off, null);
        public static TriggerSide Set(string preset, int? strength = null, int? start = null, int? end = null)
            => new TriggerSide(Mode.Pick, new TriggerPick { Preset = preset, Strength = strength, Start = start, End = end });
    }

    public sealed class RumblifyClient : IDisposable
    {
        public const int DefaultPort = 49455;
        public const int MaxMessageBytes = 4096;

        private readonly string _gameId;
        private readonly UdpClient _udp;
        private IPEndPoint _endpoint;
        private uint _seq;
        private bool _disposed;
        private string _mod = string.Empty;

        public RumblifyClient(string gameId, int? port = null)
        {
            if (string.IsNullOrWhiteSpace(gameId))
                throw new ArgumentException("gameId must be non-empty.", nameof(gameId));

            _gameId = gameId.Trim();
            _udp = new UdpClient();
            _endpoint = new IPEndPoint(IPAddress.Loopback, port ?? DiscoverUdpPort());
        }

        public static int DiscoverUdpPort()
        {
            try
            {
                string localAppData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                if (string.IsNullOrWhiteSpace(localAppData))
                    return DefaultPort;

                string path = Path.Combine(localAppData, "Rumblify", "udp_port.txt");
                if (!File.Exists(path))
                    return DefaultPort;

                using (var reader = new StreamReader(path, Encoding.UTF8, detectEncodingFromByteOrderMarks: true))
                {
                    string? firstLine = reader.ReadLine();
                    if (int.TryParse(firstLine?.Trim(), NumberStyles.Integer, CultureInfo.InvariantCulture, out int port)
                        && port >= 1 && port <= 65535)
                    {
                        return port;
                    }
                }
            }
            catch
            {
                // Fall back to the default port if the discovery file is temporarily unreadable.
            }

            return DefaultPort;
        }

        public void RefreshPort()
        {
            _endpoint = new IPEndPoint(IPAddress.Loopback, DiscoverUdpPort());
        }

        public bool SendHello(string modName, string version)
        {
            var sb = BeginHeader("hello");
            sb.Append(",\"mod\":\"").Append(EscapeJson(modName)).Append('"');
            sb.Append(",\"version\":\"").Append(EscapeJson(version)).Append("\"}");
            if (!SendRaw(sb.ToString())) return false;
            _mod = modName;
            return true;
        }

        public bool SendState(
            string? weaponType,
            int? ammo = null,
            int? ammoMax = null,
            bool? isAiming = null,
            string? weaponId = null)
        {
            var sb = BeginHeader("state");
            if (!string.IsNullOrEmpty(weaponId))
                sb.Append(",\"weapon_id\":\"").Append(EscapeJson(weaponId)).Append('"');
            if (!string.IsNullOrEmpty(weaponType))
                sb.Append(",\"weapon_type\":\"").Append(EscapeJson(weaponType)).Append('"');
            if (ammo.HasValue)
                sb.Append(",\"ammo\":").Append(ammo.Value.ToString(CultureInfo.InvariantCulture));
            if (ammoMax.HasValue)
                sb.Append(",\"ammo_max\":").Append(ammoMax.Value.ToString(CultureInfo.InvariantCulture));
            if (isAiming.HasValue)
                sb.Append(",\"is_aiming\":").Append(isAiming.Value ? "true" : "false");
            sb.Append('}');
            return SendRaw(sb.ToString());
        }

        public bool SendEvent(string eventName, int? ammo = null, string? weaponType = null, string? weaponId = null)
        {
            var sb = BeginHeader("event");
            sb.Append(",\"event\":\"").Append(EscapeJson(eventName)).Append('"');
            if (!string.IsNullOrEmpty(weaponId))
                sb.Append(",\"weapon_id\":\"").Append(EscapeJson(weaponId)).Append('"');
            if (!string.IsNullOrEmpty(weaponType))
                sb.Append(",\"weapon_type\":\"").Append(EscapeJson(weaponType)).Append('"');
            if (ammo.HasValue)
                sb.Append(",\"ammo\":").Append(ammo.Value.ToString(CultureInfo.InvariantCulture));
            sb.Append('}');
            return SendRaw(sb.ToString());
        }

        public bool SendRecipe(string recipe, int? durationMs = null)
        {
            var sb = BeginHeader("effect");
            sb.Append(",\"recipe\":\"").Append(EscapeJson(recipe)).Append('"');
            if (durationMs.HasValue)
                sb.Append(",\"duration_ms\":").Append(durationMs.Value.ToString(CultureInfo.InvariantCulture));
            sb.Append('}');
            return SendRaw(sb.ToString());
        }

        public bool SendEffect(TriggerSide left, TriggerSide right, int? durationMs = null)
        {
            if (left.Kind == TriggerSide.Mode.Keep && right.Kind == TriggerSide.Mode.Keep)
                return false;

            var sb = BeginHeader("effect");
            AppendSide(sb, "left", left);
            AppendSide(sb, "right", right);
            if (durationMs.HasValue)
                sb.Append(",\"duration_ms\":").Append(durationMs.Value.ToString(CultureInfo.InvariantCulture));
            sb.Append('}');
            return SendRaw(sb.ToString());
        }

        public bool Play(string cue, double intensity = 1, string side = "both")
            => cue == "footstep" && (side == "left" || side == "right" || side == "both")
                && SendHaptic("play", cue, intensity, side);

        public bool Set(string cue, double intensity)
            => cue == "rain" && SendHaptic("set", cue, intensity);

        public bool Stop(string cue)
            => cue == "rain" && SendHaptic("stop", cue, null);

        private bool SendHaptic(string action, string cue, double? intensity, string? side = null)
        {
            if (string.IsNullOrWhiteSpace(_mod) || _mod.Length > 64)
                return false;
            if (intensity.HasValue && !(intensity.Value >= 0 && intensity.Value <= 1))
                return false;

            var sb = BeginHeader("haptic");
            sb.Append(",\"mod\":\"").Append(EscapeJson(_mod)).Append('"');
            sb.Append(",\"action\":\"").Append(action).Append('"');
            sb.Append(",\"cue\":\"").Append(cue).Append('"');
            if (intensity.HasValue)
                sb.Append(",\"intensity\":").Append(intensity.Value.ToString("R", CultureInfo.InvariantCulture));
            if (side != null)
                sb.Append(",\"side\":\"").Append(side).Append('"');
            return SendRaw(sb.Append('}').ToString());
        }

        public bool SendCastoff() => SendEvent("castoff");

        public bool SendOff()
        {
            var sb = BeginHeader("off");
            sb.Append('}');
            return SendRaw(sb.ToString());
        }

        public void Dispose()
        {
            if (_disposed)
                return;
            _disposed = true;
            _udp.Dispose();
        }

        private StringBuilder BeginHeader(string pkt)
        {
            uint seq = unchecked(_seq++);
            var sb = new StringBuilder(160);
            sb.Append("{\"protocol\":\"rumblify.modapi\",\"rumblify\":1,\"pkt\":\"");
            sb.Append(EscapeJson(pkt));
            sb.Append("\",\"game\":\"");
            sb.Append(EscapeJson(_gameId));
            sb.Append("\",\"seq\":");
            sb.Append(seq.ToString(CultureInfo.InvariantCulture));
            return sb;
        }

        private static void AppendSide(StringBuilder sb, string sideName, TriggerSide side)
        {
            if (side.Kind == TriggerSide.Mode.Keep)
                return;

            sb.Append(",\"").Append(sideName).Append("\":");
            if (side.Kind == TriggerSide.Mode.Off || side.Value == null)
            {
                sb.Append("null");
                return;
            }

            TriggerPick pick = side.Value;
            sb.Append("{\"preset\":\"").Append(EscapeJson(pick.Preset)).Append('"');
            if (pick.Strength.HasValue)
                sb.Append(",\"strength\":").Append(pick.Strength.Value.ToString(CultureInfo.InvariantCulture));
            if (pick.Start.HasValue)
                sb.Append(",\"start\":").Append(pick.Start.Value.ToString(CultureInfo.InvariantCulture));
            if (pick.End.HasValue)
                sb.Append(",\"end\":").Append(pick.End.Value.ToString(CultureInfo.InvariantCulture));
            sb.Append('}');
        }

        private bool SendRaw(string json)
        {
            if (_disposed)
                return false;

            byte[] bytes = Encoding.UTF8.GetBytes(json);
            if (bytes.Length == 0 || bytes.Length > MaxMessageBytes)
                return false;

            try
            {
                _udp.Send(bytes, bytes.Length, _endpoint);
                return true;
            }
            catch
            {
                return false;
            }
        }

        private static string EscapeJson(string? value)
        {
            if (value == null || value.Length == 0)
                return string.Empty;

            var sb = new StringBuilder(value.Length + 8);
            foreach (char c in value)
            {
                switch (c)
                {
                    case '\\': sb.Append("\\\\"); break;
                    case '"': sb.Append("\\\""); break;
                    case '\b': sb.Append("\\b"); break;
                    case '\f': sb.Append("\\f"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    default:
                        if (c < 0x20)
                            sb.AppendFormat(CultureInfo.InvariantCulture, "\\u{0:x4}", (int)c);
                        else
                            sb.Append(c);
                        break;
                }
            }
            return sb.ToString();
        }
    }
}

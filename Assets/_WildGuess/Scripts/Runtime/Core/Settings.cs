using System;
using UnityEngine;

namespace WildGuess
{
    /// <summary>What each player sets for themselves. Kept on this computer.</summary>
    public static class Settings
    {
        /// <summary>One number with the steps the menu offers.</summary>
        public class Value
        {
            public readonly string key, title, unit; public readonly float min, max, step, normal; float? now; public Value(string key, string title, float min, float max, float step, float normal, string unit = "") { this.key = "wg." + key; this.title = title; this.min = min; this.max = max; this.step = step; this.normal = normal; this.unit = unit; }
            public float Now { get => now ??= Mathf.Clamp(PlayerPrefs.GetFloat(key, normal), min, max); set { value = Mathf.Clamp(Mathf.Round((value - min) / step) * step + min, min, max); if (value == Now) return; now = value; PlayerPrefs.SetFloat(key, value); Changed?.Invoke(); } }
            public static implicit operator float(Value v) => v.Now; public void Forget() => now = null;
        }
        /// <summary>One of a few named choices.</summary>
        public class Choice
        {
            public readonly string key, title; public readonly string[] names; readonly int normal; int? now; public Choice(string key, string title, int normal, params string[] names) { this.key = "wg." + key; this.title = title; this.normal = normal; this.names = names; }
            public int Now { get => now ??= Mathf.Clamp(PlayerPrefs.GetInt(key, normal), 0, names.Length - 1); set { value = Mathf.Clamp(value, 0, names.Length - 1); if (value == Now) return; now = value; PlayerPrefs.SetInt(key, value); Changed?.Invoke(); } }
            public string Name => names[Now]; public static implicit operator int(Choice c) => c.Now; public void Forget() => now = null;
        }

        public static event Action Changed;
        public static readonly Value Look = new("sens", "Look speed", .2f, 3, .05f, 1), View = new("fov", "Field of view", 58, 88, 1, 68, "°"), Brightness = new("bright", "Brightness", .7f, 1.6f, .05f, 1), Master = new("vol", "Volume", 0, 1, .05f, 1), Effects = new("vol.fx", "Footsteps, guns and voices", 0, 1, .05f, 1), Nature = new("vol.air", "Sea, wind and night", 0, 1, .05f, 1);
        public static readonly Choice Invert = new("invert", "Look up and down", 0, "Normal", "Inverted"), Sway = new("sway", "Camera movement", 1, "Little", "Normal"), Hints = new("hints", "Key hints", 1, "Hidden", "Shown");
        public static readonly Choice Quality = new("quality", "Detail", 2, "Low", "Medium", "High"), Sharp = new("sharp", "Sharpness", 0, "Automatic", "Full", "85 %", "70 %", "55 %"), Frames = new("frames", "Frame rate", 0, "Match the screen", "60", "30", "No limit"), Window = new("window", "Window", 0, "Window", "Full screen");
        static readonly Value[] values = { Look, View, Brightness, Master, Effects, Nature }; static readonly Choice[] choices = { Invert, Sway, Hints, Quality, Sharp, Frames, Window };

        /// <summary>Mouse and stick movement with the player's own speed and direction.</summary>
        public static Vector2 Turned(Vector2 raw) => new Vector2(raw.x, Invert == 1 ? -raw.y : raw.y) * Look;
        /// <summary>How far to scale bobbing, kicks and rolling of the view.</summary>
        public static float Motion => Sway == 0 ? .35f : 1;
        public static void Reset() { foreach (var v in values) { PlayerPrefs.DeleteKey(v.key); v.Forget(); } foreach (var c in choices) { PlayerPrefs.DeleteKey(c.key); c.Forget(); } Changed?.Invoke(); }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void Fresh() { Changed = null; foreach (var v in values) v.Forget(); foreach (var c in choices) c.Forget(); }
    }
}

using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;

namespace WildGuess
{
    /// <summary>Random colours for monkeys, animals and birds. The same number gives the same coat on every machine, and nothing about a coat says who is a player.</summary>
    public static class Coat
    {
        static readonly Dictionary<(Material, int), Material> made = new(); [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => made.Clear();
        const int Hues = 20; static Color Hsv(float h, float s, float v) => Color.HSVToRGB(Mathf.Repeat(h, 1), Mathf.Clamp01(s), Mathf.Clamp01(v));

        /// <summary>Most coats are bright; some stay natural so the wild look does not vanish. -1 means natural.</summary>
        public static int Pick(int seed, float bright = .72f) { var r = new System.Random(seed * 48271 + 11); return r.NextDouble() < bright ? r.Next(Hues * 3) : -1; }

        /// <summary>Twenty hues in three moods: rich, pastel and two-tone.</summary>
        public static Palette Fur(int k)
        {
            float h = k % Hues / (float)Hues; int mood = k / Hues; var skin = Hsv(.045f, .42f, .86f);
            return mood switch { 0 => new Palette("Rich " + k, Hsv(h, .80f, .72f), Hsv(h + .06f, .34f, .97f), skin, Hsv(h - .04f, .85f, .34f)), 1 => new Palette("Pastel " + k, Hsv(h, .42f, .93f), Hsv(h + .10f, .16f, 1), Hsv(.03f, .32f, .93f), Hsv(h, .55f, .52f)), _ => new Palette("Two-tone " + k, Hsv(h, .74f, .62f), Hsv(h + .46f, .52f, .95f), Hsv(h + .46f, .30f, .92f), Hsv(h + .5f, .80f, .38f)) };
        }
        public static Palette Bird(int seed) { float h = seed % 12 / 12f; return new Palette("Bird " + seed % 12, Hsv(h, .92f, .92f), Hsv(h + .33f, .85f, .85f), Hsv(h + .58f, .85f, .80f), new Color(.08f, .07f, .06f)); }

        public static Material Material(Material from, Palette p)
        {
            var key = (from, p.name.GetHashCode()); if (made.TryGetValue(key, out var m) && m) return m; m = new Material(from) { name = from.name + ", " + p.name }; m.SetColor("_ColA", p.a); m.SetColor("_ColB", p.b); m.SetColor("_ColC", p.c); m.SetColor("_ColD", p.d); return made[key] = m;
        }
    }
}

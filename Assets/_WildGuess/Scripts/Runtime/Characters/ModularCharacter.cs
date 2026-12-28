using System;
using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    [Serializable] public struct Palette { public string name; public Color a, b, c, d; public Palette(string n, Color a, Color b, Color c, Color d) { name = n; this.a = a; this.b = b; this.c = c; this.d = d; } }

    /// <summary>One character built from swappable parts on a shared skeleton. Add a part: drop its renderer in a slot. Add a colour: add a palette.</summary>
    public class ModularCharacter : MonoBehaviour
    {
        [Serializable] public class Slot
        {
            public string name; public Renderer[] options; [Tooltip("One per option, for parts with textures of their own. Empty: the character's material")] public Material[] materials;
            [Range(0, 1), Tooltip("How often this slot is used when a look is rolled")] public float chance = 1;
            [Tooltip("Own colours; leave empty to use the character's main palette")] public Palette[] palettes;
            [Tooltip("Pick an option by palette index, so matching part and colour stay together")] public bool matchPalette;
            [Tooltip("Pick the palette that belongs to the main one, so skin tones agree")] public bool followMain;
        }

        public Material material; [Tooltip("Mix in random fur colours beside the natural ones")] public bool wildColours; public Palette[] mainPalettes; Palette? own; public Slot[] slots;
        [NonSerialized] public int[] chosen; static readonly Dictionary<(Material, Color, Color, Color, Color), Material> cache = new();
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => cache.Clear();

        /// <summary>The same seed gives the same look on every machine, so only one number travels over the network.</summary>
        public void Roll(int seed)
        {
            var rng = new System.Random(seed * 7919 + 13); var pick = new int[slots.Length]; var pal = new int[slots.Length]; int main = rng.Next(Mathf.Max(1, mainPalettes.Length)), coat = wildColours ? Coat.Pick(seed) : -1; own = coat < 0 ? null : Coat.Fur(coat);
            for (int i = 0; i < slots.Length; i++) { pick[i] = rng.NextDouble() < slots[i].chance ? rng.Next(slots[i].options.Length) : -1; pal[i] = rng.Next(1000); }
            Apply(pick, main, pal);
        }

        /// <summary>part[i] = option index for slot i, or -1 for none.</summary>
        public void Apply(int[] part, int mainPalette, int[] slotPalette)
        {
            chosen = part;
            for (int i = 0; i < slots.Length; i++)
            {
                var s = slots[i]; bool mine = s.palettes != null && s.palettes.Length > 0; int k = mine ? slotPalette[i] % s.palettes.Length : 0; if (mine && s.matchPalette && part[i] >= 0) k = part[i] % s.palettes.Length; if (mine && s.followMain) k = mainPalette % s.palettes.Length;
                var p = mine ? s.palettes[k] : own ?? mainPalettes[mainPalette % mainPalettes.Length];
                for (int o = 0; o < s.options.Length; o++) { bool on = o == part[i]; s.options[o].gameObject.SetActive(on); if (on) s.options[o].sharedMaterial = Get(s.materials != null && o < s.materials.Length && s.materials[o] ? s.materials[o] : material, p); }
            }
        }

        static Material Get(Material material, Palette p)
        {
            var key = (material, p.a, p.b, p.c, p.d); if (cache.TryGetValue(key, out var m) && m) return m;
            m = new Material(material) { name = material.name + " " + p.name }; m.SetColor("_ColA", p.a); m.SetColor("_ColB", p.b); m.SetColor("_ColC", p.c); m.SetColor("_ColD", p.d); return cache[key] = m;
        }

        public Slot Find(string n) => Array.Find(slots, s => s.name == n);
    }
}

using System;
using Unity.Netcode;
using UnityEngine;

namespace WildGuess
{
    /// <summary>How a round is played. The host picks it before the hunt, everybody sees it, and public games use the standard rules.</summary>
    public struct MatchRules : INetworkSerializeByMemcpy, IEquatable<MatchRules>
    {
        public byte hunters, length, head, wild, ammo, trackers, rifle, bots, fill;
        public bool Equals(MatchRules o) => hunters == o.hunters && length == o.length && head == o.head && wild == o.wild && ammo == o.ammo && trackers == o.trackers && rifle == o.rifle && bots == o.bots && fill == o.fill;

        /// <summary>One line of the match setup: its title, what each choice is called, and a sentence about it.</summary>
        public class Row { public string title, about; public string[] names; public int normal; public Func<MatchRules, byte> get; public Setter set; public delegate void Setter(ref MatchRules r, byte v); }
        static string[] Numbers(int n) { var s = new string[n + 1]; for (int i = 0; i <= n; i++) s[i] = i == 0 ? "None" : i.ToString(); return s; }
        public static readonly Row[] Rows =
        {
            new() { title = "Hunters", about = "Automatic sends a second hunter from 6 players and a third from 9. Bots count as players.", names = new[] { "Automatic", "1", "2", "3" }, get = r => r.hunters, set = (ref MatchRules r, byte v) => r.hunters = v },
            new() { title = "Length of the hunt", about = "Every hidden player adds time as well.", names = new[] { "Short", "Normal", "Long" }, normal = 1, get = r => r.length, set = (ref MatchRules r, byte v) => r.length = v },
            new() { title = "Head start", about = "How long the monkeys have to get away from the laboratory.", names = new[] { "20 seconds", "35 seconds", "50 seconds" }, normal = 1, get = r => r.head, set = (ref MatchRules r, byte v) => r.head = v },
            new() { title = "Wild monkeys", about = "More of them make it easier to hide.", names = new[] { "Few", "Normal", "Many" }, normal = 1, get = r => r.wild, set = (ref MatchRules r, byte v) => r.wild = v },
            new() { title = "Ammunition", about = "What the hunters carry at the start and find on the island.", names = new[] { "Scarce", "Normal", "Plenty" }, normal = 1, get = r => r.ammo, set = (ref MatchRules r, byte v) => r.ammo = v },
            new() { title = "Trackers", about = "Hidden devices that point roughly at a monkey, or at the drum rifle.", names = new[] { "Off", "On" }, normal = 1, get = r => r.trackers, set = (ref MatchRules r, byte v) => r.trackers = v },
            new() { title = "Drum rifle", about = "One rifle with a big magazine, nailed into a crate somewhere hard to reach.", names = new[] { "Off", "On" }, normal = 1, get = r => r.rifle, set = (ref MatchRules r, byte v) => r.rifle = v },
            new() { title = "Bots in practice", about = "How many hidden monkeys the computer plays when you practise alone.", names = Numbers(8), normal = 5, get = r => r.bots, set = (ref MatchRules r, byte v) => r.bots = v },
            new() { title = "Bots in your own games", about = "Extra hidden monkeys when you host for friends.", names = Numbers(8), normal = 0, get = r => r.fill, set = (ref MatchRules r, byte v) => r.fill = v },
        };
        public static MatchRules Standard { get { var r = new MatchRules(); foreach (var w in Rows) w.set(ref r, (byte)w.normal); return r; } }
        /// <summary>What this player picked last time.</summary>
        public static MatchRules Saved
        {
            get { var r = new MatchRules(); for (int i = 0; i < Rows.Length; i++) Rows[i].set(ref r, (byte)Mathf.Clamp(PlayerPrefs.GetInt("wg.rule" + i, Rows[i].normal), 0, Rows[i].names.Length - 1)); return r; }
            set { for (int i = 0; i < Rows.Length; i++) PlayerPrefs.SetInt("wg.rule" + i, Rows[i].get(value)); }
        }

        // what the choices mean
        public float HuntFactor => length switch { 0 => .7f, 2 => 1.4f, _ => 1 }; public float HeadStart => head switch { 0 => 20, 2 => 50, _ => 35 }; public float WildFactor => wild switch { 0 => .6f, 2 => 1.45f, _ => 1 }; public float AmmoFactor => ammo switch { 0 => .6f, 2 => 1.7f, _ => 1 };
        /// <summary>Hunters for so many players, counting bots.</summary>
        public int Hunters(int players) { var c = GameConfig.Get; return hunters > 0 ? hunters : players >= c.playersForThirdHunter ? 3 : players >= c.playersForSecondHunter ? 2 : 1; }
    }
}

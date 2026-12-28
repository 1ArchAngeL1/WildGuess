using System;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.UIElements;

namespace WildGuess
{
    /// <summary>The menu: a folder from the laboratory with a tab for every page. The same folder opens before a game, in the lobby and while a hunt is paused.</summary>
    public partial class GameUI
    {
        enum Place { Home, Lobby, Hunt } static readonly string[] pages = { "play", "lobby", "setup", "settings", "how", "story" };
        VisualElement nav; string open = "play"; Place place = (Place)(-1); Label status, lobbyAddress, lobbyNote, lobbyRules, setupNote; Button start, find; VisualElement players; readonly List<VisualElement> offline = new(); readonly List<Action> refresh = new(), ruleRows = new(); MatchRules shownRules; bool shownFixed; VisualElement codeCard; Label codeText, codeAbout; Button codeCopy; float copied = -9;

        void BuildMenu()
        {
            nav = Q<VisualElement>("nav"); status = Q<Label>("status"); lobbyAddress = Q<Label>("lobby-address"); lobbyNote = Q<Label>("lobby-note"); lobbyRules = Q<Label>("lobby-rules"); setupNote = Q<Label>("setup-note"); start = Q<Button>("start"); find = Q<Button>("find"); players = Q<VisualElement>("players"); place = (Place)(-1); Q<VisualElement>("shade").generateVisualContent += Shade;
            var nm = Q<TextField>("name"); nm.value = PlayerPrefs.GetString("wg.name", "Player"); nm.RegisterValueChangedCallback(e => PlayerPrefs.SetString("wg.name", e.newValue)); codeCard = Q<VisualElement>("code-card"); codeText = Q<Label>("code-text"); codeAbout = Q<Label>("code-about"); codeCopy = Q<Button>("code-copy"); codeCopy.clicked += () => { GUIUtility.systemCopyBuffer = Matchmaker.Instance.Code; copied = Time.unscaledTime; };
            var code = Q<TextField>("code"); void Enter() => Matchmaker.Instance.Join(code.value); code.RegisterValueChangedCallback(e => { string t = Matchmaker.Tidy(e.newValue); if (t != e.newValue) code.SetValueWithoutNotify(t); }); code.RegisterCallback<KeyDownEvent>(e => { if (e.keyCode is KeyCode.Return or KeyCode.KeypadEnter) { e.StopPropagation(); Enter(); } }, TrickleDown.TrickleDown);
            find.clicked += () => { var mk = Matchmaker.Instance; if (mk.Searching) mk.Stop(); else mk.Find(); }; offline.Clear(); foreach (var n in new[] { "host", "join", "practice-hunter", "practice-monkey" }) offline.Add(Q<Button>(n)); Q<Button>("host").clicked += () => Matchmaker.Instance.Host(); Q<Button>("join").clicked += Enter; Q<Button>("practice-hunter").clicked += () => NetBoot.Instance.Practise(Practice.AsHunter); Q<Button>("practice-monkey").clicked += () => NetBoot.Instance.Practise(Practice.AsMonkey); start.clicked += () => MatchManager.Instance.StartRound();
            Rules(); Options(); HowTo(); Q<Label>("story-text").text = Story; Q<Label>("version").text = "Version " + Application.version;
        }

        const string Story = "We raised seven monkeys in the glass chambers. They learned to count, to wave, and to laugh at the right moment. Last night we found out that they had also learned how the locks work.\n\nOne chamber is broken from the inside, and there is a hole in the back wall. The wild monkeys on this island look just like ours, and ours know it.\n\nEach of them has a chip under the skin. A tracker reads it, but only roughly, and not through water. The supply crates are scattered all over the island. In one of them lies a rifle with a drum of fifty rounds, and it must not end up in the wrong hands. Or paws.\n\nThe hunters land at the beach tonight. All the monkeys have to do is last until morning.";

        // ------------------------------------------------------------ tabs
        void Tabs(Place now)
        {
            if (place == now) return; place = now; nav.Clear(); void Tab(string page, string text) { var b = new Button(() => Open(page)) { text = text, name = "tab-" + page }; b.AddToClassList("tab"); nav.Add(b); } void Act(string text, Action go) { var b = new Button(go) { text = text }; b.AddToClassList("tab"); nav.Add(b); }
            if (now == Place.Hunt) Act("Back to the hunt", () => Pause(false)); if (now == Place.Home) Tab("play", "Play"); if (now == Place.Lobby) Tab("lobby", "Lobby"); Tab("setup", now == Place.Hunt ? "Rules" : "Match setup"); Tab("settings", "Settings"); Tab("how", "How to play"); Tab("story", "The story"); if (now == Place.Home) Act("Quit", Application.Quit); else Act("Leave the game", Leave); string c = Matchmaker.Instance ? Matchmaker.Instance.Code : ""; if (now == Place.Hunt && c != "") { var l = new Label("Game code  " + c); l.AddToClassList("nav-code"); nav.Add(l); }
            Open(now switch { Place.Home => "play", Place.Lobby => "lobby", _ => "settings" });
        }
        void Open(string page) { open = page; foreach (var p in pages) Show(Q<VisualElement>("page-" + p), p == page); foreach (var c in nav.Children()) c.EnableInClassList("open", c.name == "tab-" + page); if (page is "settings" or "setup") foreach (var r in refresh) r(); }

        void Menu(bool online, bool playing)
        {
            Tabs(!online ? Place.Home : playing ? Place.Hunt : Place.Lobby); status.text = NetBoot.Instance.Status; if (!online) { var mk = Matchmaker.Instance; if (!mk) return; string t = mk.Searching ? "Stop looking" : "Find a game"; if (find.text != t) find.text = t; find.SetEnabled(mk.Searching || !mk.Busy); foreach (var b in offline) b.SetEnabled(!mk.Busy); } else if (!playing) Lobby();
            var r = Now; bool still = Fixed; if (!r.Equals(shownRules) || still != shownFixed) { shownRules = r; shownFixed = still; foreach (var a in ruleRows) a(); }
        }

        void Lobby()
        {
            bool host = NetworkManager.Singleton.IsServer, all = mm.IsPublic; int n = PlayerSession.All.Count; var r = mm.Rules; string code = Matchmaker.Instance.Code; Show(codeCard, code != ""); if (code != "") { codeText.text = code; codeAbout.text = host ? "Give your friends this code" : "Friends can join with this code"; codeCopy.text = Time.unscaledTime < copied + 1.6f ? "Copied" : "Copy"; } lobbyAddress.text = all ? "Public game. New players join by themselves." : host ? "Start whenever everybody is here." : "Waiting for the host to start"; Show(start, host && !all); start.SetEnabled(n >= 1); var (people, bots, _) = MatchManager.Sides(n, r); int hunters = people + bots, wait = Mathf.CeilToInt(mm.TimeLeft);
            lobbyNote.text = all ? (n < 2 ? $"Nobody else is here yet. A bot will hunt you in {wait} while you wait." : $"The hunt starts in {wait}") : people == 0 ? (bots == 1 ? "You can start alone: a bot will hunt you." : $"You can start alone: {bots} bots will hunt you.") : hunters == 1 ? "One of you will be the hunter." : $"{(hunters == 2 ? "Two" : "Three")} of you will be hunters."; lobbyRules.text = Sum(r);
            while (players.childCount > n) players.RemoveAt(players.childCount - 1); while (players.childCount < n) { var l = new Label(); l.AddToClassList("player"); players.Add(l); } for (int i = 0; i < n; i++) ((Label)players[i]).text = PlayerSession.All[i].Title + (PlayerSession.All[i] == PlayerSession.Local ? " (you)" : "");
        }
        /// <summary>What these rules mean for a round, in one sentence.</summary>
        string Forecast(MatchRules r)
        {
            var c = GameConfig.Get; int people = mm && mm.IsSpawned ? PlayerSession.All.Count : 0; string who; int hunters, hidden; if (people > 1) { var (h, bots, fill) = MatchManager.Sides(people, r); hunters = h + bots; hidden = people - h + fill; who = "With everybody here"; } else { hidden = Mathf.Max(1, r.bots); hunters = r.Hunters(hidden + 1); who = "In practice"; }
            float s = c.HuntSeconds(hidden, hunters, r); return $"{who}: {hunters} {(hunters == 1 ? "hunter" : "hunters")} against {hidden} hidden {(hidden == 1 ? "monkey" : "monkeys")} among {c.WildMonkeys(hidden, r)} wild ones, for {Mathf.FloorToInt(s / 60)}:{Mathf.FloorToInt(s % 60):00} minutes. Catching {c.CatchGoal(hidden)} wins it for the {(hunters == 1 ? "hunter" : "hunters")}.";
        }
        /// <summary>Only what differs from a normal night.</summary>
        static string Sum(MatchRules r) { var t = new List<string>(); foreach (var w in MatchRules.Rows) { int v = w.get(r); if (v == w.normal || w.title.StartsWith("Bots in practice")) continue; t.Add(w.title + ": " + w.names[Mathf.Min(v, w.names.Length - 1)].ToLowerInvariant()); } return t.Count == 0 ? "The normal ones." : string.Join("\n", t); }

        // ------------------------------------------------------------ rows
        static VisualElement Row(VisualElement to, string title, string about, VisualElement control) { var r = new VisualElement(); r.AddToClassList("row"); var t = new VisualElement(); t.AddToClassList("row-text"); var a = new Label(title); a.AddToClassList("row-title"); t.Add(a); if (about != null) { r.AddToClassList("tall"); var b = new Label(about); b.AddToClassList("row-about"); t.Add(b); } r.Add(t); r.Add(control); to.Add(r); return r; }
        static void Head(VisualElement to, string t) { var l = new Label(t); l.AddToClassList("section"); if (to.childCount == 0) l.AddToClassList("first"); to.Add(l); }
        static (VisualElement box, Action draw) Stepper(Func<int> get, Action<int> set, string[] names, Func<bool> fixedNow) { var box = new VisualElement(); box.AddToClassList("step"); Label v = new(); Button less = null, more = null; void Draw() { int i = Mathf.Clamp(get(), 0, names.Length - 1); v.text = names[i]; less.SetEnabled(i > 0); more.SetEnabled(i < names.Length - 1); box.EnableInClassList("fixed", fixedNow()); } less = new Button(() => { set(get() - 1); Draw(); }) { text = "<" }; more = new Button(() => { set(get() + 1); Draw(); }) { text = ">" }; box.Add(less); box.Add(v); box.Add(more); Draw(); return (box, Draw); }

        /// <summary>The rules on show: the host's while in a game, otherwise the ones this player keeps for their own games.</summary>
        MatchRules Now => mm && mm.IsSpawned ? mm.Rules : MatchRules.Saved; bool Fixed => mm && mm.IsSpawned && (!mm.IsServer || mm.IsPublic || mm.Phase != Phase.Lobby);
        void Change(MatchRules r) { if (Fixed) return; if (mm && mm.IsSpawned) mm.Rules = r; else MatchRules.Saved = r; }
        void Rules()
        {
            var to = Q<ScrollView>("setup-rows"); to.Clear(); ruleRows.Clear(); refresh.Clear(); foreach (var w in MatchRules.Rows) { var row = w; var (box, draw) = Stepper(() => row.get(Now), v => { var r = Now; row.set(ref r, (byte)v); Change(r); foreach (var a in ruleRows) a(); }, row.names, () => Fixed); Row(to, row.title, row.about, box); ruleRows.Add(draw); }
            var reset = Q<Button>("setup-reset"); var sum = new Label(); sum.AddToClassList("sum"); reset.parent.Insert(reset.parent.IndexOf(reset), sum); reset.clicked += () => { Change(MatchRules.Standard); foreach (var a in ruleRows) a(); }; void Note() { setupNote.text = !Fixed ? "For the games you host and for practice. Public games always use the normal rules." : mm.IsPublic ? "Public games always use the normal rules." : mm.Phase != Phase.Lobby ? "The host can change these between two hunts." : "The host picks the rules."; Show(reset, !Fixed); sum.text = Forecast(Now); } ruleRows.Add(Note); refresh.AddRange(ruleRows); Note();
        }
        void Options()
        {
            var to = Q<ScrollView>("settings-rows"); to.Clear(); void Slide(Settings.Value v) { var box = new VisualElement(); box.AddToClassList("slide"); var s = new Slider(v.min, v.max); var l = new Label(); void Draw() { s.SetValueWithoutNotify(v); l.text = v.unit != "" ? Mathf.RoundToInt(v) + v.unit : Mathf.RoundToInt(v * 100) + " %"; } s.RegisterValueChangedCallback(e => { v.Now = e.newValue; Draw(); }); box.Add(s); box.Add(l); Row(to, v.title, null, box); refresh.Add(Draw); Draw(); } void Pick(Settings.Choice c) { var (box, draw) = Stepper(() => c, v => c.Now = v, c.names, () => false); Row(to, c.title, null, box); refresh.Add(draw); }
            Head(to, "Controls"); Slide(Settings.Look); Pick(Settings.Invert); Slide(Settings.View); Pick(Settings.Sway); Pick(Settings.Hints); Head(to, "Sound"); Slide(Settings.Master); Slide(Settings.Effects); Slide(Settings.Nature); Head(to, "Picture"); Slide(Settings.Brightness); Pick(Settings.Quality); Pick(Settings.Sharp); Pick(Settings.Frames); Pick(Settings.Window); Q<Button>("settings-reset").clicked += () => { Settings.Reset(); foreach (var a in refresh) a(); };
        }
        void HowTo()
        {
            var to = Q<VisualElement>("how"); to.Clear(); void Side(string title, string goal, params (string, string)[] rows) { var s = new VisualElement(); s.AddToClassList("how-side"); var a = new Label(title); a.AddToClassList("how-title"); s.Add(a); var g = new Label(goal); g.AddToClassList("how-goal"); s.Add(g); foreach (var (k, t) in rows) { var r = new VisualElement(); r.AddToClassList("how-row"); var b = new Label(k); b.AddToClassList("key"); r.Add(b); r.Add(new Label(t)); s.Add(r); } to.Add(s); }
            Side("Monkeys", "Leave the laboratory, blend in with the wild monkeys, and still be free when the time runs out.", ("Space", "Jump, or pull yourself up"), ("E", "Take, open, step onto a branch"), ("Ctrl", "Hang from a branch and swing"), ("Click", "Throw a banana, or the rifle"), ("Right", "Poop in your hand, then click to throw it"), ("1 to 5", "Laugh, dance, wave, chest, flip"), ("Shift", "Run, which looks suspicious"), ("Bar", "Leaping tires you. Rest on a branch or the ground"), ("Grass", "Move slowly in tall grass and you are hard to see"));
            Side("Hunters", "Catch half of the monkeys, rounded down, before the time runs out. Wild animals cost you five seconds each.", ("Click", "Shoot. Head and body bring an animal down, a leg only slows it"), ("Right", "Aim. Scroll zooms the sniper rifle"), ("3", "Knife: click to slash, right to stab"), ("T", "Take out a tracker. Turn until the dot is at the top"), ("V", "Whistle: wild monkeys freeze"), ("E", "Search furniture, pry open crates"), ("Q", "Switch weapon"), ("F", "Flashlight"), ("G", "Throw peanuts"), ("Space", "Jump, or climb onto a ledge"));
        }

        /// <summary>Darkens the left of the picture, softly, so the scene stays visible.</summary>
        static void Shade(MeshGenerationContext c)
        {
            var r = c.visualElement.contentRect; if (r.width < 2) return; float[] x = { 0, .28f, .62f, 1 }, a = { .72f, .50f, .10f, .16f }; var m = c.Allocate(8, 18); for (int i = 0; i < 4; i++) for (int k = 0; k < 2; k++) m.SetNextVertex(new Vertex { position = new Vector3(r.width * x[i], r.height * k, Vertex.nearZ), tint = new Color(.045f, .040f, .050f, a[i]) }); for (int i = 0; i < 3; i++) { ushort o = (ushort)(i * 2); m.SetNextIndex(o); m.SetNextIndex((ushort)(o + 2)); m.SetNextIndex((ushort)(o + 1)); m.SetNextIndex((ushort)(o + 1)); m.SetNextIndex((ushort)(o + 2)); m.SetNextIndex((ushort)(o + 3)); }
        }
    }
}

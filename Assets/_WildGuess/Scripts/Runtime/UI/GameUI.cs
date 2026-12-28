using System.Collections.Generic;
using System.Linq;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.UIElements;

namespace WildGuess
{
    /// <summary>The heads-up display. The menu is in GameMenu.cs.</summary>
    [RequireComponent(typeof(UIDocument))]
    public partial class GameUI : MonoBehaviour
    {
        VisualElement root, hud, menu, blind, results, scope, scopeArt, sight, sightArt, lungs, lungsFill, feed, cross, mark, prompt, hold, holdFill, weapon, shells, keys, leap, splat, splatRest, tags, carried, stamina, staminaFill, kit, studyBar, studyFill, intro; Label alert, study, carriedText, clip, sightZoom, sightNote, blindText, introTitle, introText; float splatSeed, verdictAt = -9; string verdict; readonly Dictionary<Huntable, Label> tagOf = new(); Label role, time, count, promptText, weaponName, reserve, blindTime, resultTitle, resultText, zoom; bool paused; float markOff; HunterArsenal ars; MatchManager mm; string keysFor; Phase? seen; int lastTick;
        T Q<T>(string n) where T : VisualElement => root.Q<T>(n); static void Show(VisualElement e, bool on) => e.EnableInClassList("hidden", !on);

        void OnEnable()
        {
            root = GetComponent<UIDocument>().rootVisualElement; hud = Q<VisualElement>("hud"); menu = Q<VisualElement>("menu"); blind = Q<VisualElement>("blind"); results = Q<VisualElement>("results"); scope = Q<VisualElement>("scope"); scopeArt = Q<VisualElement>("scope-art"); sight = Q<VisualElement>("sight"); sightArt = Q<VisualElement>("sight-art"); lungsFill = Q<VisualElement>("lungs-fill"); lungs = lungsFill.parent; feed = Q<VisualElement>("feed"); cross = Q<VisualElement>("cross"); mark = Q<VisualElement>("mark"); prompt = Q<VisualElement>("prompt"); hold = Q<VisualElement>("hold"); holdFill = Q<VisualElement>("hold-fill"); weapon = Q<VisualElement>("weapon"); shells = Q<VisualElement>("shells"); keys = Q<VisualElement>("keys"); leap = Q<VisualElement>("leap"); splat = Q<VisualElement>("splat"); splatRest = Q<VisualElement>("splat-rest"); tags = Q<VisualElement>("tags"); carried = Q<VisualElement>("carried"); stamina = Q<VisualElement>("stamina"); staminaFill = Q<VisualElement>("stamina-fill"); kit = Q<VisualElement>("kit"); studyBar = Q<VisualElement>("study-bar"); studyFill = Q<VisualElement>("study-fill"); intro = Q<VisualElement>("intro");
            alert = Q<Label>("alert"); study = Q<Label>("study"); carriedText = Q<Label>("carried-text"); clip = Q<Label>("clip"); sightZoom = Q<Label>("sight-zoom"); sightNote = Q<Label>("sight-note"); blindText = Q<Label>("blind-text"); introTitle = Q<Label>("intro-title"); introText = Q<Label>("intro-text"); role = Q<Label>("role"); time = Q<Label>("time"); count = Q<Label>("count"); promptText = Q<Label>("prompt-text"); weaponName = Q<Label>("weapon-name"); reserve = Q<Label>("reserve"); blindTime = Q<Label>("blind-time"); resultTitle = Q<Label>("result-title"); resultText = Q<Label>("result-text"); zoom = Q<Label>("zoom");
            splat.generateVisualContent += DrawMash; splatRest.generateVisualContent += DrawSplat; scopeArt.generateVisualContent += DrawScope; sightArt.generateVisualContent += DrawSight; tagOf.Clear(); had.Clear(); keysFor = null; HunterAvatar.Verdict += Told; BuildMenu();
        }
        void OnDisable() => HunterAvatar.Verdict -= Told;
        void Told(Huntable h, bool player) { verdict = player ? "That one is a player!" : "Only a wild monkey."; verdictAt = Time.time; if (player) Line("A telescope found a player. The mark fades in a few seconds.", true); }
        void Leave() { paused = false; NetBoot.Instance.Leave(); } void Pause(bool on) { paused = on; GameInput.Capture(!on); }

        void Update()
        {
            var boot = NetBoot.Instance; if (!boot) return; if (mm != MatchManager.Instance) { if (mm) mm.Feed -= Line; mm = MatchManager.Instance; if (mm) mm.Feed += Line; seen = null; } var ph = mm ? mm.Phase : Phase.Lobby; bool on = boot.Online && mm, playing = on && ph != Phase.Lobby;
            if (seen != ph || !on) { if (on && seen != ph) { if (ph == Phase.Lobby) GameInput.Capture(false); else if (!paused) GameInput.Capture(true); if (ph == Phase.Results) Results(); } seen = on ? ph : null; }
            if (playing && GameInput.Menu.WasPressedThisFrame()) Pause(!paused); if (playing && !paused && !GameInput.Playing && GameInput.Fire.WasPressedThisFrame()) GameInput.Capture(true); if (!playing) paused = false;
            Show(menu, !playing || paused); Show(hud, playing); if (!playing || paused) Menu(on, playing); var h = HunterAvatar.Local; var m = MonkeyAvatar.Local;
            Show(blind, ph == Phase.Hiding && h); Show(results, playing && ph == Phase.Results); if (!playing) { Show(scope, false); Show(sight, false); return; }
            int s = Mathf.CeilToInt(mm.TimeLeft); time.text = ph == Phase.Results ? "" : $"{s / 60}:{s % 60:00}"; time.EnableInClassList("low", ph == Phase.Hunt && s <= 30); blindTime.text = s.ToString(); if (s != lastTick) { lastTick = s; if (s is > 0 and <= 5 && ph is Phase.Hiding or Phase.Hunt && s <= 5) Sfx.Ui(GameConfig.Get.tick, .4f); }
            role.text = mm.Warmup && ph != Phase.Results ? "Warm-up until somebody joins" : h ? "You are the hunter" : m ? (m.Hunt.IsDown ? "You were caught" : ph == Phase.Hiding ? "Get out and blend in" : "Act like a wild monkey, and last until morning") : SceneCamera.Watching != null ? "Watching " + SceneCamera.Watching : ""; count.text = $"{mm.MonkeysLeft} of {mm.MonkeysTotal} players hidden" + (ph == Phase.Hunt && mm.MonkeysTotal > 1 ? h ? $"\nCatch {mm.StillNeeded} more" : $"\nThe hunters need {mm.StillNeeded} more" : ""); Keys(Settings.Hints == 0 ? "" : h ? h.Swimming ? "hSwim" : h.GetComponent<HunterPlayer>() is { Scoped: true } ? "hScope" : h.Arsenal.Def is { melee: true } ? "hKnife" : h.Has(Gadget.Monkey) || h.Has(Gadget.Rifle) ? "hTrack" : "h" : m ? "m" + m.Mode + (m.Rifle ? "Rifle" : m.Dung ? "Dung" : "") : "s");
            var hp = h ? h.GetComponent<HunterPlayer>() : null; bool tele = hp && hp.OnTelescope; Show(scope, tele); zoom.text = tele ? "Scroll to zoom. Press E to step away." : ""; bool sighted = hp && hp.Scoped; Show(sight, sighted); if (sighted) Sighting(hp); Show(cross, hp && !tele && hp.AimT < .6f); string pr = hp ? hp.Prompt : null; var mp = m ? m.GetComponent<MonkeyPlayer>() : null; pr ??= mp ? mp.Prompt : null; Show(prompt, pr != null); if (pr != null) { promptText.text = pr; float held = hp ? hp.Held : mp ? mp.Held : 0; Show(hold, held > 0); holdFill.style.width = Length.Percent(held * 100); } Show(weapon, h && !tele); if (h) Weapon(h.Arsenal);
            bool aim = mp && mp.Target.Valid && Camera.main.WorldToViewportPoint(mp.TargetPoint).z > .5f; Show(leap, aim); if (aim) { var at = RuntimePanelUtils.CameraTransformWorldToPanel(leap.panel, mp.TargetPoint, Camera.main); leap.style.translate = new Translate(at.x, at.y); }
            Kit(h, m); Alert(h, m, mp); Tags(h, ph); Carried(h); Tired(h, m); Lore(h, m, ph); if (tele) Studying(hp, h); Mash(h && hp ? h : null); leap.EnableInClassList("prime", mp && mp.Prime);
            if (markOff > 0 && Time.time > markOff) { markOff = 0; Show(mark, false); }
        }

        void Results()
        {
            var r = PlayerSession.Local ? PlayerSession.Local.Role : Role.None; bool won = mm.HuntersWon == (r == Role.Hunter); resultTitle.text = mm.HuntersWon ? "The hunters win" : "The monkeys survive"; int caught = mm.MonkeysTotal - mm.MonkeysLeft; resultText.text = $"{caught} of {mm.MonkeysTotal} players caught\n{mm.Shots} {(mm.Shots == 1 ? "shot" : "shots")} fired, {mm.Wasted} on wild animals"; Sfx.Ui(won ? GameConfig.Get.win : GameConfig.Get.lose);
        }

        void Weapon(HunterArsenal a)
        {
            if (ars != a) { if (ars) ars.HitMark -= Mark; ars = a; ars.HitMark += Mark; } var d = a.Def; weaponName.text = d == null ? "No weapon" : a.Reloading ? "Reloading" : d.title; int n = d?.clip ?? 0; bool steel = d is { melee: true }; bool many = n > 12; Show(clip, many); if (many) { clip.text = a.Current.clip.ToString(); n = 0; } while (shells.childCount > n) shells.RemoveAt(shells.childCount - 1); while (shells.childCount < n) { var e = new VisualElement(); e.AddToClassList("shell"); shells.Add(e); } for (int i = 0; i < n; i++) shells[i].EnableInClassList("spent", i >= a.Current.clip); reserve.text = d == null || steel ? "" : a.Current.reserve.ToString();
        }
        void Mark(WildGuess.Mark m) { if (m == WildGuess.Mark.Touch && Time.time < markOff - .22f) return; mark.EnableInClassList("good", m == WildGuess.Mark.Player); mark.EnableInClassList("touch", m == WildGuess.Mark.Touch); Show(mark, true); markOff = Time.time + (m == WildGuess.Mark.Touch ? .22f : .45f); }
        void Line(string t, bool good) { var l = new Label(t); l.AddToClassList("line"); if (good) l.AddToClassList("good"); feed.Add(l); l.schedule.Execute(() => l.RemoveFromHierarchy()).StartingIn(5000); while (feed.childCount > 4) feed.RemoveAt(0); }

        void Keys(string id)
        {
            if (keysFor == id) return; keysFor = id; keys.Clear(); void K(string k, string t) { var r = new VisualElement(); r.AddToClassList("keyrow"); var a = new Label(k); a.AddToClassList("key"); r.Add(a); r.Add(new Label(t)); keys.Add(r); }
            switch (id)
            {
                case "h": case "hTrack": K("F", "Flashlight"); if (id == "hTrack") K("T", "Tracker"); K("Shift", "Run"); K("Right mouse", "Aim"); K("R", "Reload"); K("Q", "Switch weapon"); K("3", "Knife"); K("V", "Whistle: wild monkeys freeze"); K("G", "Throw peanuts"); break;
                case "hKnife": K("Click", "Slash"); K("Right mouse", "Stab, further but slower"); K("Q", "Back to your gun"); K("F", "Flashlight"); K("Shift", "Run"); K("V", "Whistle: wild monkeys freeze"); break; case "hSwim": K("W", "Swim"); K("Space", "Climb out onto something"); break; case "hScope": K("Scroll", "Zoom"); K("Shift", "Hold your breath"); break;
                case "mSwim": K("W", "Swim"); K("Space", "Climb out onto something"); break; case "mSwimRifle": case "mGroundRifle": case "mBranchRifle": case "mHangRifle": case "mClimbRifle": case "mAirRifle": K("Click", "Throw the rifle where you look"); K("", "The hunters can see it while you carry it"); break;
                case "mGroundDung": case "mBranchDung": case "mHangDung": case "mClimbDung": case "mAirDung": case "mZipDung": K("Click", "Throw your poop where you look"); K("Space", id == "mHangDung" ? "Let go" : "Jump"); if (id == "mGroundDung") K("Shift", "Run"); break;
                case "mGround": K("Shift", "Run"); K("Space", "Jump, or climb onto something"); K("Click", "Throw a banana"); K("Right mouse", "Poop into your hand, then click to throw it"); K("1 to 5", "Laugh, dance, wave, chest, flip"); break; case "mClimb": K("W S", "Climb"); K("E", "Step onto a branch"); K("Space", "Leap where you look"); break;
                case "mBranch": K("Ctrl", "Hang and swing"); K("Space", "Leap where you look"); K("Right mouse", "Poop into your hand, then click to throw it"); K("1 to 5", "Laugh, dance, wave, chest, flip"); break; case "mZip": K("Space", "Let go"); break; case "mHang": K("W", "Swing"); K("Space", "Let go, best at the front of the swing"); K("E", "Pull up onto the branch"); K("Ctrl", "Drop"); break; case "s": K("Click", "Watch someone else"); break;
            }
        }

        // ------------------------------------------------------------ pockets, trackers, warnings
        readonly List<(string, bool)> had = new(), has = new();
        void Kit(HunterAvatar h, MonkeyAvatar m)
        {
            has.Clear(); if (h) { int w = Mathf.CeilToInt(h.WhistleWait); has.Add((w > 0 ? $"Whistle in {w}" : "Whistle ready", w == 0)); if (h.Peanuts > 0) has.Add(($"Peanuts: {h.Peanuts}", true)); int c = Mathf.CeilToInt(h.CoffeeLeft); if (c > 0) has.Add(($"Coffee: faster for {c}", true)); if (h.StinkLeft > 0) has.Add(("You stink. The sea washes it off.", false)); foreach (var g in new[] { Gadget.Monkey, Gadget.Rifle }) if (h.Has(g)) has.Add(($"{(g == Gadget.Monkey ? "Monkey" : "Rifle")} tracker: {Mathf.CeilToInt(h.Charge(g) * 20) * 5} %", h.Shown == g)); } else if (m && !m.Hunt.IsDown) { if (m.Rifle) has.Add(("You carry the drum rifle", true)); else has.Add((m.Bananas == 0 ? "No bananas to throw" : $"Bananas to throw: {m.Bananas}", m.Bananas > 0)); if (m.Dung) has.Add(("Poop in your hand: click to throw", true)); else if (!m.Rifle) { int w = Mathf.CeilToInt(m.DungWait); bool sit = m.Mode is not (MoveMode.Hang or MoveMode.Climb or MoveMode.Zip or MoveMode.Swim); has.Add((w > 0 ? $"Next poop in {w}" : sit ? "Poop ready: right mouse or G" : "To poop, stand on the ground or a branch", w == 0 && sit)); } if (m.Motor.Flow > 0) has.Add(($"Swing streak: {m.Motor.Flow}", true)); }
            bool same = had.Count == has.Count; for (int i = 0; same && i < has.Count; i++) same = had[i] == has[i]; if (same) return; had.Clear(); had.AddRange(has); kit.Clear(); foreach (var (t, on) in has) { var l = new Label(t); if (!on) l.AddToClassList("off"); kit.Add(l); }
        }
        void Alert(HunterAvatar h, MonkeyAvatar m, MonkeyPlayer mp)
        {
            string t = null; bool ok = false; if (mp && !m.Hunt.IsDown) { if (mp.Whistled > 0) { ok = mp.Holding; t = ok ? "Good. Hold still." : "The hunter whistled! Stand still like the wild ones."; } else if (mp.Watched > 0) t = "You feel watched. Act wild, or get out of sight."; else if (mp.Tracked > 0) t = "Your chip is itching. A tracker points your way."; else if (m.Motor.Spent && m.Mode != MoveMode.Swim) t = m.Mode == MoveMode.Hang ? "Out of breath, and your grip is slipping. Press E to climb up." : mp.Weak > 0 ? "Too tired to leap. Sit still to catch your breath." : null; else if (m.Mode == MoveMode.Swim && m.Motor.Tired > .75f) t = "You are getting tired. The current will take you back."; else if (m.Hidden) { ok = true; t = "Hidden in the tall grass. Keep low and slow."; } } else if (h && h.SlipLeft > 0) t = "You slipped on a banana peel."; else if (h && h.Swimming && h.Tired > .75f) t = "You are getting tired. The current will take you back."; else if (h && h.Shown != Gadget.None && h.Signal == 0 && Time.time - h.ReadAt < 4) t = h.Shown == Gadget.Monkey ? "No signal. Water swallows it." : "No signal. The rifle may be in the sea."; Show(alert, t != null); if (t != null) alert.text = t; alert.EnableInClassList("good", ok);
        }
        void Studying(HunterPlayer hp, HunterAvatar h)
        {
            bool told = Time.time - verdictAt < 3; float w = h.StudyWait; study.text = told ? verdict : w > 0 ? $"Your eyes need a rest: {Mathf.CeilToInt(w)}" : hp.Subject ? "Keep it in the middle" : "Find a monkey and keep it in the middle"; Show(studyBar, !told && w <= 0 && hp.Subject); studyFill.style.width = Length.Percent(hp.Studied * 100);
        }
        /// <summary>While a monkey carries the drum rifle, every hunter sees where it is, also past the edge of the screen.</summary>
        void Carried(HunterAvatar h)
        {
            var r = h ? Item.Rifle : null; bool on = r && r.Carried && mm.Phase == Phase.Hunt; Show(carried, on); if (!on) return; var cam = Camera.main; var p = r.transform.position + Vector3.up * .7f; var v = cam.WorldToViewportPoint(p); if (v.z < 0) { v.x = 1 - v.x; v.y = 1 - v.y; } if (v.z < 0 || v.x is < .05f or > .95f || v.y is < .14f or > .86f) { var o = new Vector2(v.x - .5f, v.y - .5f); if (v.z < 0 && o.sqrMagnitude < 1e-4f) o = Vector2.down; o *= Mathf.Min(.43f / Mathf.Max(1e-4f, Mathf.Abs(o.x)), .34f / Mathf.Max(1e-4f, Mathf.Abs(o.y))); v = new Vector3(o.x + .5f, o.y + .5f, 1); }
            carriedText.text = $"Drum rifle, {Mathf.RoundToInt(Vector3.Distance(p, h.transform.position))} m"; var size = hud.contentRect.size; carried.style.translate = new Translate(v.x * size.x, (1 - v.y) * size.y);
        }
        void Tired(HunterAvatar h, MonkeyAvatar m) { bool on = h && h.Swimming || m && !m.Hunt.IsDown && (m.Mode == MoveMode.Swim || m.Motor.Tired > .02f); Show(stamina, on); stamina.EnableInClassList("worn", m && m.Motor.Spent); if (!on) return; float left = 1 - (h ? h.Tired : m.Motor.Tired); staminaFill.style.width = Length.Percent(left * 100); stamina.EnableInClassList("low", left < .25f); }
        void Sighting(HunterPlayer hp) { sightZoom.text = $"{hp.Magnify:0.0}×"; sightNote.text = "Shift: hold your breath    Scroll: zoom"; Show(sightNote, Settings.Hints == 1); lungsFill.style.width = Length.Percent(hp.Lungs * 100); lungs.EnableInClassList("low", hp.Lungs < .3f); }
        /// <summary>A few lines at the start that say who you are tonight.</summary>
        void Lore(HunterAvatar h, MonkeyAvatar m, Phase ph)
        {
            bool on = m && ph == Phase.Hiding; if (h && ph == Phase.Hiding) { var d = h.Arsenal.Def; string gun = d == null ? "You carry nothing yet." : $"You carry a pistol with {h.Arsenal.TotalAmmo} rounds, and a knife."; blindText.text = $"Special monkeys have broken out of Laboratory 07 and are mixing with the wild ones. {gun} Every wild animal you shoot costs you {GameConfig.Get.wildPenalty:0} seconds.\n\n" + (mm.Rules.trackers > 0 ? "Search the houses for a tracker that reads their chips. " : "Search the houses. ") + (mm.Rules.rifle > 0 ? "A rifle with a drum of fifty rounds is nailed into one of the supply crates. Find it before the monkeys carry it off." : "A sniper rifle waits somewhere high up."); }
            if (!on) { Show(intro, false); return; } bool late = mm.TimeLeft < mm.Rules.HeadStart - 11; Show(intro, true); intro.EnableInClassList("away", late); introTitle.text = $"You are Subject {(NetworkManager.Singleton.LocalClientId * 7 + 7) % 40:00}"; introText.text = "The glass is broken and the alarm is on. Get out of the laboratory, find some wild monkeys, and do what they do. The hunters land at the beach. Last until morning.";
        }
        /// <summary>Labels over monkeys that somebody looked at through a telescope. Only hunters see them.</summary>
        void Tags(HunterAvatar h, Phase ph)
        {
            var cam = Camera.main; for (int i = Huntable.Marked.Count - 1; i >= 0; i--)
            {
                var q = Huntable.Marked[i]; bool keep = h && q && !q.IsDown && Time.time < q.MarkedUntil && ph != Phase.Results; if (!tagOf.TryGetValue(q, out var l) && keep) { l = new Label(q.MarkedPlayer ? "Player" : "Wild"); l.AddToClassList(q.MarkedPlayer ? "tag-player" : "tag-wild"); tags.Add(l); tagOf[q] = l; } if (!keep) { if (l != null) { l.RemoveFromHierarchy(); tagOf.Remove(q); } Huntable.Marked.RemoveAt(i); continue; }
                var p = q.Centre + Vector3.up * .75f; var v = cam.WorldToViewportPoint(p); bool on = v.z > .5f; Show(l, on); if (!on) continue; var at = RuntimePanelUtils.CameraTransformWorldToPanel(tags.panel, p, cam); l.style.translate = new Translate(at.x - 28, at.y - 14); l.style.opacity = Mathf.Clamp01((q.MarkedUntil - Time.time) * .5f);
            }
            if (tagOf.Count > Huntable.Marked.Count) { foreach (var k in tagOf.Keys.Where(k => !Huntable.Marked.Contains(k)).ToList()) { tagOf[k].RemoveFromHierarchy(); tagOf.Remove(k); } }
        }
        // ------------------------------------------------------------ banana in the face
        /// <summary>First mash over nearly the whole screen, then lumps and drips that slide off.</summary>
        void Mash(HunterAvatar who)
        {
            float left = who ? who.SplatLeft : 0; if (left > 0 && (who.Smeared != mess || left > lastLeft + .2f)) { mess = who.Smeared; splatSeed = 0; bool d = mess == Mess.Dung; mash = d ? new(.335f, .190f, .075f, 1) : new(.95f, .80f, .34f, 1); mashDark = d ? new(.205f, .105f, .038f, 1) : new(.84f, .63f, .20f, 1); mashPale = d ? new(.47f, .30f, .13f, 1) : new(1, .94f, .68f, 1); peelBrown = d ? new(.62f, .52f, .22f, .9f) : new(.42f, .25f, .10f, .9f); } lastLeft = left;
            Show(splat, left > 0); Show(splatRest, left > 0); if (left <= 0) { splatSeed = 0; return; } if (splatSeed == 0) { splatSeed = Random.value * 99 + 1; splat.MarkDirtyRepaint(); splatRest.MarkDirtyRepaint(); } float t = who.SplatLength - left, slide = Mathf.InverseLerp(1.25f, 2.3f, t), hit = 1 + .10f * Mathf.Exp(-t * 16);
            splat.style.opacity = 1 - Mathf.SmoothStep(0, 1, slide); splat.style.scale = new Scale(new Vector3(hit, hit, 1)); splat.style.translate = new Translate(0, slide * slide * 260); splatRest.style.opacity = Mathf.Clamp01(left * 1.1f); splatRest.style.translate = new Translate(0, Mathf.Max(0, t - .9f) * 42);
        }
        Mess mess; float lastLeft; Color mash, mashDark, mashPale, peelBrown;
        static void Blob(Painter2D p, System.Random rng, Vector2 o, float R, Color col, float flat = .92f, bool path = false)
        {
            float F(float a, float b) => a + (float)rng.NextDouble() * (b - a); int n = R > 60 ? 84 : 40; float s1 = F(0, 6), s2 = F(0, 6), s3 = F(0, 6); if (!path) { p.fillColor = col; p.BeginPath(); } for (int i = 0; i <= n; i++) { float a = i * Mathf.PI * 2 / n, k = R * (1 + .15f * Mathf.Sin(a * 3 + s1) + .08f * Mathf.Sin(a * 5 + s2) + .04f * Mathf.Sin(a * 9 + s3)); var q = o + new Vector2(Mathf.Cos(a) * k, Mathf.Sin(a) * k * flat); if (i == 0) p.MoveTo(q); else p.LineTo(q); } p.ClosePath(); if (!path) p.Fill();
        }
        /// <summary>The whole pane, with a few small gaps to peek through.</summary>
        void DrawMash(MeshGenerationContext c)
        {
            var r = splat.contentRect; if (r.width < 2) return; var p = c.painter2D; var rng = new System.Random((int)(splatSeed * 1000)); float F(float a, float b) => a + (float)rng.NextDouble() * (b - a); float H = r.height, W = r.width; var gaps = new List<(Vector2, float)>(); for (int i = 0; i < 9; i++) { float a = F(0, 6.283f), d = F(.62f, .98f); gaps.Add((r.center + new Vector2(Mathf.Cos(a) * W * .5f * d, Mathf.Sin(a) * H * .5f * d), H * F(.035f, .085f))); }
            p.fillColor = mash; p.BeginPath(); p.MoveTo(new Vector2(-W * .1f, -H * .4f)); p.LineTo(new Vector2(W * 1.1f, -H * .4f)); p.LineTo(new Vector2(W * 1.1f, H * 1.1f)); p.LineTo(new Vector2(-W * .1f, H * 1.1f)); p.ClosePath(); foreach (var (o, R) in gaps) Blob(p, rng, o, R, mash, 1.25f, true); p.Fill(FillRule.OddEven);
            bool Clear(Vector2 o, float R) { foreach (var (g, q) in gaps) if (Vector2.Distance(o, g) < R * 1.25f + q * 1.5f) return false; return true; } void Lots(int n, float a, float b, Color col, float flat) { for (int i = 0; i < n; i++) { float R = H * F(a, b); var o = new Vector2(F(0, W), F(0, H)); if (Clear(o, R)) Blob(p, rng, o, R, col, flat); } }
            Lots(26, .05f, .15f, mashDark, .75f); Lots(34, .03f, .11f, mash, .9f); Lots(30, .012f, .06f, mashPale, .8f); for (int i = 0; i < 26; i++) { var o = new Vector2(F(0, W), F(0, H)); float len = H * F(.02f, .06f), a = F(-.6f, .6f); if (!Clear(o, len)) continue; p.strokeColor = peelBrown; p.lineWidth = F(2, 5); p.BeginPath(); p.MoveTo(o); p.LineTo(o + new Vector2(Mathf.Sin(a), Mathf.Cos(a)) * len); p.Stroke(); }
        }
        /// <summary>What stays on the glass for a while.</summary>
        void DrawSplat(MeshGenerationContext c)
        {
            var r = splatRest.contentRect; if (r.width < 2) return; var p = c.painter2D; var rng = new System.Random((int)(splatSeed * 1000) + 7); float F(float a, float b) => a + (float)rng.NextDouble() * (b - a); void B(Vector2 o, float R, Color col) => Blob(p, rng, o, R, col); var mid = new Vector2(r.width * F(.44f, .56f), r.height * F(.34f, .48f)); float big = r.height * .30f; B(mid, big, mash); B(mid + new Vector2(F(-.2f, .2f), F(-.1f, .2f)) * big, big * .7f, mashDark); B(mid + new Vector2(F(-.2f, .2f), F(-.3f, 0)) * big, big * .6f, mash);
            for (int i = 0; i < 26; i++) { float a = F(0, 6.28f), d = big * F(1.0f, 2.9f); B(mid + new Vector2(Mathf.Cos(a) * 1.25f, Mathf.Sin(a) * .85f) * d, big * F(.06f, .30f), i % 4 == 0 ? mashDark : mash); }
            for (int i = 0; i < 12; i++) { float x = mid.x + F(-1.1f, 1.1f) * big, len = big * F(.5f, 1.4f), w = big * F(.05f, .11f); p.fillColor = mash; p.BeginPath(); p.MoveTo(new Vector2(x - w, mid.y)); p.LineTo(new Vector2(x + w, mid.y)); p.BezierCurveTo(new Vector2(x + w * .35f, mid.y + big * .9f), new Vector2(x + w * .45f, mid.y + big * .6f + len), new Vector2(x + w * .8f, mid.y + big * .7f + len)); p.LineTo(new Vector2(x - w * .8f, mid.y + big * .7f + len)); p.BezierCurveTo(new Vector2(x - w * .45f, mid.y + big * .6f + len), new Vector2(x - w * .35f, mid.y + big * .9f), new Vector2(x - w, mid.y)); p.ClosePath(); p.Fill(); B(new Vector2(x, mid.y + big * .7f + len), w * 1.15f, mash); }
            for (int i = 0; i < 12; i++) B(mid + new Vector2(F(-.7f, .7f), F(-.7f, .7f)) * big, big * F(.06f, .20f), mashPale);
        }

        /// <summary>The scope of the sniper rifle: a wide clear circle and thin lines with marks to judge distance.</summary>
        void DrawSight(MeshGenerationContext c)
        {
            var r = sightArt.contentRect; if (r.width < 2) return; var p = c.painter2D; var o = r.center; float R = r.height * .485f; var ink = new Color(.012f, .010f, .010f); p.fillColor = ink; p.BeginPath(); p.MoveTo(Vector2.zero); p.LineTo(new Vector2(r.width, 0)); p.LineTo(new Vector2(r.width, r.height)); p.LineTo(new Vector2(0, r.height)); p.ClosePath(); p.MoveTo(o + new Vector2(R, 0)); p.Arc(o, R, 0, 360); p.ClosePath(); p.Fill(FillRule.OddEven);
            for (int i = 0; i < 6; i++) { p.strokeColor = new Color(.012f, .010f, .010f, .50f - i * .08f); p.lineWidth = R * .022f; p.BeginPath(); p.Arc(o, R * (.990f - i * .020f), 0, 360); p.Stroke(); } p.strokeColor = ink; void L(Vector2 a, Vector2 b, float w) { p.lineWidth = w; p.BeginPath(); p.MoveTo(o + a * R); p.LineTo(o + b * R); p.Stroke(); }
            foreach (var d in new[] { Vector2.left, Vector2.right, Vector2.up }) { L(d, d * .50f, 7); L(d * .50f, d * .02f, 1.6f); } L(Vector2.down, Vector2.down * .02f, 1.6f); foreach (var (d, n) in new[] { (Vector2.left, Vector2.up), (Vector2.right, Vector2.up), (Vector2.up, Vector2.right), (Vector2.down, Vector2.right) }) for (int i = 1; i < 6; i++) L(d * (i * .08f) - n * .010f, d * (i * .08f) + n * .010f, 1.8f); p.fillColor = new Color(.95f, .16f, .08f); p.BeginPath(); p.Arc(o, 2.4f, 0, 360); p.Fill();
        }

        void DrawScope(MeshGenerationContext c)
        {
            var r = scopeArt.contentRect; if (r.width < 2) return; var p = c.painter2D; var o = r.center; float R = r.height * .44f, far = r.width; p.fillColor = new Color(.02f, .015f, .01f); p.BeginPath(); p.MoveTo(new Vector2(0, 0)); p.LineTo(new Vector2(r.width, 0)); p.LineTo(new Vector2(r.width, r.height)); p.LineTo(new Vector2(0, r.height)); p.ClosePath(); p.MoveTo(o + new Vector2(R, 0)); p.Arc(o, R, 0, 360); p.ClosePath(); p.Fill(FillRule.OddEven);
            p.strokeColor = new Color(.02f, .015f, .01f, .55f); p.lineWidth = R * .05f; p.BeginPath(); p.Arc(o, R * .985f, 0, 360); p.Stroke(); p.strokeColor = new Color(.02f, .015f, .01f, .9f); void L(Vector2 a, Vector2 b, float w) { p.lineWidth = w; p.BeginPath(); p.MoveTo(o + a * R); p.LineTo(o + b * R); p.Stroke(); }
            foreach (var d in new[] { Vector2.left, Vector2.right, Vector2.up }) { L(d, d * .42f, 5); L(d * .42f, d * .03f, 1.5f); } L(Vector2.down, Vector2.down * .03f, 1.2f); for (int i = 1; i < 5; i++) L(new Vector2(-.018f, i * .085f), new Vector2(.018f, i * .085f), 1.5f);
        }
    }
}

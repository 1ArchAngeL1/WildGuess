using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    /// <summary>
    /// The moving parts of one gun: hammers, trigger, a cylinder that swings out, barrels that break open, slides, bolts, magazines, and every single round.
    /// Reloading is counted in beats: 0 to 1 opens the gun or drops the magazine, 1 to 2 loads round after round or a new magazine, 2 to 3 closes it or works the action.
    /// </summary>
    public class WeaponRig
    {
        public const float Opening = .95f, Closing = .75f; public static float ReloadTime(WeaponDef d, int rounds) => d.magazineFed ? d.reload : Opening + Closing + rounds * (d.reload - Opening - Closing) / d.clip;
        enum Round : byte { Empty, Live, Spent } readonly WeaponDef def; readonly Transform crane, cylinder, star, trigger, barrels, lever; readonly Transform[] hammers, slots; readonly GameObject[] shown; readonly Renderer[] tips; readonly Round[] state; readonly List<int> order = new(); GameObject carried; float beat = 3, spin, spinTo, shot = -9, seen = -9, open; bool loading; int put; public GameObject Model { get; } /// <summary>Held by the local player: what flies out of it has to start where the gun is seen.</summary>
        public bool Mine; Vector3 Seen(Vector3 p) => Mine ? InHand.Seen(p) : p;
        /// <summary>How far the gun moves in the hands while it is being reloaded.</summary>
        public Vector3 Shift { get; private set; } public Vector3 Tilt { get; private set; } /// <summary>The left hand has a job of its own: hold the wrist here, or the fingertips when it pinches something.</summary>
        public bool Busy { get; private set; } public bool Pinch { get; private set; } public Vector3 Left { get; private set; } /// <summary>The left hand is wrapped around a magazine.</summary>
        public bool Grab { get; private set; } /// <summary>The right hand leaves the grip to work the bolt, with its fingertips here.</summary>
        public bool RightBusy { get; private set; } public Vector3 Right { get; private set; } /// <summary>Seconds a bolt gun needs after a shot before it is ready again.</summary>
        public bool Cycling => bolt && Time.time - shot < BoltTime; const float BoltTime = 1.18f;
        readonly Transform magazine, slide, bolt, sleeve; readonly Vector3 magRest, slideRest, boltRest, magGrip, slideGrip, knob; bool emptied;

        static readonly (float, Vector3)[] RevShift = { (0, default), (.3f, new(-.055f, .055f, -.03f)), (.85f, new(-.055f, .085f, -.03f)), (1.1f, new(-.09f, .085f, .03f)), (1.95f, new(-.09f, .085f, .03f)), (2.3f, new(-.04f, .06f, -.03f)), (3, default) };
        static readonly (float, Vector3)[] RevTilt = { (0, default), (.3f, new(-26, -8, -24)), (.55f, new(-46, -10, -20)), (.85f, new(-46, -10, -16)), (1.15f, new(-34, -10, -30)), (1.95f, new(-34, -10, -30)), (2.25f, new(-10, -4, -26)), (2.5f, new(-14, 4, 16)), (3, default) };
        static readonly (float, Vector3)[] GunShift = { (0, default), (.35f, new(-.06f, .035f, -.05f)), (1.1f, new(-.075f, .075f, -.07f)), (2, new(-.075f, .075f, -.07f)), (2.35f, new(-.05f, .03f, -.03f)), (3, default) };
        static readonly (float, Vector3)[] GunTilt = { (0, default), (.3f, new(-6, -10, -10)), (.6f, new(-16, -16, -12)), (2, new(-14, -16, -10)), (2.3f, new(-20, -8, 6)), (2.5f, new(4, -2, 2)), (3, default) };
        static Vector3 At((float t, Vector3 v)[] k, float b) { for (int i = 1; i < k.Length; i++) if (b < k[i].t) return Vector3.Lerp(k[i - 1].v, k[i].v, Mathf.SmoothStep(0, 1, Mathf.InverseLerp(k[i - 1].t, k[i].t, b))); return k[^1].v; }
        static float Ease(float a, float b, float x) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(a, b, x));

        public WeaponRig(WeaponDef d, Transform holder)
        {
            def = d; Model = Object.Instantiate(d.model, holder); Model.SetActive(false); foreach (var c in Model.GetComponentsInChildren<Collider>()) Object.Destroy(c); if (d.melee) return; Transform T(string n) { foreach (var t in Model.GetComponentsInChildren<Transform>(true)) if (t.name == n) return t; return null; }
            crane = T("Crane"); cylinder = T("Cylinder"); star = T("Star"); trigger = T("Trigger"); barrels = T("Barrels"); lever = T("Lever"); magazine = T("Magazine"); slide = T("Slide"); bolt = T("Bolt"); sleeve = T("Sleeve");
            if (d.magazineFed) { hammers = new[] { T("Hammer") }; slots = new Transform[0]; shown = new GameObject[0]; tips = new Renderer[0]; state = new Round[0]; magRest = magazine.localPosition; magGrip = Middle(magazine, _ => true); if (slide) { slideRest = slide.localPosition; slideGrip = d.twoHanded ? Middle(slide, _ => true) : new Vector3(0, .014f, -.030f); } if (bolt) { boltRest = bolt.localPosition; float far = 0; Middle(bolt, v => { far = Mathf.Max(far, v.x); return true; }); knob = Middle(bolt, v => v.x > far * .80f); } carried = Object.Instantiate(d.round, holder); carried.SetActive(false); return; }
            hammers = cylinder ? new[] { T("Hammer") } : new[] { T("HammerR"), T("HammerL") }; int n = d.clip; slots = new Transform[n]; shown = new GameObject[n]; tips = new Renderer[n]; state = new Round[n];
            for (int i = 0; i < n; i++)
            {
                var s = slots[i] = new GameObject("Chamber").transform; if (cylinder) { float a = (i * 60 + 90) * Mathf.Deg2Rad; s.SetParent(cylinder, false); s.localPosition = new Vector3(-Mathf.Cos(a) * .0132f, Mathf.Sin(a) * .0132f, -.0262f); } else { s.SetParent(barrels, false); s.localPosition = new Vector3(i == 0 ? .0142f : -.0142f, .033f, -.0618f); }
                shown[i] = Object.Instantiate(d.round, s); foreach (var r in shown[i].GetComponentsInChildren<Renderer>()) if (r.name == "Metal_Bullet") tips[i] = r;
            }
            carried = Object.Instantiate(d.round, holder); carried.SetActive(false);
        }

        /// <summary>Average of the points of a moving part that pass a test, in its own space.</summary>
        static Vector3 Middle(Transform part, System.Func<Vector3, bool> which) { var sum = Vector3.zero; int n = 0; foreach (var f in part.GetComponentsInChildren<MeshFilter>(true)) foreach (var v in f.sharedMesh.vertices) { var q = part.InverseTransformPoint(f.transform.TransformPoint(v)); if (which(q)) { sum += q; n++; } } return n > 0 ? sum / n : sum; }

        void Set(int i, Round r) { state[i] = r; shown[i].SetActive(r != Round.Empty); if (tips[i]) tips[i].enabled = r == Round.Live; }

        /// <summary>Once a frame while this gun is in hand, before the holder is placed.</summary>
        public void Step(HunterArsenal a, float dt)
        {
            if (def.melee) return; if (def.magazineFed) { Fed(a, dt); return; } var c = GameConfig.Get; var p = Model.transform.position; bool rev = cylinder; float now = Time.time; float before = beat; bool on = a.ReloadT < 1; if (on)
            {
                float T = a.ReloadLength, s = a.ReloadT * T; beat = s < Opening ? s / Opening : s < T - Closing ? 1 + (s - Opening) / (T - Opening - Closing) : 2 + (s - T + Closing) / Closing; if (!loading) { loading = true; before = -1; put = 0; order.Clear(); Sfx.Play(c.gear, p, .5f, 14); }
            }
            else { if (loading) { loading = false; carried.SetActive(false); } beat = 3; int live = a.Current.clip; for (int i = 0; i < state.Length; i++) { var want = i >= state.Length - live ? Round.Live : state[i] == Round.Live ? Round.Spent : state[i]; if (want != state[i]) Set(i, want); } }
            bool Hit(float b) => on && before < b && beat >= b; Shift = on ? At(rev ? RevShift : GunShift, beat) : Vector3.zero; Tilt = on ? At(rev ? RevTilt : GunTilt, beat) : Vector3.zero;

            // firing: the hammer falls, then the thumb brings it back and the next round comes up
            if (a.LastShot != seen) { seen = a.LastShot; shot = now; if (rev) spinTo += 60; } float since = now - shot; if (trigger) trigger.localRotation = Quaternion.Euler(since < .14f ? 22 * Mathf.Sin(since / .14f * Mathf.PI) : 0, 0, 0);
            if (rev) { bool cocked = !on && a.Current.clip > 0; float to = cocked ? -42 * Ease(.14f, .30f, since) : 0; hammers[0].localRotation = Quaternion.Euler(Mathf.Lerp(hammers[0].localEulerAngles.x > 180 ? hammers[0].localEulerAngles.x - 360 : hammers[0].localEulerAngles.x, to, since < .05f ? 1 : 1 - Mathf.Exp(-30 * dt)), 0, 0); if (!on && since is > .14f and < .5f && since - dt <= .14f && a.Current.clip > 0) Sfx.Play(c.cock, p, .35f, 10); }
            else for (int i = 0; i < 2; i++) { bool up = on ? beat > (i == 0 ? 2.60f : 2.76f) : state[i] == Round.Live; var q = Quaternion.Euler(up ? -46 : 0, 0, 0); hammers[i].localRotation = up ? Quaternion.Slerp(hammers[i].localRotation, q, 1 - Mathf.Exp(-26 * dt)) : on && beat < 2 ? hammers[i].localRotation : q; }

            // opening and closing
            if (rev)
            {
                open = on ? beat < 1 ? Ease(.26f, .48f, beat) : 1 - Mathf.Pow(Mathf.InverseLerp(2.34f, 2.48f, beat), 2) : 0; crane.localRotation = Quaternion.Euler(0, 0, 88 * open); star.localPosition = StarRest + Vector3.back * (.021f * Mathf.Sin(Mathf.Clamp01(Mathf.InverseLerp(.58f, .84f, beat)) * Mathf.PI) * (on ? 1 : 0));
                if (Hit(.28f)) Sfx.Play(c.cylopen, p, .75f, 18); if (Hit(.66f)) { Sfx.Play(c.casings, p, .6f, 18); Eject(new Vector3(-.2f, -.6f, -.5f)); } if (Hit(2.04f)) { spinTo += 420; Sfx.Play(c.spin, p, .6f, 16); } if (Hit(2.44f)) Sfx.Play(c.cylclose, p, .8f, 20); if (Hit(2.72f)) Sfx.Play(c.cock, p, .5f, 14);
            }
            else
            {
                open = on ? beat < 1 ? Ease(.26f, .52f, beat) : 1 - Mathf.Pow(Mathf.InverseLerp(2.18f, 2.38f, beat), 2) : 0; barrels.localRotation = Quaternion.Euler(37 * open, 0, 0); lever.localRotation = Quaternion.Euler(0, on && (beat < .5f || beat > 2.1f && beat < 2.4f) ? 26 * Mathf.Min(Ease(.08f, .22f, beat), 1) : 0, 0);
                if (Hit(.26f)) Sfx.Play(c.breakopen, p, .8f, 22); if (Hit(.56f)) { Sfx.Play(c.hulls, p, .6f, 18); Eject(new Vector3(0, 1.0f, -1.7f)); Fx.Smoke(Seen(slots[0].position)); } if (Hit(2.36f)) Sfx.Play(c.breakclose, p, .9f, 24); if (Hit(2.60f)) Sfx.Play(c.cock, p, .55f, 14); if (Hit(2.76f)) Sfx.Play(c.cock, p, .55f, 14);
            }

            // loading, round after round
            Busy = Pinch = false; bool show = false; if (on)
            {
                var holder = Model.transform; int n = Mathf.Max(1, a.ReloadRounds); if (beat is >= 1 and < 2)
                {
                    if (order.Count == 0) for (int i = 0; i < state.Length && order.Count < n; i++) if (state[i] != Round.Live) { if (state[i] == Round.Spent) Set(i, Round.Empty); order.Add(i); }
                    float u = (beat - 1) * n; int k = Mathf.Min((int)u, order.Count - 1); float f = u - k; if (k >= 0)
                    {
                        while (put < k) Insert(order[put++], c, p); int slot = order[k]; if (rev) spinTo = spin + Mathf.DeltaAngle(spin, slot * 60 - 60); var s = slots[slot]; if (f > .78f && put == k) { Insert(slot, c, p); put++; }
                        Vector3 back = -s.forward, near = s.position + back * (rev ? .050f : .075f), pouch = holder.TransformPoint(rev ? new Vector3(-.11f, -.16f, -.06f) : new Vector3(-.12f, -.17f, .02f)), at = f < .52f ? Vector3.Lerp(pouch, near, Ease(0, .52f, f)) : Vector3.Lerp(near, s.position, Ease(.52f, .78f, f)); if (f > .82f) at = Vector3.Lerp(s.position, pouch, Ease(.82f, 1.15f, f));
                        show = put <= k; seated = Ease(.40f, .54f, f); carried.transform.SetPositionAndRotation(at, Quaternion.Slerp(holder.rotation * Quaternion.Euler(-50, 40, 0), s.rotation, Ease(.1f, .5f, f))); carried.transform.localScale = Vector3.one; Busy = Pinch = true; Left = holder.InverseTransformPoint(at + back * .004f);
                    }
                }
                else if (rev) { if (beat < 1) { Busy = beat > .22f; Pinch = true; var rod = cylinder.TransformPoint(new Vector3(0, 0, .055f)); Left = holder.InverseTransformPoint(beat < .55f ? cylinder.position + holder.right * -.03f : rod + holder.forward * (.03f - .02f * Mathf.Sin(Mathf.InverseLerp(.58f, .84f, beat) * Mathf.PI))); } else if (beat < 2.5f) { Busy = Pinch = true; Left = holder.InverseTransformPoint(cylinder.position + holder.right * -.034f); } }
                else if (beat < .78f || beat >= 2.02f) { Busy = true; Left = holder.InverseTransformPoint(barrels.TransformPoint(def.left.pos - barrels.localPosition)); } else { Busy = Pinch = true; Left = new Vector3(-.12f, -.17f, .02f); }
                if (beat >= 2) while (put < order.Count) Insert(order[put++], c, p);
            }
            if (carried.activeSelf != show) carried.SetActive(show); if (cylinder) { spin = Mathf.Lerp(spin, spinTo, 1 - Mathf.Exp(-(beat is > 2 and < 3 ? 7 : 16) * dt)); cylinder.localRotation = Quaternion.Euler(0, 0, spin); }
        }
        // ------------------------------------------------------------ guns fed from a magazine
        static readonly (float, Vector3)[] PistolShift = { (0, default), (.35f, new(-.050f, .060f, -.055f)), (1, new(-.060f, .080f, -.065f)), (1.9f, new(-.060f, .080f, -.060f)), (2.2f, new(-.050f, .050f, -.040f)), (2.6f, new(-.030f, .030f, -.020f)), (3, default) };
        static readonly (float, Vector3)[] PistolTilt = { (0, default), (.35f, new(-24, -10, -26)), (.62f, new(-28, -12, -30)), (1.6f, new(-30, -14, -24)), (1.80f, new(-24, -12, -20)), (2.2f, new(-6, -16, 10)), (2.45f, new(-10, -16, 14)), (3, default) };
        static readonly (float, Vector3)[] LongShift = { (0, default), (.35f, new(-.045f, .050f, -.070f)), (1.8f, new(-.050f, .070f, -.080f)), (2.3f, new(-.020f, .020f, -.060f)), (3, default) };
        static readonly (float, Vector3)[] LongTilt = { (0, default), (.35f, new(-12, -12, -24)), (1.6f, new(-16, -14, -30)), (1.82f, new(-10, -10, -20)), (2.3f, new(-4, -8, -14)), (3, default) };
        static readonly Vector3 Pouch = new(-.13f, -.24f, -.02f); static float Pulse(float a, float b, float c, float d, float x) => Ease(a, b, x) * (1 - Ease(c, d, x));

        void Fed(HunterArsenal a, float dt)
        {
            var c = GameConfig.Get; var h = Model.transform; var p = h.position; float now = Time.time, before = beat; bool on = a.ReloadT < 1; if (on) { beat = a.ReloadT * 3; if (!loading) { loading = true; before = -1; emptied = a.Current.clip == 0; Sfx.Play(c.gear, p, .5f, 14); } } else { loading = false; beat = 3; }
            bool Hit(float b) => on && before < b && beat >= b; bool small = !def.twoHanded; Shift = on ? At(small ? PistolShift : LongShift, beat) : Vector3.zero; Tilt = on ? At(small ? PistolTilt : LongTilt, beat) : Vector3.zero;
            if (a.LastShot != seen) { seen = a.LastShot; shot = now; if (!bolt) Eject(h); } float since = now - shot; bool After(float t) => !on && since >= t && since - dt < t; if (trigger) trigger.localRotation = Quaternion.Euler(since < .12f ? 18 * Mathf.Sin(since / .12f * Mathf.PI) : 0, 0, 0); if (hammers[0]) hammers[0].localRotation = Quaternion.Euler(since < .03f ? 0 : -38, 0, 0);
            Busy = Pinch = Grab = RightBusy = false; Vector3 down = def.magazineDown.normalized;

            // the action
            if (bolt)
            {
                float up = on ? Pulse(2.10f, 2.26f, 2.72f, 2.86f, beat) : Pulse(.36f, .48f, .94f, 1.06f, since), back = on ? Pulse(2.26f, 2.44f, 2.52f, 2.72f, beat) : Pulse(.48f, .64f, .74f, .92f, since); var way = Vector3.back * (.088f * back); bolt.SetLocalPositionAndRotation(boltRest + way, Quaternion.Euler(0, 0, 68 * up)); if (sleeve) sleeve.localPosition = boltRest + way;
                if (After(.37f) || Hit(2.12f)) Sfx.Play(c.boltopen, p, .65f, 18); if (After(.62f)) Eject(h); if (After(.75f) || Hit(2.52f)) Sfx.Play(c.boltclose, p, .7f, 18); RightBusy = on ? beat is > 1.98f and < 2.94f : since is > .24f and < 1.12f; Right = h.InverseTransformPoint(bolt.TransformPoint(knob)); if (!on && since is > .2f and < 1.15f) { float k = Pulse(.2f, .42f, .9f, 1.15f, since); Shift = new Vector3(-.012f, -.012f, -.02f) * k; Tilt = new Vector3(3 * k - 5 * back, 2 * k, 7 * k); }
            }
            else if (slide)
            {
                float back = since < .11f ? Pulse(0, .025f, .04f, .11f, since) : 0; if (small && a.Current.clip == 0 && !on || on && emptied && small && beat < 2.42f) back = 1; if (on) back = Mathf.Max(back, Pulse(2.18f, 2.38f, 2.42f, 2.48f, beat)); slide.localPosition = slideRest + Vector3.back * ((small ? .034f : .052f) * back); if (Hit(2.30f)) Sfx.Play(c.rack, p, .75f, 18);
            }

            // the magazine: pulled, dropped, and a full one from the belt
            var at = magRest; bool see = true; if (on && beat < .62f) at += down * (.115f * Ease(.40f, .62f, beat)); else if (on && beat < 1.84f) { see = beat > 1.02f; var below = magRest + down * .135f; var hip = Pouch - (magGrip - Vector3.zero); at = beat < 1.60f ? Vector3.Lerp(hip, below, Ease(1.04f, 1.58f, beat)) : Vector3.Lerp(below, magRest, Mathf.Pow(Mathf.InverseLerp(1.62f, 1.78f, beat), 1.6f)); }
            magazine.SetLocalPositionAndRotation(at, on && beat is > 1 and < 1.6f ? Quaternion.Slerp(Quaternion.Euler(28, -20, 14), Quaternion.identity, Ease(1.1f, 1.55f, beat)) : Quaternion.identity); if (Hit(.40f)) Sfx.Play(c.magout, p, .7f, 18); if (Hit(1.76f)) Sfx.Play(c.magin, p, .8f, 20);
            if (Hit(.62f)) Casing.Drop(magazine.gameObject, Seen(magazine.position), magazine.rotation, h.TransformDirection(down) * .8f + Vector3.down * .3f, 1, 5); if (magazine.gameObject.activeSelf != see) magazine.gameObject.SetActive(see);
            if (!on) return; if (beat is > .10f and < 1.92f) { Busy = Grab = true; var hold = beat is > .62f and < 1.02f ? Vector3.Lerp(magRest + down * .115f + magGrip, Pouch, Ease(.62f, .92f, beat)) : at + magGrip; Left = hold + down * .012f; } else if (slide && beat is >= 1.92f and < 2.52f) { Busy = Pinch = true; Left = slide.localPosition + slideGrip + Vector3.up * .006f; }
        }
        void Eject(Transform h) => Casing.Drop(def.round, Seen(h.TransformPoint(def.port)), h.rotation, h.TransformDirection(new Vector3(1.6f, 1.5f, -.5f)), 1, def.automatic ? 4 : 8);

        float seated; /// <summary>On its way to the gun the round sits between the fingertips, wherever the hand really is; at the chamber it slides in by itself.</summary>
        public void Follow(Vector3 tips) { if (carried && !def.magazineFed && carried.activeSelf) carried.transform.position = Vector3.Lerp(tips, carried.transform.position, seated); }
        static readonly Vector3 StarRest = new(0, 0, -.026f);
        void Insert(int slot, GameConfig c, Vector3 p) { Set(slot, Round.Live); Sfx.Play(cylinder ? c.insert : c.shellin, p, .6f, 14, .08f); }
        void Eject(Vector3 v) { var h = Model.transform; for (int i = 0; i < state.Length; i++) if (state[i] == Round.Spent) { Casing.Drop(def.round, Seen(slots[i].position - slots[i].forward * .03f), slots[i].rotation, h.TransformDirection(v), 1); Set(i, Round.Empty); } }
    }
}

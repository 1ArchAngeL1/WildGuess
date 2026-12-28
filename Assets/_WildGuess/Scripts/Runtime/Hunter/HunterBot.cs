using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;

namespace WildGuess
{
    /// <summary>Practice opponent: collects a weapon, patrols, watches monkeys and shoots the ones that act suspiciously.</summary>
    public class HunterBot : MonoBehaviour
    {
        HunterAvatar av; NavMeshPath nav; readonly List<Vector3> path = new(); int corner; float yaw, pitch, repath, think, aimFor, trigger, stuck; Huntable mark, eyeing; Vector3 last; readonly Dictionary<Huntable, float> suspicion = new(); Vector3? heard; float whistle = 14, listening;
        float follow, prying; Searchable crate; bool near; void OnEnable() { MatchManager.Called += Listen; IslandState.Rang += Listen; } void OnDisable() { MatchManager.Called -= Listen; IslandState.Rang -= Listen; } void Listen(Vector3 p) { if (Vector3.Distance(p, transform.position) < 110) { heard = p; repath = -1; } }
        void Start() { av = GetComponent<HunterAvatar>(); nav = new NavMeshPath(); yaw = transform.eulerAngles.y; }

        void Update()
        {
            if (!av.IsServer || !av.IsSpawned || !MatchManager.Instance) return; float dt = Time.deltaTime; var c = new HunterCommand(); var ars = av.Arsenal; repath -= dt; think -= dt; listening -= dt; if (think < 0) { think = .25f; Watch(); Follow(); }
            if ((whistle -= dt) < 0 && !mark) { int by = 0; foreach (var m in MonkeyAvatar.All) if (m && Vector3.Distance(m.transform.position, transform.position) < 17) by++; if (by > 1) { av.Whistle(); whistle = Random.Range(34f, 48f); listening = GameConfig.Get.whistleHold; } else whistle = 2; }
            if (mark && mark.IsDown) { mark = null; av.Aiming = false; } if (!ars.HasAmmo()) ars.Swap(HunterArsenal.KnifeSlot); else if (ars.ActiveIndex == HunterArsenal.KnifeSlot || ars.Current.clip + ars.Current.reserve == 0) ars.Swap(ars.Get(0).clip + ars.Get(0).reserve > 0 ? 0 : 1);
            if (mark && ars.Def.melee)
            {
                // out of rounds: runs after it with the knife, and gives up on whatever climbs away
                var d = mark.Centre - av.Eye; var flat = new Vector3(d.x, 0, d.z); Face(d, 9, dt); aimFor += dt; if (flat.magnitude > 1.1f) { c.move = flat.normalized; c.run = flat.magnitude > 2; } if (d.magnitude < 2 && Vector3.Angle(d, av.AimDir) < 22) ars.Strike(Random.value < .35f); if (aimFor > 7 || d.y > 1.4f && flat.magnitude < 3 || flat.magnitude > 24) mark = null; stuck = 0;
            }
            else
 if (mark)
            {
                var d = mark.Centre - av.Eye; d += mark.Moving * (d.magnitude / ars.Def.speed); Face(d, 5, dt); aimFor += dt; av.Aiming = true; if (Physics.Linecast(av.Eye, mark.Centre, Layers.World)) { trigger += dt; if (trigger > 1.5f) { mark = null; av.Aiming = false; } } else if (aimFor > 1.3f && Vector3.Angle(d, av.AimDir) < 3) { float wobble = (Mathf.Lerp(.45f, 1.5f, d.magnitude / 45) + Mathf.Min(mark.Moving.magnitude, 6) * .14f) + (av.SplatLeft > 0 ? 6 : 0); var r = Random.insideUnitCircle * wobble; if (ars.TryFire(av.Eye, Quaternion.LookRotation(d) * Quaternion.Euler(r.y, r.x, 0) * Vector3.forward, true)) { aimFor = .2f; if (!mark.Wounded && Random.value < .5f) mark = null; av.Aiming = mark; } }
            }
            else if (eyeing && !eyeing.IsDown) { Face(eyeing.Centre - av.Eye, 3, dt); stuck = 0; }                   // stands still and stares: the moment to act natural
            else if (crate && !crate.IsOpen && (crate.transform.position - transform.position).sqrMagnitude < 7) { Face(crate.transform.position + Vector3.up * .3f - av.Eye, 4, dt); stuck = 0; crate.Working(av.NetworkObject, dt); if ((prying += dt) > crate.pry + .4f) { IslandState.Instance.Open(crate.id); crate = null; repath = 1.5f; } }       // bent over a nailed crate: a good moment to slip past
            else if (listening > 0) { yaw += Mathf.Sin(Time.time * 1.6f) * 70 * dt; pitch = Mathf.Lerp(pitch, 0, dt * 3); stuck = 0; }       // looks around for whoever is still moving
            else
            {
                if (corner >= path.Count || repath < 0) Next(); if (corner < path.Count) { var d = path[corner] - transform.position; d.y = 0; if (d.magnitude < .35f) corner++; else { c.move = d.normalized; c.run = !near && (transform.position - path[^1]).sqrMagnitude > 64; Face(d, 4, dt); pitch = Mathf.Lerp(pitch, Mathf.Sin(Time.time * .6f) * 12 - 6, dt * 2); } }
                stuck = corner < path.Count && (transform.position - last).magnitude < .3f * dt ? stuck + dt : 0; last = transform.position;
                if (stuck > 1.5f) { stuck = 0; repath = -1; if (path.Count > 0) av.Warp(path[Mathf.Clamp(corner - 1, 0, path.Count - 1)]); } if (!ars.Def.melee && ars.Current.clip == 0) ars.Reload();
                foreach (var i in Item.All) if (i && i.Free && i.Kind != ItemKind.Bananas && Useful(i) && (i.transform.position - transform.position - Vector3.up * .8f).sqrMagnitude < 8.4f) { i.Take(av.NetworkObject); break; } foreach (var s in Searchable.All) if (!s.IsOpen && (s.transform.position - transform.position).sqrMagnitude < 5.3f && MatchManager.Instance.HunterFree) { if (s.pry <= 0) IslandState.Instance.Open(s.id); else if (crate != s) { crate = s; prying = 0; } break; }
                foreach (var l in Loot.All) if (l && Wants(l) && (l.transform.position - transform.position - Vector3.up * .8f).sqrMagnitude < 8.4f) { l.Interact(av); break; }
            }
            c.yaw = yaw; c.pitch = pitch; av.Tick(c, dt);
        }

        void Face(Vector3 d, float k, float dt) { var q = Quaternion.LookRotation(d); yaw = Mathf.LerpAngle(yaw, q.eulerAngles.y, 1 - Mathf.Exp(-k * dt)); pitch = Mathf.LerpAngle(pitch, Mathf.DeltaAngle(0, q.eulerAngles.x), 1 - Mathf.Exp(-k * dt)); }

        bool Wants(Loot l) => l.Rounds > 0 && (l.ammo ? av.Arsenal.TotalAmmo < 14 : !av.Arsenal.Full || !av.Arsenal.HasAmmo());

        bool Useful(Item i) => i.Kind switch { ItemKind.MonkeyTracker => !av.Has(Gadget.Monkey), ItemKind.RifleTracker => !av.Has(Gadget.Rifle), ItemKind.Rounds => av.Arsenal.TotalAmmo < 12, ItemKind.Peanuts => av.Peanuts < 3, ItemKind.Coffee => av.CoffeeLeft <= 0, ItemKind.Rifle => true, _ => false };
        /// <summary>Uses a tracker the way a person would: walks some way along the needle, then looks again.</summary>
        void Follow()
        {
            if (av.Shown != Gadget.None && !av.Has(av.Shown)) av.Show(Gadget.None); if (av.Shown == Gadget.None) { if (av.Has(Gadget.Monkey)) av.Show(Gadget.Monkey); else if (av.Has(Gadget.Rifle) && !av.Arsenal.Has(WeaponDef.Drum)) av.Show(Gadget.Rifle); return; } if ((follow -= .25f) > 0 || mark || av.Signal == 0 || Time.time - av.ReadAt > 4) return;
            follow = 9; var to = transform.position + Quaternion.Euler(0, av.Bearing, 0) * Vector3.forward * Random.Range(16f, 30f); if (WorldShape.Coast(new Vector2(to.x, to.z)) < -3) { heard = to; repath = -1; }
        }

        void Next()
        {
            repath = Random.Range(9f, 16f); Vector3 to; Loot best = null; float bd = !av.Arsenal.HasAmmo() ? 1e9f : 26 * 26; foreach (var l in Loot.All) { if (!l || !Wants(l)) continue; float d = (l.transform.position - transform.position).sqrMagnitude; if (d < bd) { bd = d; best = l; } }
            if (best) to = best.transform.position; else if (heard is { } h) { heard = null; var o = Random.insideUnitCircle * 7; to = WorldShape.Ground(h.x + o.x, h.z + o.y); } else if (Random.value < (MatchManager.Instance.MonkeysLeft < 2 ? .50f : av.Has(Gadget.Monkey) ? .15f : .38f)) to = Haunt(); else { Vector2 r; do r = Random.insideUnitCircle * 122; while (WorldShape.Coast(r) > -3); to = WorldShape.Ground(r.x, r.y); } path.Clear(); corner = 1; if (NavMesh.SamplePosition(to, out var a, 4, NavMesh.AllAreas) && NavMesh.SamplePosition(transform.position, out var b, 3, NavMesh.AllAreas) && NavMesh.CalculatePath(b.position, a.position, NavMesh.AllAreas, nav) && (nav.status == NavMeshPathStatus.PathComplete || best)) path.AddRange(nav.corners); else repath = .5f;
        }

        /// <summary>Somewhere worth a look: a piece of furniture that is still closed.</summary>
        Vector3 Haunt()
        {
            var o = Random.insideUnitCircle.normalized * Random.Range(6f, 13f); var p = transform.position; int n = 0; foreach (var s in Searchable.All) if (!s.IsOpen && (s.pry <= 0 || Random.value < .4f) && Random.Range(0, ++n) == 0) p = s.transform.position + s.transform.forward * .9f; return n > 0 ? p + new Vector3(o.x, 0, o.y) * .04f : WorldShape.Ground(p.x + o.x, p.z + o.y);          // furniture may stand on an upper floor
        }

        // Suspicion comes only from what a person could see: hard running, leaping away, or simply being close.
        void Watch()
        {
            eyeing = null; near = false; if (av.Arsenal.Def == null || mark) return; Huntable worst = null; float top = .45f;
            foreach (var m in MonkeyAvatar.All)
            {
                suspicion.TryGetValue(m.Hunt, out float s); var d = m.Hunt.Centre - av.Eye; float far = d.magnitude;
                if (m.Hunt.IsDown || !InSight(m.Hidden ? far * 4.5f : far, Vector3.Angle(d, av.AimDir)) || Physics.Linecast(av.Eye, m.Hunt.Centre, Layers.World)) { suspicion[m.Hunt] = Mathf.Max(0, s - .02f); continue; } near = true;
                float v = m.Motor.enabled ? m.Motor.Velocity.magnitude : m.Mode == MoveMode.Air ? 6 : 1; s += (far < 6 ? .11f : far < 14 ? .05f : far < 26 ? .012f : -.01f) + (m.Mode == MoveMode.Ground && v > 4.5f ? .13f : 0) + (m.Mode == MoveMode.Air ? .05f : 0) - (v < .2f && far > 6 ? .03f : 0) + (listening is > 0 and < 2.5f && far < GameConfig.Get.whistleRadius && v > .5f && m.Mode is MoveMode.Ground or MoveMode.Branch ? .30f : 0) + (m.Rifle ? .30f : 0);
                if (m.Hunt.Wounded) s += .10f; s = Mathf.Clamp(s, 0, 1.2f); suspicion[m.Hunt] = s; if (s > top && Range(far)) { top = s; worst = m.Hunt; }
            }
            if (!worst) return; if (top < 1) { eyeing = worst; return; } mark = worst; aimFor = 0; trigger = 0; suspicion[worst] = 0;
        }
        /// <summary>Only what the flashlight falls on, or what is very near.</summary>
        bool InSight(float far, float angle) => angle < 60 && far < 9 || av.TorchOn && angle < 20 && far < 24;
        bool Range(float d) => d < (av.Arsenal.Def.melee ? 13 : av.Arsenal.Def.pellets > 1 ? 26 : av.Arsenal.Def.range * .8f);
    }
    static class ArsenalExt { public static bool HasAmmo(this HunterArsenal a) => a.TotalAmmo > 0; }
}

using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;

namespace WildGuess
{
    /// <summary>
    /// NPC monkey. It drives the same motor as a player: wandering, sitting, climbing, walking branches, swinging and leaping. It also laughs, dances, picks and throws bananas, and stops to stare when a hunter whistles.
    /// With "wary" on it also stands in for a human in practice matches: it spreads out from the laboratory, keeps away from the hunter, and carries the drum rifle off if it finds it.
    /// </summary>
    public class MonkeyBrain : MonoBehaviour
    {
        enum Plan { Rest, Wander, ToTree, Up, Limb, Swing, Down, Errand }
        public bool wary; MonkeyAvatar av; Plan plan; float timer, panic, wait, limbGoal, heightGoal; int hops, side = 1; ClimbTree goal; readonly List<Vector3> path = new(); int corner; NavMeshPath nav; bool run; Vector3 lastPos, scare; float stuck, startle, prying; Searchable crate;
        float freeze, freezeIn = -1, laughIn = -1, laughRest, whim, throwRest, feast; Vector3 stare, feastAt; Component errand; bool toSea; float restless;

        void Start() { av = GetComponent<MonkeyAvatar>(); nav = new NavMeshPath(); timer = Random.Range(.5f, 6); whim = Random.Range(4f, 25f); throwRest = Random.Range(20f, 90f); }
        void OnEnable() { Noise.Heard += Hear; Noise.Whistled += Whistled; Noise.Treats += Treat; MonkeyAvatar.Laughed += Giggle; HunterAvatar.Hit += Funny; }
        void OnDisable() { Noise.Heard -= Hear; Noise.Whistled -= Whistled; Noise.Treats -= Treat; MonkeyAvatar.Laughed -= Giggle; HunterAvatar.Hit -= Funny; }
        void Hear(Vector3 p, float r) { float d = Vector3.Distance(p, transform.position); if (crate && d < 2.6f) return; if (d < r && Random.value < 1.15f - d / r) { panic = Random.Range(3f, 7f); scare = p; startle = Random.Range(.04f, .45f); freeze = 0; freezeIn = -1; feast = 0; } }         // not all in the same frame: each has to find a way to a tree
        /// <summary>Wild monkeys always stop for a whistle. A bot playing a hidden monkey is sometimes too slow, like anybody.</summary>
        void Whistled(Vector3 p) { if (Vector3.Distance(p, transform.position) > GameConfig.Get.whistleRadius || wary && Random.value < .14f) return; stare = p; freezeIn = wary ? Random.Range(.25f, 1.1f) : Random.Range(.05f, .5f); }
        void Treat(Vector3 p) { if (Vector3.Distance(p, transform.position) > GameConfig.Get.treatRadius || Random.value < (wary ? .55f : .15f) || panic > 0) return; feastAt = p + Quaternion.Euler(0, Random.value * 360, 0) * Vector3.forward * Random.Range(.5f, 1.5f); feast = GameConfig.Get.treatSeconds + Random.Range(0, 3f); }
        void Giggle(MonkeyAvatar who) { if (who && who != av && laughRest < 0 && Vector3.Distance(who.transform.position, transform.position) < 9 && Random.value < .4f) laughIn = Random.Range(.4f, 1.6f); }
        void Funny(Vector3 p) { if (Vector3.Distance(p, transform.position) < 16 && Random.value < .75f) { laughIn = Random.Range(.2f, 1); stare = p; } }

        void Update()
        {
            if (!av || !av.IsServer || !av.IsSpawned || av.Hunt.IsDown) return; float dt = Time.deltaTime; timer -= dt; panic -= dt; wait -= dt; laughRest -= dt; whim -= dt; throwRest -= dt; feast -= dt; var m = av.Motor; var c = new MonkeyCommand { aim = transform.forward }; if (startle > 0 && (startle -= dt) <= 0 && m.Mode == MoveMode.Ground) SeekTree(scare);
            if (freezeIn >= 0 && (freezeIn -= dt) < 0) freeze = GameConfig.Get.whistleHold - .3f; if (laughIn > 0 && (laughIn -= dt) <= 0 && freeze <= 0 && panic <= 0) { av.Play(Emote.Laugh); laughRest = Random.Range(9f, 16f); }
            if (freeze > 0) { freeze -= dt; if (m.Mode is MoveMode.Ground or MoveMode.Branch) { m.Face(stare - transform.position, dt); if (m.Mode == MoveMode.Ground) av.Play(Emote.Alert); } if (m.Mode != MoveMode.Air) { m.Tick(c, dt); return; } }
            if (wary && wait < 0) { wait = .6f; var h = HunterAvatar.Nearest(transform.position); if (h && Vector3.Distance(h.transform.position, transform.position) < 15 && Physics.Linecast(h.Eye, av.Hunt.Centre, Layers.World) == false && panic < 0 && Random.value < .5f) { panic = 4; if (m.Mode == MoveMode.Ground) SeekTree(h.transform.position); else if (m.Mode == MoveMode.Branch) { plan = Plan.Swing; hops = 3; } } }
            if (av.Rifle && panic > 0 && Random.value < dt * .8f) { var h = HunterAvatar.Nearest(transform.position); if (h) av.Toss((transform.position - h.transform.position).normalized); } if (throwRest < 0) Prank(); if (av.Emote is not (Emote.None or Emote.Throw) && m.Mode == MoveMode.Ground && panic <= 0) { m.Tick(c, dt); return; }
            switch (m.Mode)
            {
                case MoveMode.Ground: Ground(ref c, dt); break;
                case MoveMode.Climb: Climb(ref c); break;
                case MoveMode.Branch: Limb(ref c); break;
                case MoveMode.Hang: Swing(ref c); break;
                case MoveMode.Swim: c.move = -new Vector3(transform.position.x, 0, transform.position.z).normalized; c.run = true; plan = Plan.Rest; timer = .5f; break;
            }
            c.held = true; m.Tick(c, dt);
        }

        // ---- being a monkey
        /// <summary>Now and then even a wild monkey throws a banana at a hunter.</summary>
        void Prank()
        {
            throwRest = Random.Range(5f, 9f); var h = HunterAvatar.Nearest(transform.position); if (!h) return; float d = Vector3.Distance(h.transform.position, transform.position);
            if (av.Dung)
            {
                throwRest = 1.3f; bool clear = d is > 4 and < 19 && !Physics.Linecast(h.Eye, av.Hunt.Centre, Layers.World); if (!clear && Random.value < .88f) return; var o = Random.insideUnitCircle.normalized * Random.Range(5f, 9f); var to = clear ? h.transform.position + Vector3.up * 1.25f + h.Velocity * (d / GameConfig.Get.throwSpeed) + Random.insideUnitSphere * (d * .055f) : transform.position + new Vector3(o.x, .6f, o.y); if (av.Throw(to)) throwRest = Random.Range(40f, 95f); return;
            }
            if (d is > 7 and < 26 && panic <= 0 && av.Motor.Mode == MoveMode.Ground && Random.value < (wary ? .06f : .10f) && av.Squat()) { throwRest = 2.4f; return; }
            if (av.Bananas == 0 || Random.value < (wary ? .80f : .72f)) return; if (d is < 5 or > 17 || Physics.Linecast(h.Eye, av.Hunt.Centre, Layers.World)) return;
            var miss = Random.insideUnitSphere * (d * .055f); av.Throw(h.transform.position + Vector3.up * 1.25f + h.Velocity * (d / GameConfig.Get.throwSpeed) + miss); throwRest = Random.Range(40f, 95f);
        }
        void Whim()
        {
            whim = Random.Range(9f, 32f); float r = Random.value; if (av.Bananas > 0 && r < .22f) { av.Play(Emote.Eat); av.EatRpc(); } else if (r > .955f && !av.Dung) { if (av.Squat()) throwRest = Mathf.Max(throwRest, 6); } else av.Play(r < .40f ? Emote.Laugh : r < .58f ? Emote.Wave : r < .76f ? Emote.Dance : r < .90f ? Emote.Chest : Emote.Flip);
        }
        /// <summary>Somewhere to go for a reason: a banana plant, the shrine, or, for a player's stand-in, a new hiding place or the drum rifle.</summary>
        bool Errand()
        {
            errand = null; toSea = false; Vector3 to; float r = Random.value; var mm = MatchManager.Instance; bool quick = false; if (wary && av.Rifle)
            {
                float a = Mathf.Atan2(transform.position.z, transform.position.x) + Random.Range(-.6f, .6f), d = 138; var way = new Vector2(Mathf.Cos(a), Mathf.Sin(a)); while (d > 40 && WorldShape.Coast(way * d) > -2.6f) d -= 1; to = WorldShape.Ground(way.x * d, way.y * d); toSea = quick = true;
            }
            else if (wary && mm && !mm.HunterFree && restless < 1) { restless = 1; float a = Random.value * 6.2832f, d = Random.Range(24f, 108f); to = new Vector3(Mathf.Cos(a) * d, 0, Mathf.Sin(a) * d); if (WorldShape.Coast(new Vector2(to.x, to.z)) > -4) { restless = 0; return false; } to = WorldShape.Ground(to.x, to.z); quick = true; }       // out of the laboratory, each their own way
            else if (wary && r < .5f && Item.Rifle is { Free: true } g && Vector3.Distance(g.transform.position, transform.position) < 34) { errand = g; to = g.transform.position; }
            else if (wary && r is > .5f and < .70f && mm && mm.HunterFree) { float best = 42; foreach (var x in Searchable.All) { if (x.pry <= 0 || x.IsOpen) continue; float d = Vector3.Distance(x.transform.position, transform.position); if (d < best) { best = d; errand = x; } } if (!errand) return false; to = errand.transform.position + errand.transform.forward * .9f; }       // rather us than the hunters
            else if (r is > .80f or > .40f and < .46f && Meadow(out var spot)) { to = spot; quick = wary && Random.value < .5f; }       // tall grass is a good place to sit for a while
            else if (r < .14f && Gong.Instance) { errand = Gong.Instance; var o = Random.insideUnitCircle * 5; to = Gong.Instance.transform.position + new Vector3(o.x, 0, o.y); }
            else if (r < .32f && av.Bananas == 0) { float best = 45; foreach (var p in BananaPlant.All) { float d = Vector3.Distance(p.transform.position, transform.position); if (d < best) { best = d; errand = p; } } if (!errand) return false; to = errand.transform.position; }
            else return false;
            if (!Route(to)) { toSea = false; return false; } plan = Plan.Errand; run = quick; return true;
        }
        bool Meadow(out Vector3 at) { at = default; for (int i = 0; i < 18; i++) { var o = Random.insideUnitCircle * 32; var p = transform.position + new Vector3(o.x, 0, o.y); if (WorldShape.Tall(p) < .85f) continue; at = WorldShape.Ground(p.x, p.z); return true; } return false; }
        void Arrive()
        {
            if (!errand && av.Hidden) { timer = Random.Range(8f, wary ? 26 : 18); whim = Mathf.Max(whim, timer * .7f); }
            var p = transform.position; if (toSea) { toSea = false; if (av.Rifle) av.Toss(new Vector3(p.x, 0, p.z).normalized); return; } switch (errand) { case Item i when i && i.Free && Vector3.Distance(i.transform.position, p) < 3: i.Take(av.NetworkObject); timer = .4f; break; case BananaPlant b when Vector3.Distance(b.transform.position, p) < 3: IslandState.Instance.Pick(b.id, av); break; case Searchable x when !x.IsOpen && Vector3.Distance(x.transform.position, p) < 2.6f: crate = x; prying = 0; break; }
        }

        // ---- on the ground
        void Ground(ref MonkeyCommand c, float dt)
        {
            if (feast > 0 && panic <= 0) { var f = feastAt - transform.position; f.y = 0; if (f.magnitude > .5f && f.magnitude < 30 && stuck < 1) { c.move = f.normalized; c.run = f.magnitude > 3; stuck = av.Motor.Velocity.magnitude < .3f ? stuck + dt : 0; } else av.Play(Emote.Eat); return; }
            if (crate) { if (panic > 0 || crate.IsOpen) crate = null; else { crate.Working(av.NetworkObject, dt); if ((prying += dt) > crate.pry + .4f) { IslandState.Instance.Open(crate.id); if (Item.Rifle is { } g && g.Box == crate.id) { errand = g; plan = Plan.Errand; path.Clear(); corner = 0; } crate = null; } return; } }
            if (plan is Plan.Up or Plan.Limb or Plan.Swing or Plan.Down) { plan = Plan.Rest; timer = Random.Range(.5f, 3); }
            if (plan == Plan.Rest)
            {
                if (whim < 0 && panic <= 0) { Whim(); return; }
                if (timer < 0) { if (panic <= 0 && Errand()) return; if (Random.value < .52f) SeekTree(null); else { var r = Random.insideUnitCircle * 22; var p = transform.position + new Vector3(r.x, 0, r.y); if (WorldShape.Coast(new Vector2(p.x, p.z)) < -2.5f && Route(p)) { plan = Plan.Wander; run = Random.value < .22f; } else timer = .4f; } } return;
            }
            if (corner >= path.Count) { bool there = plan == Plan.Errand; plan = Plan.Rest; timer = Random.Range(1.5f, wary && av.Rifle ? 2 : 9); if (there) Arrive(); return; }
            var d = path[corner] - transform.position; d.y = 0; bool last = corner == path.Count - 1;
            if (d.magnitude < (last && plan == Plan.ToTree ? .1f : .55f)) { corner++; return; }
            c.move = d.normalized; c.run = run || panic > 0; c.jump = plan == Plan.ToTree && last && goal && d.magnitude < 1.5f;
            stuck = (transform.position - lastPos).magnitude < .35f * dt ? stuck + dt : 0; lastPos = transform.position; if (stuck > .9f) { stuck = 0; if (plan == Plan.Errand) Arrive(); plan = Plan.Rest; timer = .2f; path.Clear(); }
        }

        bool Route(Vector3 to)
        {
            path.Clear(); corner = 1; if (!NavMesh.SamplePosition(to, out var a, 3, NavMesh.AllAreas) || !NavMesh.SamplePosition(transform.position, out var b, 2, NavMesh.AllAreas) || !NavMesh.CalculatePath(b.position, a.position, NavMesh.AllAreas, nav) || nav.status == NavMeshPathStatus.PathInvalid) return false; path.AddRange(nav.corners); return path.Count > 1;
        }

        void SeekTree(Vector3? away)
        {
            goal = null; float best = 1e9f; foreach (var t in TreeRegistry.All) { if (t.rope) continue; float d = Vector3.Distance(t.BasePos, transform.position); if (d > 26) continue; float s = d * (away == null ? Random.Range(.4f, 1.6f) : 1); if (away is Vector3 a) s -= Vector3.Dot((t.BasePos - transform.position).normalized, (transform.position - a).normalized) * 9; if (s < best) { best = s; goal = t; } }
            if (goal && Route(goal.BasePos + (transform.position - goal.BasePos).normalized * 1.1f)) { path.Add(goal.BasePos); plan = Plan.ToTree; run = away != null || Random.value < .3f; } else { plan = Plan.Rest; timer = 1; }
        }

        // ---- in the trees
        void Climb(ref MonkeyCommand c)
        {
            var m = av.Motor; if (plan == Plan.Down) { c.stick = new Vector2(0, -1); c.run = panic > 0; return; }
            if (plan != Plan.Up) { plan = Plan.Up; int b = Random.Range(0, m.Tree.BranchCount); if (wary || panic > 0) b = Mathf.Max(b, Random.Range(0, m.Tree.BranchCount)); heightGoal = Mathf.Max(.3f, m.Tree.BranchHeight(b) - .75f); timer = 12; wait = 0; }
            float d = heightGoal - m.ClimbHeight; if (Mathf.Abs(d) < .35f || timer < 0) { c.mount = true; if (timer < -1) plan = Plan.Down; } else { c.stick = new Vector2(Mathf.Sin(Time.time * .7f + GetInstanceID()) * .12f, Mathf.Sign(d)); c.run = panic > 0; }
            limbGoal = 0;
        }

        void Limb(ref MonkeyCommand c)
        {
            var m = av.Motor; if (m.Spent) return; float len = m.Tree.BranchLength(m.BranchIndex); if (m.Tree.rope && plan == Plan.Down) plan = Plan.Limb; if (plan != Plan.Limb && plan != Plan.Down && plan != Plan.Swing) plan = Plan.Limb; if (limbGoal <= 0) { limbGoal = len * Random.Range(.35f, .85f); timer = Random.Range(3f, 13f); }
            m.Tree.Branch(m.BranchIndex, m.S, out _, out _, out var dir); float d = (plan == Plan.Down ? 0 : limbGoal) - m.S; if (Mathf.Abs(d) > .2f) { c.move = new Vector3(dir.x, 0, dir.z).normalized * Mathf.Sign(d); c.run = panic > 0 && Mathf.Abs(d) > 1; return; }
            if (whim < 0 && panic <= 0 && plan == Plan.Limb) { whim = Random.Range(9f, 32f); av.Play(Random.value < .6f ? Emote.Laugh : Emote.Wave); } if (timer > 0 && panic <= 0 && plan != Plan.Swing) return;
            float r = Random.value; if (m.Tree.rope) r = 0; else if (wary && av.Rifle && panic <= 0) r = .7f; if (plan == Plan.Swing || r < .62f || panic > 0) { plan = Plan.Swing; hops = Random.Range(1, 5); side = Random.value < .5f ? 1 : -1; c.aim = Vector3.Cross(Vector3.up, dir) * side; c.drop = true; timer = Random.Range(1.6f, 4.5f); limbGoal = 0; } else if (r < .8f) plan = Plan.Down; else limbGoal = 0;
        }

        void Swing(ref MonkeyCommand c)
        {
            var m = av.Motor; if (plan != Plan.Swing) { plan = Plan.Swing; hops = Random.Range(0, 3); } if (m.ModeTime < .05f) timer = Random.Range(1.1f, panic > 0 ? 1.8f : 4.2f); c.move = transform.forward; c.move.y = 0; c.move.Normalize(); c.aim = c.move;
            if (m.Spent) { if (m.Tree.rope) c.drop = true; else { c.mount = true; plan = Plan.Limb; limbGoal = 0; } return; } if (timer > 0 || m.SwingAngle < .15f) return;
            if (hops > 0) { for (int k = 0; k < 5; k++) { var a = Quaternion.Euler(0, k == 0 ? 0 : Random.Range(-75f, 75f), 0) * c.move; var g = TreeRegistry.FindLeap(transform.position + transform.up * MonkeyMotor.Reach, a, m.Tree, m.BranchIndex, 8.5f); if (g.Valid && WorldShape.Coast(new Vector2(g.point.x, g.point.z)) < -1) { hops--; c.aim = a; c.jump = true; return; } } hops = 0; }
            if (m.Tree.rope || transform.position.y - WorldShape.Height(transform.position.x, transform.position.z) < 3.2f && Random.value < .35f) c.drop = true; else { c.mount = true; plan = Plan.Limb; limbGoal = 0; }
        }
    }
}

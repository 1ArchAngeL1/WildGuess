using UnityEngine;

namespace WildGuess
{
    public enum MoveMode : byte { Ground, Air, Climb, Branch, Hang, Downed, Zip, Swim, Vault }

    /// <summary>What a monkey wants to do this frame. Players and NPC brains fill in the same struct, so both move identically.</summary>
    public struct MonkeyCommand
    {
        public Vector3 move;      // world direction, length 0..1
        public Vector2 stick;     // raw input: up / down and around while climbing
        public Vector3 aim;       // where to leap
        public bool run, jump, drop, mount;
        public bool pull;         // pull yourself up on edges (players only: wild monkeys stay off the roofs)
        public bool held;         // jump still pressed: a short press is a small hop, a long one a high jump
    }

    /// <summary>Ground, climbing, branch walking, swinging and leaping. Runs only where the monkey is owned.</summary>
    [RequireComponent(typeof(CharacterController))]
    public class MonkeyMotor : MonoBehaviour
    {
        public const float Reach = 1.26f, Gravity = 14f; const float Hug = .17f;
        public float walkSpeed = 2.1f, runSpeed = 6.2f, climbSpeed = 2.3f, climbRun = 3.8f, jumpSpeed = 6.2f;

        public MoveMode Mode { get; private set; }
        public ClimbTree Tree { get; private set; }
        public int BranchIndex { get; private set; } = -1;
        public Vector3 Velocity { get; private set; }
        public float S => s;
        public float SwingAngle => theta;
        public float ClimbHeight => h;
        public float ModeTime => modeTime;
        public bool Leaping => leaping;
        /// <summary>Letting go now throws the monkey furthest: on the way up at the front of the swing.</summary>
        public bool Prime => Mode == MoveMode.Hang && omega > 1.2f && theta > .30f && theta < 1.2f;
        /// <summary>Well-timed leaps in a row, up to 3. Each one makes the next faster and longer.</summary>
        public int Flow { get; private set; }
        public float LeapRange => 8.8f + (Mode == MoveMode.Hang ? Mathf.Clamp(Mathf.Abs(omega) * 1.15f, 0, 4) + Flow * .5f : 0);
        /// <summary>1 with free hands, less with something heavy.</summary>
        public float Burden { get; set; } = 1; /// <summary>0 fresh, 1 worn out. Leaping from branch to branch, hanging, climbing fast and swimming all cost breath; resting gives it back.</summary>
        public float Tired { get; private set; } /// <summary>Out of breath: no leaping, and hands that slip off, until some of it is back.</summary>
        public bool Spent { get; private set; } /// <summary>A leap was asked for without the breath for it.</summary>
        public event System.Action Refused; float slip;
        /// <summary>What a leap takes out of a monkey. A well-timed swing carries it for less.</summary>
        const float LeapCost = .27f, PrimeCost = .19f, HangCost = .035f, ClimbCost = .06f, Rested = .5f; bool hop;                 // a hop out of deep water: slow, tiring, and no rest
        /// <summary>A leap has just been timed well.</summary>
        public event System.Action Swished;

        CharacterController cc; Vector3 planar, offPos; Quaternion offRot = Quaternion.identity; Grip leapTo; Vector3 edgeFrom, edgeTo; float edgeLen;
        float vy, h, ang, s, theta, omega, modeTime, noGrab, noMount, push, airTime, leapT, leapLen, ask, zipD, zipV; int face = 1; bool leaping, blend, jumping; ZipLine line;

        void Awake() => cc = GetComponent<CharacterController>();
        void OnDisable() { if (cc) cc.enabled = false; }
        void OnEnable() { if (cc) cc.enabled = true; }

        void Set(MoveMode m, ClimbTree t = null, int b = -1)
        {
            Mode = m; Tree = t; BranchIndex = b; modeTime = 0; push = 0; bool onTree = m is MoveMode.Climb or MoveMode.Branch or MoveMode.Hang or MoveMode.Zip or MoveMode.Vault; leaping = jumping = false; if (m == MoveMode.Ground) Flow = 0; cc.enabled = !onTree; blend = onTree && m != MoveMode.Vault;
        }

        public void Teleport(Vector3 p, float yaw) { cc.enabled = false; transform.SetPositionAndRotation(p, Quaternion.Euler(0, yaw, 0)); planar = Vector3.zero; vy = 0; Set(MoveMode.Ground); }

        public void KnockDown() { var v = Velocity; Set(MoveMode.Downed); planar = new Vector3(v.x, 0, v.z) * .4f; vy = 1.5f; }

        public void Tick(in MonkeyCommand c, float dt)
        {
            if (dt <= 0) return; var before = transform.position; modeTime += dt; noGrab -= dt; noMount -= dt; ask = c.jump ? .14f : ask - dt; if (Mode != MoveMode.Air) hop = false; Breathe(c, dt);
            switch (Mode)
            {
                case MoveMode.Ground: Ground(c, dt); break;
                case MoveMode.Air: Air(c, dt); break;
                case MoveMode.Climb: Climb(c, dt); break;
                case MoveMode.Branch: OnBranch(c, dt); break;
                case MoveMode.Hang: Hang(c, dt); break;
                case MoveMode.Zip: Ride(c, dt); break;
                case MoveMode.Swim: Swim(c, dt); break;
                case MoveMode.Vault: { float k = Mathf.Clamp01(modeTime / edgeLen); transform.position = Ledge.Path(edgeFrom, edgeTo, k); Turn(edgeTo - edgeFrom, 14, dt); if (k >= 1) { planar = Flat(edgeTo - edgeFrom).normalized * 1.5f; airTime = 0; Set(MoveMode.Ground); } break; }
                case MoveMode.Downed: if (Immersed > .28f) { vy = Mathf.MoveTowards(vy, (Immersed - .32f) * 3, 20 * dt); planar *= Mathf.Exp(-2 * dt); cc.Move((planar + Vector3.up * vy) * dt); break; } vy -= Gravity * dt; planar *= Mathf.Exp(-3 * dt); cc.Move((planar + Vector3.up * vy) * dt); if (cc.isGrounded) { vy = -2; planar = Vector3.zero; } break;
            }
            Velocity = Vector3.Lerp(Velocity, (transform.position - before) / dt, 1 - Mathf.Exp(-18 * dt));
        }

        void Breathe(in MonkeyCommand c, float dt)
        {
            bool still = c.move.sqrMagnitude < .04f && c.stick.sqrMagnitude < .04f; if (Mode != MoveMode.Swim && !hop) Tired = Mathf.Clamp01(Tired + dt * Mode switch { MoveMode.Hang => HangCost, MoveMode.Climb => c.run && !still ? ClimbCost : still ? -.07f : -.03f, MoveMode.Air => 0, MoveMode.Ground or MoveMode.Branch => still ? -.17f : c.run ? -.08f : -.12f, _ => -.12f });
            if (Tired >= .999f) Spent = true; else if (Tired < Rested) Spent = false; slip = Spent && Mode == MoveMode.Hang ? slip + dt : 0;
        }
        /// <summary>Takes the breath for a leap. False when there is none left.</summary>
        bool Effort(float cost) { if (Spent) { ask = 0; Refused?.Invoke(); return false; } Tired = Mathf.Min(1, Tired + cost); return true; }

        // ------------------------------------------------------------ ground and air
        void Ground(in MonkeyCommand c, float dt)
        {
            var wish = Vector3.ClampMagnitude(Flat(c.move), 1) * ((c.run ? runSpeed * (Spent ? .78f : 1) : walkSpeed) * Burden * (1 - .5f * Mathf.InverseLerp(.08f, .45f, Immersed))); planar = Vector3.MoveTowards(planar, wish, 26 * dt); if (Immersed > .46f) { Set(MoveMode.Swim); return; } vy = -4; Turn(planar, 12, dt);
            cc.Move((planar + Vector3.up * vy) * dt); Fence(); airTime = cc.isGrounded ? 0 : airTime + dt;
            if (airTime > .12f) { vy = 0; Set(MoveMode.Air); return; }
            var t = TreeRegistry.NearestTrunk(transform.position, ask > 0 ? .95f : .42f, out float ht);
            if (t)
            {
                bool toward = Vector3.Dot(wish.normalized, Flat(t.BasePos - transform.position).normalized) > .55f; push = toward ? push + dt : 0;
                if (ask > 0 || push > .16f) { ask = 0; Grab(t, ht); return; }
            }
            if (ask > 0 && c.pull && Pull(c, 1.0f, 2.4f)) return;
            if (ask > 0) { ask = 0; vy = jumpSpeed; if (c.run) planar *= 1.12f; Set(MoveMode.Air); jumping = true; }       // a press just before landing still counts
        }

        void Air(in MonkeyCommand c, float dt)
        {
            if (leaping) { Leap(dt); return; }
            planar = Vector3.MoveTowards(planar, Vector3.ClampMagnitude(Flat(c.move), 1) * ((hop ? GameConfig.Get.monkeySwim : runSpeed) * Burden), 10 * dt); if (vy < 0 && Immersed > .40f) { vy *= .35f; Set(MoveMode.Swim); return; } vy -= (vy > 0 ? jumping && !c.held ? 30 : 13.5f : 17) * dt; Turn(planar, 8, dt); if (vy < 0) { float up = Bouncer.Under(transform.position); if (up > 0) { vy = c.held ? up * 1.14f : up; jumping = false; } } cc.Move((planar + Vector3.up * vy) * dt); Fence();
            if (cc.isGrounded && vy < 0) { airTime = 0; Set(MoveMode.Ground); return; }
            if (noGrab > 0) return; if (c.pull && c.held && vy < 2 && c.move.sqrMagnitude > .3f && Pull(c, .22f, 1.05f)) return;
            var g = Spent ? default : TreeRegistry.NearestBranch(transform.position + Vector3.up * Reach, .85f); if (g.Valid) { Catch(g, planar); return; }
            var t = TreeRegistry.NearestTrunk(transform.position, .38f, out float ht); if (t && (vy < 0 || c.jump)) Grab(t, ht);
        }

        // ------------------------------------------------------------ water and edges
        /// <summary>Metres of water above the feet.</summary>
        float Immersed { get { var p = transform.position; return p.y > WorldShape.WaterLevel + .3f || WorldShape.Depth(p) <= 0 ? 0 : Mathf.Max(0, WorldShape.Surface(p) - p.y); } }
        bool Pull(in MonkeyCommand c, float low, float high)
        {
            var d = c.move.sqrMagnitude > .1f ? Flat(c.move) : Flat(transform.forward); if (!Ledge.Find(transform.position, d, cc.radius, cc.height, low, high, out var top)) return false; ask = 0; edgeFrom = transform.position; edgeTo = top; edgeLen = Ledge.Time(top.y - edgeFrom.y) * .72f; Set(MoveMode.Vault); return true;
        }
        /// <summary>Paddles on the swell. The current carries whoever is exhausted or too far out back to the island.</summary>
        void Swim(in MonkeyCommand c, float dt)
        {
            var cfg = GameConfig.Get; var p = transform.position; float depth = WorldShape.Depth(p), coast = WorldShape.Coast(new Vector2(p.x, p.z)); Tired = Mathf.Min(1, Tired + dt / cfg.swimSeconds); bool done = Tired >= 1; var home = -Flat(p).normalized; var wish = Vector3.ClampMagnitude(Flat(c.move), 1) * (cfg.monkeySwim * Burden * (done ? .3f : 1)) + home * ((done ? 2.1f : 0) + 1.6f * Mathf.InverseLerp(20, 30, coast));
            planar = Vector3.MoveTowards(planar, wish, 7 * dt); float want = WorldShape.Surface(p) - .38f; vy = Mathf.Clamp(vy + ((want - p.y) * 30 - vy * 8) * dt, -5, 3); Turn(planar, 7, dt); cc.Move((planar + Vector3.up * vy) * dt); Fence(); if (ask > 0) { if (c.pull && Pull(c, .3f, 1.9f)) return; if (modeTime > .5f && !done) { ask = 0; vy = 4.4f; Tired = Mathf.Min(1, Tired + .05f); Set(MoveMode.Air); jumping = hop = true; return; } }
            if (depth < .40f && cc.isGrounded || depth <= 0) { airTime = 0; Set(MoveMode.Ground); }
        }

        void LeapAt(Grip g)
        {
            var from = transform.position + Vector3.up * Reach; Vector3 d = g.point - from; float T = Mathf.Max(.34f, d.magnitude / (8.4f + (Mode == MoveMode.Hang ? Mathf.Abs(omega) * .55f + Flow * .6f : 0)));
            Set(MoveMode.Air); cc.enabled = false; leaping = true; leapTo = g; leapT = 0; leapLen = T; planar = Flat(d) / T; vy = d.y / T + .5f * Gravity * T;
        }

        void Leap(float dt)
        {
            leapT += dt; vy -= Gravity * dt; Turn(planar, 14, dt); transform.position += (planar + Vector3.up * vy) * dt; if (leapT >= leapLen) { leaping = false; Catch(leapTo, planar); }
        }

        void Drop(Vector3 v) { planar = Flat(v); vy = v.y; noGrab = .45f; transform.rotation = Quaternion.LookRotation(Flat(transform.forward).normalized); Set(MoveMode.Air); }

        // ------------------------------------------------------------ trunk
        void Grab(ClimbTree t, float ht)
        {
            t.Trunk(ht, out var axis, out _, out _); var d = transform.position - axis; ang = Mathf.Atan2(d.z, d.x); h = Mathf.Max(ht, .12f); Set(MoveMode.Climb, t); Place(0);
        }

        void Climb(in MonkeyCommand c, float dt)
        {
            Tree.Trunk(h, out _, out float r, out _); float v = c.run && !Spent ? climbRun : climbSpeed; h += c.stick.y * v * dt; ang += c.stick.x * v * .8f / (r + Hug) * dt;
            if (h < .05f && c.stick.y < 0) { transform.rotation = Quaternion.LookRotation(Flat(transform.forward)); planar = Vector3.zero; Set(MoveMode.Ground); airTime = 0; return; }
            h = Mathf.Clamp(h, 0, Tree.TrunkHeight - 1.2f); Place(dt);
            if (c.mount || (c.stick.y > .3f && noMount < 0)) { int b = BranchAt(h, c.mount ? 1.5f : .16f, c.mount ? 180 : 48); if (b >= 0) { Mount(b, .62f); return; } }
            if (c.jump)
            {
                var g = TreeRegistry.FindLeap(transform.position + Vector3.up * Reach, c.aim, null, -1); if (g.Valid) { if (Effort(LeapCost)) LeapAt(g); return; }
                var o = Out(); Drop(o * 4 + Vector3.up * 3.2f); transform.rotation = Quaternion.LookRotation(Flat(o));
            }
        }

        int BranchAt(float ht, float tol, float maxAngle)
        {
            int best = -1; float score = 1e9f;
            for (int b = 0; b < Tree.BranchCount; b++)
            {
                float dh = Mathf.Abs(Tree.BranchHeight(b) - (ht + .75f)), da = Mathf.Abs(Mathf.DeltaAngle(ang * Mathf.Rad2Deg, Tree.BranchAngle(b) * Mathf.Rad2Deg)); if (dh > tol || da > maxAngle) continue;
                float sc = dh + da * .01f; if (sc < score) { score = sc; best = b; }
            }
            return best;
        }

        Vector3 Out() => new Vector3(Mathf.Cos(ang), 0, Mathf.Sin(ang));

        // ------------------------------------------------------------ branches
        void Mount(int b, float at) { s = at; face = 1; Set(MoveMode.Branch, Tree, b); Place(0); }

        void OnBranch(in MonkeyCommand c, float dt)
        {
            Tree.Branch(BranchIndex, s, out _, out _, out var dir); float along = Vector3.Dot(c.move, Flat(dir).normalized); if (Mathf.Abs(along) > .25f) face = along > 0 ? 1 : -1;
            s = Mathf.Min(s + (Mathf.Abs(along) > .25f ? along : 0) * (c.run ? 4.2f : 1.7f) * dt, Tree.BranchLength(BranchIndex) - .1f);
            if (Tree.rope) s = Mathf.Max(s, .3f); else if (s < .42f) { ang = Tree.BranchAngle(BranchIndex); h = Mathf.Max(.2f, Tree.BranchHeight(BranchIndex) - .75f); noMount = .9f; Set(MoveMode.Climb, Tree); Place(0); return; }
            Place(dt);
            if (c.drop) { theta = 0; omega = 0; Tree.Branch(BranchIndex, s, out _, out _, out dir); face = Vector3.Dot(Side(dir), c.aim) >= 0 ? 1 : -1; Set(MoveMode.Hang, Tree, BranchIndex); Place(0); return; }
            if (c.jump) { var g = TreeRegistry.FindLeap(transform.position + Vector3.up * Reach, c.aim, Tree, BranchIndex); if (g.Valid) { if (Effort(LeapCost)) LeapAt(g); } else Drop(Flat(c.aim).normalized * 4.2f + Vector3.up * 4.4f); }
        }

        static Vector3 Side(Vector3 dir) => Vector3.Cross(Vector3.up, dir).normalized;

        void Catch(Grip g, Vector3 v)
        {
            s = Mathf.Clamp(g.s, .5f, g.tree.BranchLength(g.branch) - .12f); g.tree.Branch(g.branch, s, out _, out _, out var dir); var n = Side(dir); float f = Vector3.Dot(v, n); face = f >= 0 ? 1 : -1;
            theta = -Mathf.Clamp(Mathf.Abs(f) * .10f, 0, .85f); omega = Mathf.Clamp(Mathf.Abs(f) * .68f, .6f, 5.4f); Set(MoveMode.Hang, g.tree, g.branch); Place(0);
        }

        void Hang(in MonkeyCommand c, float dt)
        {
            Tree.Branch(BranchIndex, s, out _, out _, out var dir); var n = Side(dir) * face; float m = Vector3.Dot(c.move, n), along = Vector3.Dot(c.move, Flat(dir).normalized);
            for (int i = 0; i < 2; i++)                                   // pendulum: hold a direction to build up the swing
            {
                float d = dt * .5f, pump = m * 7.2f * (Mathf.Sign(omega) == Mathf.Sign(m) ? 1 : .15f); omega += (-Gravity / 1.05f * Mathf.Sin(theta) - .30f * omega + pump) * d; theta += omega * d;
                if (Mathf.Abs(theta) > 1.5f) { theta = Mathf.Sign(theta) * 1.5f; omega *= .4f; }
            }
            s = Mathf.Clamp(s + (Mathf.Abs(along) > .35f ? along : 0) * 1.5f * dt, .5f, Tree.BranchLength(BranchIndex) - .12f);
            if (Mathf.Abs(theta) < .35f && Mathf.Abs(omega) < 1.3f && Vector3.Dot(Flat(c.aim).normalized, n) < -.45f && modeTime > .5f) { face = -face; theta = -theta; omega = -omega; blend = true; }
            Place(dt);
            if (c.mount) { face = 1; Set(MoveMode.Branch, Tree, BranchIndex); Place(0); return; }
            if (c.drop || slip > 2.2f) { Drop(Release() * .7f); return; }
            if (modeTime > 3.5f) Flow = 0;
            if (c.jump) { bool prime = Prime; var g = TreeRegistry.FindLeap(transform.position + transform.up * Reach, c.aim, Tree, BranchIndex, LeapRange); if (g.Valid && !Effort(prime ? PrimeCost : LeapCost)) return; Flow = prime ? Mathf.Min(3, Flow + 1) : 0; if (prime) Swished?.Invoke(); if (g.Valid) LeapAt(g); else Drop(Release() * (prime ? 1.2f : 1) + Vector3.up * 2.9f); }
        }

        Vector3 Release() => transform.forward * (omega * Reach * 1.35f);

        // ------------------------------------------------------------ zip line
        public void Zip(ZipLine l) { if (Mode is MoveMode.Downed or MoveMode.Zip or MoveMode.Vault) return; line = l; zipD = 1.4f; zipV = 4; Set(MoveMode.Zip); }
        void Ride(in MonkeyCommand c, float dt)
        {
            zipV = line.Next(zipV, zipD, dt); zipD += zipV * dt; var d = line.Dir(zipD); Settle(line.Point(zipD) + Vector3.down * (Reach + .20f), Quaternion.LookRotation(Flat(d)), dt); if (c.jump && modeTime > .3f || c.drop || zipD > line.Length - 1.6f) Drop(d * (zipV * .75f) + Vector3.up * (c.jump ? 4.5f : .5f));
        }

        /// <summary>Turns a monkey that is standing still.</summary>
        public void Face(Vector3 d, float dt) { if (Mode == MoveMode.Ground) Turn(d, 9, dt); }

        // ------------------------------------------------------------ pose on the tree
        void Place(float dt)
        {
            Vector3 p; Quaternion q;
            if (Mode == MoveMode.Climb)
            {
                Tree.Trunk(h, out var axis, out float r, out var up); var o = Vector3.ProjectOnPlane(Out(), up).normalized; p = axis + o * (r + Hug); q = Quaternion.LookRotation(-o, up);
            }
            else
            {
                Tree.Branch(BranchIndex, s, out var c, out float r, out var dir);
                if (Mode == MoveMode.Branch) { var f = dir * face; p = c + Vector3.up * r; q = Quaternion.LookRotation(f, Vector3.Cross(f, Vector3.Cross(Vector3.up, f))); }
                else { var n = Side(dir) * face; float sn = Mathf.Sin(theta), cs = Mathf.Cos(theta); var up = Vector3.up * cs - n * sn; p = c - up * Reach; q = Quaternion.LookRotation(n * cs + Vector3.up * sn, up); }
            }
            Settle(p, q, dt);
        }
        void Settle(Vector3 p, Quaternion q, float dt)
        {
            if (blend) { offPos = transform.position - p; offRot = transform.rotation * Quaternion.Inverse(q); blend = false; }
            float k = Mathf.Exp(-13 * dt); offPos *= k; offRot = Quaternion.Slerp(Quaternion.identity, offRot, k); transform.SetPositionAndRotation(p + offPos, offRot * q);
        }

        void Turn(Vector3 v, float k, float dt) { v = Flat(v); if (v.sqrMagnitude > .04f) transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(v), 1 - Mathf.Exp(-k * dt)); }
        void Fence() { var p = WorldShape.KeepInside(transform.position); if (p != transform.position) { cc.enabled = false; transform.position = p; cc.enabled = true; } if (transform.position.y < -20) Teleport(WorldShape.Ground(transform.position.x, transform.position.z) + Vector3.up, 0); }
        static Vector3 Flat(Vector3 v) => new(v.x, 0, v.z);
    }
}

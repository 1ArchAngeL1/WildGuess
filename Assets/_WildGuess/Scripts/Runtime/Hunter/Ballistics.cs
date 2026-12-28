using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    /// <summary>
    /// Bullets in flight. They leave at the real speed of their cartridge, slow down in the air, drop, glance off stone and die in water.
    /// The shooter's own machine decides what was hit, on exactly the picture the shooter saw; everywhere else the same rounds are only shown.
    /// </summary>
    [DefaultExecutionOrder(40)]
    public class Ballistics : MonoBehaviour
    {
        class Round { public WeaponDef def; public HunterArsenal by; public int kind, born, bounces; public bool real, heard, done; public Vector3 from, p, v, off; public float gone, dying; public LineRenderer line; }
        static Ballistics me; readonly List<Round> live = new(); readonly Stack<LineRenderer> spare = new(); const float Gravity = 9.81f;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void Clear() => me = null;

        /// <summary>Sends off every pellet of one shot. The same seed scatters them the same way on every machine. The sights are set so that the round crosses the line of sight at the gun's zero.</summary>
        public static void Fire(HunterArsenal by, int kind, Vector3 eye, Vector3 dir, float spread, int seed, Vector3 muzzle, bool real)
        {
            if (!me) me = new GameObject("Bullets").AddComponent<Ballistics>(); var d = GameConfig.Get.weapons[kind]; var rng = new System.Random(seed); float Roll() => (float)rng.NextDouble(); var look = Quaternion.LookRotation(dir); float lift = Mathf.Atan(Gravity * d.zero / (2 * d.speed * d.speed)) * Mathf.Rad2Deg;
            for (int i = 0; i < d.pellets; i++)
            {
                float a = Roll() * 6.2832f, r = d.pellets > 1 ? spread * Mathf.Sqrt(-.62f * Mathf.Log(1 - Roll() * .96f)) : spread * Mathf.Sqrt(Roll()); var q = look * Quaternion.Euler(Mathf.Sin(a) * r - lift, Mathf.Cos(a) * r, 0) * Vector3.forward;
                var b = new Round { def = d, by = by, kind = kind, real = real, from = eye, p = eye, v = q * (d.speed * (d.pellets > 1 ? .93f + Roll() * .14f : .99f + Roll() * .02f)), off = muzzle - eye, born = Time.frameCount, line = me.Line() }; me.live.Add(b); me.Step(b, Mathf.Clamp(Time.deltaTime, .008f, .034f));
            }
        }

        LineRenderer Line()
        {
            if (spare.Count > 0) { var l = spare.Pop(); l.enabled = true; return l; } var n = new GameObject("Tracer").AddComponent<LineRenderer>(); n.transform.SetParent(transform, false); n.sharedMaterial = GameConfig.Get.fxTracer; n.startColor = new Color(1, .88f, .55f, 0); n.endColor = new Color(1, .93f, .72f, .9f); n.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; return n;
        }

        void Update()
        {
            float dt = Mathf.Min(Time.deltaTime, .05f); if (dt <= 0) return; for (int i = live.Count - 1; i >= 0; i--) { var b = live[i]; if (b.born == Time.frameCount) continue; if (!b.done && b.by) { Step(b, dt); continue; } if ((b.dying += dt) < .03f) continue; b.line.enabled = false; spare.Push(b.line); live.RemoveAt(i); }
        }

        void Step(Round b, float dt)
        {
            var start = b.p; float left = dt; for (int hop = 0; hop < 3 && left > 1e-5f && !b.done; hop++)
            {
                b.v += (Vector3.down * Gravity - b.v * (b.v.magnitude * b.def.drag)) * left; var d = b.v.normalized; float speed = b.v.magnitude, len = Mathf.Min(speed * left, b.def.range - b.gone); var a = b.p; bool wall = Physics.Raycast(a, d, out var h, len, Layers.World, QueryTriggerInteraction.Ignore); float far = wall ? h.distance : len, sea = Sea(a, d, far); if (sea < far) { far = sea; wall = false; }
                if (!b.by.Mine && !b.heard) Whizz(b, a, a + d * far);
                if (HitMesh.Trace(a, a + d * far, out var hit)) { if (b.real && b.def.pellets == 1) HitMesh.Deeper(ref hit, d, .45f); b.p = hit.point; b.gone += hit.distance; b.done = true; if (b.real) { Fx.Fur(hit.point, hit.normal); Sfx.Play(GameConfig.Get.thwack, hit.point, .8f, 60, .1f); b.by.Landed(hit, b.kind, d, b.gone); } break; }
                b.p = a + d * far; b.gone += far; if (sea <= far) { b.done = true; Fx.Splash(b.p, b.def.pellets > 1 ? .10f : .30f); break; } if (!wall) { if (b.gone >= b.def.range - .01f) b.done = true; break; }
                var s = Footing.Of(h.collider, h.point); float graze = 90 - Vector3.Angle(-d, h.normal); bool skips = b.bounces == 0 && graze < 17 && s is Surface.Stone or Surface.Metal && b.bounces == 0; Fx.Impact(h.point, h.normal, s, b.def.pellets > 1 ? .55f : 1); if (!skips) { b.done = true; break; }
                b.bounces++; left *= 1 - far / Mathf.Max(.01f, speed * left); var out1 = Vector3.Reflect(d, h.normal); b.v = (out1 + Random.insideUnitSphere * .07f).normalized * (speed * .55f); b.p = h.point + h.normal * .01f; Sfx.Play(GameConfig.Get.ricochet, h.point, .7f, 70, .15f);
            }
            // seen from the side the streak starts at the barrel and joins the true path after a few metres
            Vector3 Shown(Vector3 p, float at) => p + b.off * Mathf.Exp(-at * .22f); float went = Vector3.Distance(start, b.p); b.line.SetPosition(0, Shown(start, b.gone - went)); b.line.SetPosition(1, Shown(b.p, b.gone)); float wide = .010f + Vector3.Distance(b.p, Camera.main ? Camera.main.transform.position : b.p) * .0006f; b.line.startWidth = wide * .5f; b.line.endWidth = wide * (b.def.pellets > 1 ? .7f : 1);
        }

        /// <summary>How far along this line the water is, if it goes in at all.</summary>
        static float Sea(Vector3 a, Vector3 d, float len) { if (d.y >= 0 || a.y < WorldShape.WaterLevel || a.y + d.y * len > WorldShape.WaterLevel) return 1e9f; float t = (a.y - WorldShape.WaterLevel) / -d.y; return WorldShape.Depth(a + d * t) > .05f ? t : 1e9f; }

        /// <summary>A round that passes close to an ear cracks.</summary>
        static void Whizz(Round b, Vector3 a, Vector3 e) { var c = Camera.main; if (!c) return; var o = c.transform.position; var d = e - a; float t = Mathf.Clamp01(Vector3.Dot(o - a, d) / Mathf.Max(1e-4f, d.sqrMagnitude)); var near = a + d * t; if (t <= 0 || (near - o).sqrMagnitude > 9 || (near - b.from).sqrMagnitude < 36) return; b.heard = true; Sfx.Play(GameConfig.Get.whiz, near, .9f, 22, .12f); }
    }
}

using UnityEngine;

namespace WildGuess
{
    /// <summary>A thrown banana, or something worse. Every machine flies its own copy; only the server's copy decides what it hit.</summary>
    public class FlyingBanana : MonoBehaviour
    {
        const float Fall = 9; Vector3 v; float life = 4; MonkeyAvatar from; bool judge, dung;
        /// <summary>The speed that carries a throw from one point to another.</summary>
        public static Vector3 Aim(Vector3 a, Vector3 b, float speed) { var d = b - a; float t = Mathf.Max(.05f, d.magnitude / speed); return d / t + Vector3.up * (.5f * Fall * t); }
        public static void Throw(MonkeyAvatar from, Vector3 p, Vector3 v, bool judge, bool dung) { var g = Instantiate(dung ? GameConfig.Get.dung : GameConfig.Get.banana, p, Random.rotation); var b = g.AddComponent<FlyingBanana>(); b.dung = dung; if (dung) g.transform.localScale *= 1.8f; b.v = v; b.from = from; b.judge = judge; Sfx.Play(GameConfig.Get.throwit, p, .5f, 24, .1f); }

        void Update()
        {
            float dt = Time.deltaTime; if ((life -= dt) < 0) { Destroy(gameObject); return; } v.y -= Fall * dt; Vector3 a = transform.position, d = v * dt; transform.Rotate(new Vector3(620, 90, 0) * dt, Space.Self);
            foreach (var h in HunterAvatar.All) if (h && Touches(h, a, a + d)) { Fx.Splat(a + d, dung); Sfx.Play(dung ? GameConfig.Get.squelch : GameConfig.Get.splat, a, .9f, 40); if (judge) h.Splat(from, dung ? Mess.Dung : Mess.Banana); Destroy(gameObject); return; }
            if (d.sqrMagnitude > 1e-8f && Physics.Raycast(a, d.normalized, out var hit, d.magnitude + .04f, Layers.World)) { Fx.Splat(hit.point, dung); Sfx.Play(dung ? GameConfig.Get.squelch : GameConfig.Get.splat, hit.point, dung ? .7f : .45f, 28); if (dung) Smear.Leave(hit.point, hit.normal); else if (judge) Peel.Leave(hit.point, hit.normal); Destroy(gameObject); return; } transform.position = a + d; if (transform.position.y < WorldShape.WaterLevel - .05f && WorldShape.Depth(transform.position) > 0) { Fx.Splash(transform.position, .22f); Destroy(gameObject); }
        }
        static bool Touches(HunterAvatar h, Vector3 a, Vector3 b) { for (int i = 0; i < 4; i++) { var p = Vector3.Lerp(a, b, i / 3f) - h.transform.position; if (p.y > .15f && p.y < 1.95f && p.x * p.x + p.z * p.z < .20f) return true; } return false; }
    }

    /// <summary>A brown mark where it landed. It dries up after a while.</summary>
    public class Smear : MonoBehaviour
    {
        float life; Vector3 size; static readonly System.Collections.Generic.Queue<Smear> all = new(); [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => all.Clear();
        public static void Leave(Vector3 p, Vector3 n) { var g = Instantiate(GameConfig.Get.smear, p + n * .012f, Quaternion.FromToRotation(Vector3.up, n) * Quaternion.Euler(0, Random.value * 360, 0)); var s = g.AddComponent<Smear>(); s.life = 40; s.size = Vector3.one * Random.Range(.85f, 1.35f); g.transform.localScale = s.size; all.Enqueue(s); while (all.Count > 24) { var o = all.Dequeue(); if (o) Destroy(o.gameObject); } }
        void Update() { if ((life -= Time.deltaTime) < 3) { transform.localScale = size * Mathf.Clamp01(life / 3); if (life <= 0) Destroy(gameObject); } }
    }
}

using UnityEngine;

namespace WildGuess
{
    /// <summary>A few parrots on a branch. They fly up when somebody hurries past below, which gives that somebody away.</summary>
    public class Birds : MonoBehaviour
    {
        public GameObject bird; public Material plumage; public Vector3[] perches; class One { public Transform t, l, r; public Vector3 home, from, to; public float u = 1, seed, yaw; } One[] all; float away, look;
        void Start()
        {
            all = new One[perches.Length]; for (int i = 0; i < all.Length; i++) { var g = Instantiate(bird, transform).transform; var o = all[i] = new One { t = g, home = perches[i], seed = i * 1.7f + transform.position.x, yaw = Mathf.Repeat(i * 137 + transform.position.z * 40, 360) }; foreach (var r in g.GetComponentsInChildren<Renderer>()) { r.sharedMaterial = Coat.Material(plumage, Coat.Bird(Mathf.Abs((int)(o.seed * 91)))); if (r.transform.parent.name == "WingL") o.l = r.transform.parent; if (r.transform.parent.name == "WingR") o.r = r.transform.parent; } g.SetPositionAndRotation(o.home, Quaternion.Euler(0, o.yaw, 0)); }
        }
        void OnEnable() => Fx.Bang += Shot; void OnDisable() => Fx.Bang -= Shot; void Shot(Vector3 p) { if ((p - transform.position).sqrMagnitude < 1600) Scare(); }
        void Scare() { if (away > 0 || all == null) { away = Mathf.Max(away, 9); return; } away = Random.Range(11f, 17f); Sfx.Play(GameConfig.Get.squawk, transform.position, .8f, 60, .12f); Fx.Leaves(transform.position, 8); foreach (var o in all) { o.from = o.t.position; o.u = 0; float a = Random.value * 6.28f; o.to = transform.position + new Vector3(Mathf.Cos(a) * 26, Random.Range(9f, 14f), Mathf.Sin(a) * 26); } }

        void Update()
        {
            if ((look -= Time.deltaTime) < 0 && away <= 0) { look = .2f; foreach (var m in MonkeyAvatar.All) if (m && m.Seen.sqrMagnitude > 20 && (m.transform.position - transform.position).sqrMagnitude < 46) { Scare(); break; } foreach (var h in HunterAvatar.All) if (h && h.Velocity.sqrMagnitude > 20 && Flat(h.transform.position - transform.position) < 40) { Scare(); break; } }
            bool back = away > 0 && (away -= Time.deltaTime) <= 0; float dt = Time.deltaTime;
            foreach (var o in all)
            {
                if (back) { o.from = o.t.position; o.to = o.home; o.u = 0; }
                if (o.u < 1) { o.u += dt / (away > 0 ? 3.2f : 4); float k = Mathf.SmoothStep(0, 1, o.u); var p = Vector3.Lerp(o.from, o.to, k) + Vector3.up * (Mathf.Sin(k * Mathf.PI) * 3); Fly(o, p, 17, dt); }
                else if (away > 0) { float a = Time.time * .5f + o.seed * 2; Fly(o, Vector3.Lerp(o.t.position, transform.position + new Vector3(Mathf.Cos(a) * 24, 11 + Mathf.Sin(a * 1.7f) * 2, Mathf.Sin(a) * 24), dt * 1.5f), 11, dt); }
                else { float t = Time.time + o.seed; o.t.SetPositionAndRotation(o.home + Vector3.up * (Mathf.Max(0, Mathf.Sin(t * .9f) - .93f) * .5f), Quaternion.Euler(Mathf.Sin(t * 1.3f) * 5, o.yaw + Mathf.Round(Mathf.PerlinNoise(t * .3f, 0) * 5) * 34, 0)); o.l.localRotation = Quaternion.Euler(0, 0, -78); o.r.localRotation = Quaternion.Euler(0, 0, 78); }
            }
        }
        static float Flat(Vector3 v) => v.x * v.x + v.z * v.z;
        static void Fly(One o, Vector3 p, float beat, float dt) { var d = p - o.t.position; o.t.position = p; if (d.sqrMagnitude > 1e-6f) o.t.rotation = Quaternion.Slerp(o.t.rotation, Quaternion.LookRotation(d) * Quaternion.Euler(38, 0, 0), dt * 6); float w = Mathf.Sin(Time.time * beat + o.seed) * 48; o.l.localRotation = Quaternion.Euler(0, 0, w); o.r.localRotation = Quaternion.Euler(0, 0, -w); }
    }
}

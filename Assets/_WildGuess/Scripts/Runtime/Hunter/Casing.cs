using UnityEngine;

namespace WildGuess
{
    /// <summary>An empty case that falls out of a gun, bounces and lies there for a while. Only for looks, so every machine drops its own.</summary>
    public class Casing : MonoBehaviour
    {
        Vector3 v, spin; float life = 9; int bounces; bool rest;
        public static void Drop(GameObject round, Vector3 p, Quaternion q, Vector3 v, float size, float life = 9)
        {
            var g = Instantiate(round, p, q); InHand.Mark(g, false); foreach (var r in g.GetComponentsInChildren<Renderer>()) if (r.name == "Metal_Bullet") r.enabled = false; g.transform.localScale = Vector3.one * size; var c = g.AddComponent<Casing>(); c.life = life; c.v = v + Random.insideUnitSphere * .35f; c.spin = Random.insideUnitSphere * 900;
        }
        void Update()
        {
            float dt = Time.deltaTime; if ((life -= dt) < 0) { Destroy(gameObject); return; } if (rest) return; if (transform.position.y < WorldShape.WaterLevel - .02f && WorldShape.Depth(transform.position) > 0) { WaterRipples.Stamp(transform.position, .08f, .05f); Destroy(gameObject); return; } v.y -= 9.8f * dt; var d = v * dt; transform.Rotate(spin * dt, Space.Self);
            if (Physics.Raycast(transform.position, d.normalized, out var h, d.magnitude + .012f, Layers.World)) { transform.position = h.point + h.normal * .008f; v = Vector3.Reflect(v, h.normal) * .32f; spin *= .5f; if (bounces == 0) Sfx.Play(GameConfig.Get.casing, h.point, .22f, 12, .2f); if (++bounces > 3 || v.magnitude < .3f) { rest = true; transform.rotation = Quaternion.FromToRotation(Vector3.up, h.normal) * Quaternion.Euler(0, Random.value * 360, 0); } } else transform.position += d;
        }
    }
}

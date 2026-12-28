using UnityEngine;

namespace WildGuess
{
    /// <summary>Surf that comes from the nearest stretch of shore, and fades in the middle of the island.</summary>
    [RequireComponent(typeof(AudioSource))]
    public class ShoreSound : MonoBehaviour
    {
        public float loudest = .55f, reach = 38; AudioSource s; void Awake() => s = GetComponent<AudioSource>();
        void Update()
        {
            var c = Camera.main; if (!c) return; var p = c.transform.position; var q = new Vector2(p.x, p.z); float d = WorldShape.Coast(q); var o = q - (q.sqrMagnitude > 1 ? q.normalized : Vector2.up) * (d - 3); transform.position = new Vector3(o.x, WorldShape.WaterLevel, o.y); float k = Mathf.Clamp01(1 - Mathf.Max(0, -d) / reach); s.volume = Mathf.MoveTowards(s.volume, loudest * k * k * Settings.Nature, Time.deltaTime * .5f);
        }
    }
}

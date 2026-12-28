using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    /// <summary>A big mushroom that throws anyone who lands on it high into the air.</summary>
    public class Bouncer : MonoBehaviour
    {
        public Transform cap; public float height = .9f, radius = .8f, push = 11.5f; float squash, wait; static readonly List<Bouncer> all = new(); [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => all.Clear();
        void OnEnable() => all.Add(this); void OnDisable() => all.Remove(this); bool Over(Vector3 p, float up) { float s = transform.localScale.x; var d = p - transform.position; return d.x * d.x + d.z * d.z < radius * radius * s * s && d.y > height * s - .30f && d.y < height * s + up; }
        /// <summary>Upward speed for a body landing here, or 0.</summary>
        public static float Under(Vector3 feet) { foreach (var b in all) if (b.Over(feet, .22f)) return b.push; return 0; }

        // every machine sees the jump for itself, so nothing needs sending
        void Update()
        {
            if ((wait -= Time.deltaTime) < 0) { foreach (var m in MonkeyAvatar.All) if (m && m.Rise > 5 && Over(m.transform.position, 1.1f)) { Boing(); break; } if (wait < 0) foreach (var h in HunterAvatar.All) if (h && h.Velocity.y > 5 && Over(h.transform.position, 1.1f)) { Boing(); break; } }
            if (squash > .001f) { squash *= Mathf.Exp(-3.2f * Time.deltaTime); float k = Mathf.Cos(Time.time * 26) * squash * .32f; cap.localScale = new Vector3(1 + k * .6f, 1 - k, 1 + k * .6f); }
        }
        void Boing() { wait = .45f; squash = 1; Sfx.Play(GameConfig.Get.boing, transform.position + Vector3.up, .8f, 40, .12f); }
    }
}

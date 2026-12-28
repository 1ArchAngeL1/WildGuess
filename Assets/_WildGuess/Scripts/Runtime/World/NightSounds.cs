using UnityEngine;

namespace WildGuess
{
    /// <summary>What makes the night uneasy: calls from the dark, twigs behind you, and a heartbeat when the hunter comes close to a hiding player.</summary>
    public class NightSounds : MonoBehaviour
    {
        public float calls = 24, twigs = 17, heartRange = 24; float call = 9, twig = 12, beat;

        void Update()
        {
            if (!Camera.main) return; var cfg = GameConfig.Get; var ear = Camera.main.transform; float dt = Time.deltaTime; var mm = MatchManager.Instance; bool playing = mm && mm.Phase == Phase.Hunt;
            if ((call -= dt) < 0) { call = calls * Random.Range(.6f, 1.5f); bool howl = Random.value < .35f; Sfx.Play(howl ? cfg.howl : cfg.owl, ear.position + Around(ear, 28, 180) + Vector3.up * 6, howl ? .5f : .6f, 95, .07f); }
            if (playing && (twig -= dt) < 0) { twig = twigs * Random.Range(.6f, 1.6f); Sfx.Play(cfg.twig, ear.position + Around(ear, Random.Range(6f, 12f), 80), .55f, 26, .16f); }
            var me = MonkeyAvatar.Local; if (!playing || !me || me.Hunt.IsDown) return; var h = HunterAvatar.Nearest(me.transform.position); float d = h ? Vector3.Distance(h.transform.position, me.transform.position) : 99; if (d > heartRange) { beat = 0; return; }
            float near = 1 - Mathf.Clamp01((d - 4) / (heartRange - 4)); if ((beat -= dt) < 0) { beat = Mathf.Lerp(1.35f, .62f, near); Sfx.Ui(cfg.heart, Mathf.Lerp(.12f, .85f, near)); }
        }

        // somewhere behind the listener, within the given angle of straight back
        static Vector3 Around(Transform ear, float r, float spread) { var back = -ear.forward; back.y = 0; return Quaternion.Euler(0, Random.Range(-spread, spread), 0) * back.normalized * r; }
    }
}

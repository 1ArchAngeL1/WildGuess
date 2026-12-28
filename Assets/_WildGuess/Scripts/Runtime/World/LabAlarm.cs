using UnityEngine;

namespace WildGuess
{
    /// <summary>The laboratory's alarm: a red lamp that turns and a siren, for as long as the monkeys have their head start, then a tired blink.</summary>
    public class LabAlarm : MonoBehaviour
    {
        public float power = 26, loud = .55f; Light l; AudioSource siren; float level, zap = 6;
        void Awake() { l = GetComponent<Light>(); siren = gameObject.AddComponent<AudioSource>(); siren.clip = GameConfig.Get.alarm; siren.loop = true; siren.playOnAwake = false; siren.spatialBlend = 1; siren.rolloffMode = AudioRolloffMode.Linear; siren.minDistance = 5; siren.maxDistance = 125; siren.dopplerLevel = 0; }
        void Update()
        {
            float dt = Time.deltaTime; var mm = MatchManager.Instance; bool on = mm && mm.Phase == Phase.Hiding; level = Mathf.MoveTowards(level, on ? 1 : 0, dt * (on ? 2 : .4f)); float a = Time.time * 210; transform.localRotation = Quaternion.Euler(14, a % 360, 0); l.enabled = level > .01f; l.intensity = power * level;
            siren.volume = loud * level * Settings.Effects; if (level > .01f && !siren.isPlaying) siren.Play(); else if (level <= .01f && siren.isPlaying) siren.Stop();
            var cam = Camera.main; if ((zap -= dt) < 0) { zap = Random.Range(5f, 14f); if (cam && Vector3.Distance(cam.transform.position, transform.position) < 28) { var p = transform.parent.TransformPoint(new Vector3(-1.1f, 3.0f, 2.6f)); Sfx.Play(GameConfig.Get.zap, p, .35f, 22, .15f); Fx.Spark(p, 7, .05f); } }
        }
    }
}

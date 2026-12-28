using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    /// <summary>A rope from the lookout tower down to the beach. Anyone can ride it; everybody can see and hear who does.</summary>
    public class ZipLine : MonoBehaviour, IInteractable, IMonkeyUse
    {
        public Vector3 a, b; public float sag = 3; public float Length => Vector3.Distance(a, b); public static ZipLine Instance { get; private set; } void OnEnable() => Instance = this; void OnDisable() { if (Instance == this) Instance = null; }
        public Vector3 Point(float d) { float t = Mathf.Clamp01(d / Length); return Vector3.Lerp(a, b, t) + Vector3.down * (sag * 4 * t * (1 - t)); }
        public Vector3 Dir(float d) => (Point(d + .4f) - Point(d - .4f)).normalized;
        /// <summary>Speed after one more frame: faster downhill, never faster than is fun.</summary>
        public float Next(float v, float d, float dt) => Mathf.Clamp(v + (-Dir(d).y * 26 + 2.2f - v * v * .020f) * dt, 2.5f, 15);
        public string Prompt => "Ride the zip line"; public void Interact(HunterAvatar who) => who.Zip(this); public string PromptFor(MonkeyAvatar who) => Prompt; public void Use(MonkeyAvatar who) => who.Motor.Zip(this);
    }

    /// <summary>The sound and the handle of somebody riding the rope.</summary>
    public class ZipRide
    {
        GameObject handle; AudioSource hum;
        public void Show(bool on, Vector3 grip, Transform who)
        {
            if (!on) { if (handle) { Object.Destroy(handle); handle = null; } return; } var line = ZipLine.Instance; if (!line) return;
            if (!handle) { handle = Object.Instantiate(GameConfig.Get.zipHandle); hum = handle.AddComponent<AudioSource>(); hum.clip = GameConfig.Get.zip; hum.loop = true; hum.spatialBlend = 1; hum.minDistance = 2; hum.maxDistance = 55; hum.rolloffMode = AudioRolloffMode.Linear; hum.volume = .55f; hum.Play(); }
            var d = line.b - line.a; float t = Mathf.Clamp01(Vector3.Dot(grip - line.a, d) / d.sqrMagnitude) * line.Length; handle.transform.SetPositionAndRotation(line.Point(t), Quaternion.LookRotation(line.Dir(t))); hum.pitch = Mathf.Lerp(.8f, 1.25f, t / line.Length);
        }
    }
}

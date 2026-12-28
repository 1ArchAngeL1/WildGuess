using UnityEngine;

namespace WildGuess
{
    /// <summary>Warm flicker for fires and lanterns.</summary>
    public class Flicker : MonoBehaviour
    {
        public float amount = .25f, speed = 7; [Tooltip("Failing tubes: dark for a moment now and then"), Range(0, 1)] public float broken; Light l; float b;
        void Awake() { l = GetComponent<Light>(); b = l.intensity; }
        void Update() { float t = Time.time, k = broken > 0 && Mathf.PerlinNoise(t * .45f, transform.position.z) < broken && Mathf.PerlinNoise(t * 23, 7) < .55f ? .08f : 1; l.intensity = b * k * (1 - amount * .5f + amount * Mathf.PerlinNoise(t * speed, transform.position.x)); }
    }
}

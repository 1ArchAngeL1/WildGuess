using UnityEngine;

namespace WildGuess
{
    /// <summary>Rides the same swell the sea is drawn with, and leans the way the water leans: boats and buoys.</summary>
    public class Floater : MonoBehaviour
    {
        public float heave = .07f, tilt = 3; Vector3 p; Quaternion q, lean = Quaternion.identity; float o;
        void Awake() { p = transform.position; q = transform.rotation; o = p.x * .7f + p.z * .4f; }
        void Update() { float t = Time.time + o; var a = new Vector2(p.x, p.z); float h = WorldShape.Swell(a), hx = WorldShape.Swell(a + Vector2.right), hz = WorldShape.Swell(a + Vector2.up); lean = Quaternion.Slerp(lean, Quaternion.FromToRotation(Vector3.up, new Vector3((h - hx) * 2.5f, 1, (h - hz) * 2.5f)), 1 - Mathf.Exp(-2 * Time.deltaTime)); transform.SetPositionAndRotation(p + Vector3.up * (h + Mathf.Sin(t * 1.7f) * heave * .4f), lean * q * Quaternion.Euler(Mathf.Sin(t * .8f) * tilt, 0, Mathf.Cos(t * 1.1f) * tilt * .8f)); }
    }
}

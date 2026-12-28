using System.Linq;
using UnityEngine;

namespace WildGuess
{
    /// <summary>Drives the camera whenever no local character does: a slow drift behind the menu, or spectating after being caught.</summary>
    [DefaultExecutionOrder(10)]
    public class SceneCamera : MonoBehaviour
    {
        public Transform[] views; Camera cam; float yaw, pitch = 18, t; int watch; public static string Watching { get; private set; }
        void Awake() { cam = GetComponent<Camera>(); }

        void LateUpdate()
        {
            Watching = null; if (MonkeyAvatar.Local || HunterAvatar.Local) return; cam.nearClipPlane = .1f; var mm = MatchManager.Instance;
            if (mm && mm.Phase != Phase.Lobby)
            {
                var monkeys = FindObjectsByType<MonkeyAvatar>(FindObjectsSortMode.InstanceID).Where(m => !m.Hunt.IsDown).ToList(); int n = HunterAvatar.All.Count + monkeys.Count; if (n == 0) return; if (GameInput.Playing) { var l = Settings.Turned(GameInput.Look.ReadValue<Vector2>()); yaw += l.x; pitch = Mathf.Clamp(pitch - l.y, -30, 70); if (GameInput.Fire.WasPressedThisFrame()) watch++; if (GameInput.Aim.WasPressedThisFrame()) watch += n - 1; }
                watch %= n; Transform who = watch < HunterAvatar.All.Count ? HunterAvatar.All[watch].transform : monkeys[watch - HunterAvatar.All.Count].transform; Watching = watch < HunterAvatar.All.Count ? "the hunter" : "a monkey"; var q = Quaternion.Euler(pitch, yaw, 0); var p = who.position + Vector3.up * 1.2f; float d = 5; if (Physics.SphereCast(p, .2f, q * Vector3.back, out var h, d, Layers.World)) d = h.distance;
                cam.transform.SetPositionAndRotation(Vector3.Lerp(cam.transform.position, p + q * Vector3.back * d, 1 - Mathf.Exp(-12 * Time.deltaTime)), q); cam.fieldOfView = 62; MonkeyPlayer.SeeThrough(who.position + Vector3.up * .5f, 1.25f); return;
            }
            MonkeyPlayer.SeeThrough(Vector3.zero, 0); if (views == null || views.Length == 0) return; t += Time.deltaTime / 16; int i = (int)t % views.Length; float f = t % 1; var v = views[i]; cam.transform.SetPositionAndRotation(v.position + v.right * (f - .5f) * 3.2f + v.forward * (f - .5f) * 1.6f, v.rotation * Quaternion.Euler(Mathf.Sin(t * 5) * .5f, (f - .5f) * 5, 0)); cam.fieldOfView = 55;
        }
    }
}

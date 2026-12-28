using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    /// <summary>
    /// A telescope for hunters. Mouse turns it, scroll zooms. Watching one monkey for a few seconds tells whether it is wild, but the lens glints, and a watched player feels it.
    /// </summary>
    public class Telescope : MonoBehaviour, IInteractable
    {
        public int id; public Transform tube; public float lensDistance = .8f, yawLimit = 180, minPitch = -35, maxPitch = 40, minFov = 5, maxFov = 26; float yaw, pitch, fov; Renderer glint; static readonly Dictionary<int, Telescope> all = new(); public bool InUse { get; private set; } public float Zoom => 60 / fov; public float Yaw => yaw; public float Pitch => pitch;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => all.Clear(); void OnEnable() => all[id] = this; void OnDisable() { if (all.TryGetValue(id, out var t) && t == this) all.Remove(id); }
        HunterAvatar User() { foreach (var h in HunterAvatar.All) if (h && h.Looking.id == id) return h; return null; }
        public string Prompt { get { var u = User(); return u && !u.FirstPerson ? null : "Look through the telescope"; } } public void Interact(HunterAvatar who) { }
        void Awake() { fov = maxFov * .7f; pitch = -4; }
        public void Use() => InUse = true; public void Release() => InUse = false;
        public void Drive(Vector2 look, float zoom) { fov = Mathf.Clamp(fov * (1 - Mathf.Clamp(zoom, -1, 1) * .14f), minFov, maxFov); float k = fov / 60; yaw = Mathf.Clamp(yaw + look.x * k, -yawLimit, yawLimit); if (yawLimit >= 180) yaw = Mathf.Repeat(yaw + 180, 360) - 180; pitch = Mathf.Clamp(pitch - look.y * k, -maxPitch, -minPitch); }
        void LateUpdate()
        {
            var u = InUse ? null : User(); if (u) { yaw = u.Looking.yaw; pitch = u.Looking.pitch; } tube.localRotation = Quaternion.Slerp(tube.localRotation, Quaternion.Euler(pitch, yaw, 0), 1 - Mathf.Exp(-14 * Time.deltaTime));
            var cam = Camera.main; float shine = 0; Vector3 lens = tube.position + tube.forward * lensDistance, to = default; if (u && cam) { to = cam.transform.position - lens; shine = Mathf.InverseLerp(14, 2, Vector3.Angle(tube.forward, to)); }       // moonlight on the glass, seen by whoever it points at
            if (shine <= 0) { if (glint) glint.enabled = false; return; } if (!glint) { var g = GameObject.CreatePrimitive(PrimitiveType.Quad); Destroy(g.GetComponent<Collider>()); g.name = "Glint"; g.transform.SetParent(transform, false); glint = g.GetComponent<Renderer>(); glint.sharedMaterial = GameConfig.Get.fxSpark; glint.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; }
            glint.enabled = true; glint.transform.SetPositionAndRotation(lens + to.normalized * .15f, Quaternion.LookRotation(-to) * Quaternion.Euler(0, 0, Time.time * 25)); glint.transform.localScale = Vector3.one * ((.25f + to.magnitude * .035f) * shine * (.8f + .2f * Mathf.Sin(Time.time * 9)));
        }
        public void Look(Camera cam) { cam.transform.SetPositionAndRotation(tube.position + tube.rotation * Vector3.forward * lensDistance, tube.rotation); cam.fieldOfView = fov; cam.nearClipPlane = .1f; }
    }
}

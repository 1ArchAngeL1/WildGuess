using Unity.Netcode;
using UnityEngine;

namespace WildGuess
{
    /// <summary>A ball anyone can kick by walking into it. The server rolls it; the others follow.</summary>
    public class BeachBall : NetworkBehaviour
    {
        Rigidbody body; float wait, drip; bool wet; public override void OnNetworkSpawn() { body = GetComponent<Rigidbody>(); body.isKinematic = !IsServer; }
        void FixedUpdate()
        {
            if (!IsServer || !IsSpawned) return; wait -= Time.fixedDeltaTime; foreach (var m in MonkeyAvatar.All) if (m) Kick(m.transform.position + Vector3.up * .35f, m.Seen, .62f); foreach (var h in HunterAvatar.All) if (h) Kick(h.transform.position + Vector3.up * .4f, h.Velocity, .75f);
            var p = transform.position; float deep = WorldShape.Depth(p) > 0 ? WorldShape.Surface(p) + .12f - p.y : 0; if (deep > 0) { body.AddForce(Vector3.up * Mathf.Min(deep * 60, 26), ForceMode.Acceleration); body.linearVelocity *= .985f; body.angularVelocity *= .97f; var a = new Vector2(p.x, p.z); float h = WorldShape.Swell(a); body.AddForce(new Vector3(h - WorldShape.Swell(a + Vector2.right), 0, h - WorldShape.Swell(a + Vector2.up)) * 9.8f, ForceMode.Acceleration); float c = WorldShape.Coast(new Vector2(p.x, p.z)); if (c > 1.5f) body.AddForce(-new Vector3(p.x, 0, p.z).normalized * 2.2f, ForceMode.Acceleration); }       // the swell brings it back
        }
        void Update()
        {
            if (!IsSpawned) return; var p = transform.position; bool now = p.y < WorldShape.WaterLevel + .35f && WorldShape.Depth(p) > 0 && p.y < WorldShape.Surface(p) + .22f; if (now && !wet) Fx.Splash(new Vector3(p.x, WorldShape.Surface(p), p.z), .5f); wet = now; if (now && (drip -= Time.deltaTime) < 0) { drip = .12f; WaterRipples.Stamp(p, .22f, .010f); }
        }
        void Kick(Vector3 at, Vector3 v, float reach) { var d = transform.position - at; if (d.magnitude > reach || v.magnitude < .4f) return; d.y = 0; var push = d.normalized * Mathf.Max(1.5f, v.magnitude * 1.25f); var now = body.linearVelocity; if (Vector3.Dot(now, d.normalized) > push.magnitude * .9f) return; body.linearVelocity = push + Vector3.up * (1.2f + v.magnitude * .55f); if (wait < 0) { wait = .25f; BumpRpc(Mathf.Clamp01(v.magnitude / 6)); } }
        [Rpc(SendTo.ClientsAndHost)] void BumpRpc(float loud) => Sfx.Play(GameConfig.Get.bump, transform.position, .3f + loud * .6f, 30, .12f);
    }
}

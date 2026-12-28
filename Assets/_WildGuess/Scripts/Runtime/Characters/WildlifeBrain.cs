using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.AI;

namespace WildGuess
{
    /// <summary>Deer, boar and rabbits: graze, wander, bolt from noise.</summary>
    [RequireComponent(typeof(NavMeshAgent), typeof(Huntable))]
    public class WildlifeBrain : NetworkBehaviour
    {
        public float walk = 1.2f, run = 6, fear = 1; NavMeshAgent nav; Huntable hunt; float timer, scared;

        public override void OnNetworkSpawn() { nav = GetComponent<NavMeshAgent>(); hunt = GetComponent<Huntable>(); nav.enabled = IsServer; if (IsServer) { Noise.Heard += Hear; timer = Random.Range(0f, 8f); } }
        public override void OnNetworkDespawn() => Noise.Heard -= Hear;
        void Hear(Vector3 p, float r) { if (hunt.IsDown || !nav.isOnNavMesh) return; float d = Vector3.Distance(p, transform.position); if (d > r * fear) return; scared = 5; Go(transform.position + (transform.position - p).normalized * 18 + Random.insideUnitSphere * 6, run); }

        void Update()
        {
            if (!IsServer || !nav || !nav.isOnNavMesh) return; if (hunt.IsDown) { nav.isStopped = true; return; } timer -= Time.deltaTime; scared -= Time.deltaTime; if (hunt.Wounded) nav.speed = Mathf.Min(nav.speed, run * .7f);
            if (scared < -1 && fear > .5f) { var h = HunterAvatar.Nearest(transform.position); if (h && Vector3.Distance(h.transform.position, transform.position) < 5.5f * fear) { scared = 3; Hear(h.transform.position, 20); } }
            if (scared < 0 && timer < 0) { timer = Random.Range(5f, 16f); var r = Random.insideUnitCircle * 14; Go(transform.position + new Vector3(r.x, 0, r.y), walk); }
        }
        void Go(Vector3 p, float speed) { p = WorldShape.KeepInside(p * .97f); if (NavMesh.SamplePosition(WorldShape.Ground(p.x, p.z), out var hit, 6, NavMesh.AllAreas)) { nav.speed = speed; nav.SetDestination(hit.position); } }
    }
}

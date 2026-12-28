using Unity.Netcode;
using UnityEngine;

namespace WildGuess
{
    /// <summary>Gives a deer, boar or rabbit its own colours when it appears.</summary>
    public class CoatPicker : NetworkBehaviour
    {
        public override void OnNetworkSpawn() { int k = Coat.Pick((int)(NetworkObjectId % 100000), .8f); if (k < 0) return; var p = Coat.Fur(k); foreach (var r in GetComponentsInChildren<Renderer>()) if (r.name != "Eyes") r.sharedMaterial = Coat.Material(r.sharedMaterial, p); }
    }
}

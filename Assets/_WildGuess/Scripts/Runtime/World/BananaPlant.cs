using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    /// <summary>Monkeys pick bananas to throw here. A picked bunch grows back after a while.</summary>
    public class BananaPlant : MonoBehaviour, IMonkeyUse
    {
        public int id; public Transform bunch; float size = 1; static readonly Dictionary<int, BananaPlant> all = new(); public static BananaPlant Get(int id) => all.TryGetValue(id, out var p) ? p : null; public static IEnumerable<BananaPlant> All => all.Values;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => all.Clear();
        void OnEnable() => all[id] = this; void OnDisable() { if (Get(id) == this) all.Remove(id); } bool Ripe => !IslandState.Instance || IslandState.Instance.HasBunch(id);
        public string PromptFor(MonkeyAvatar who) => Ripe && IslandState.Instance && who.Bananas < GameConfig.Get.bananasCarried ? "Pick bananas" : null; public void Use(MonkeyAvatar who) { IslandState.Instance.PickRpc((byte)id, who.NetworkObject); Sfx.Play(GameConfig.Get.rustle, transform.position + Vector3.up, .6f, 20, .1f); }
        void Update() { float to = Ripe ? 1 : 0; if (size == to) return; size = Mathf.MoveTowards(size, to, Time.deltaTime * (to > 0 ? .5f : 6)); bunch.localScale = Vector3.one * Mathf.Max(.001f, size); }
    }
}

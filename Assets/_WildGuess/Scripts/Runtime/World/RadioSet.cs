using UnityEngine;

namespace WildGuess
{
    /// <summary>An old radio with an island tune. It covers footsteps nearby, for better or worse.</summary>
    public class RadioSet : MonoBehaviour, IInteractable, IMonkeyUse
    {
        AudioSource a; bool On => IslandState.Instance && IslandState.Instance.Radio; float pop;
        void Awake() { a = gameObject.AddComponent<AudioSource>(); a.clip = GameConfig.Get.radio; a.loop = true; a.playOnAwake = false; a.spatialBlend = 1; a.rolloffMode = AudioRolloffMode.Linear; a.minDistance = 1.5f; a.maxDistance = 26; a.volume = .7f; a.dopplerLevel = 0; }
        public string Prompt => !IslandState.Instance ? null : On ? "Turn the radio off" : "Turn the radio on"; public void Interact(HunterAvatar who) => IslandState.Instance.RadioRpc(); public string PromptFor(MonkeyAvatar who) => Prompt; public void Use(MonkeyAvatar who) => IslandState.Instance.RadioRpc();
        void Update() { a.volume = .7f * Settings.Effects; if (On == a.isPlaying) { if (On) { pop = Mathf.Abs(Mathf.Sin(Time.time * Mathf.PI * 112 / 60)); transform.GetChild(0).localScale = new Vector3(1 + pop * .02f, 1 - pop * .035f, 1 + pop * .02f); } return; } Sfx.Play(GameConfig.Get.click, transform.position, .7f, 12); if (On) a.Play(); else a.Stop(); }
    }
}

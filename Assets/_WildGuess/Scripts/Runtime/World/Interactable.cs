namespace WildGuess
{
    /// <summary>Something the hunter can use with the interact key.</summary>
    public interface IInteractable { string Prompt { get; } void Interact(HunterAvatar who); }
    /// <summary>Something a monkey can use with the same key. No prompt means there is nothing to do here now.</summary>
    public interface IMonkeyUse { string PromptFor(MonkeyAvatar who); void Use(MonkeyAvatar who); }
}

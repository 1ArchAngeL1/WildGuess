namespace WildGuess
{
    /// <summary>What a monkey can act out. Wild ones do all of it too, so none of it proves anything.</summary>
    public enum Emote : byte { None, Laugh, Dance, Wave, Chest, Flip, Eat, Throw, Alert, Poop }

    /// <summary>What can be thrown at a hunter.</summary>
    public enum Mess : byte { None, Banana, Dung }

    public static class Emotes
    {
        public static readonly string[] Titles = { "Laugh", "Dance", "Wave", "Beat your chest", "Somersault" };
        public static float Length(Emote e) => e switch { Emote.Laugh => 2.2f, Emote.Dance => 7, Emote.Wave => 2.1f, Emote.Chest => 1.7f, Emote.Flip => .9f, Emote.Eat => 2.4f, Emote.Throw => .5f, Emote.Alert => 1, Emote.Poop => 1.7f, _ => 0 };
    }
}

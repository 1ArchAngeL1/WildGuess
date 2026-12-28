using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using Unity.Netcode;
using Unity.Services.Authentication;
using Unity.Services.Core;
using Unity.Services.Lobbies;
using Unity.Services.Multiplayer;
using UnityEngine;
using Random = UnityEngine.Random;

namespace WildGuess
{
    /// <summary>
    /// Playing over the internet. "Find a game" sends the player to a public game with room, or opens a new one when there is none.
    /// "Host a game" opens a private one that only people with its code can enter.
    /// One player's computer runs each match and Unity's relay carries the traffic, so nobody has to open a port, and nobody sees anybody's address.
    /// </summary>
    public class Matchmaker : MonoBehaviour
    {
        const string Kind = "hunt", VersionKey = "version", OpenKey = "open"; public static Matchmaker Instance { get; private set; }
        ISession session; CancellationTokenSource search; bool leaving, listedOpen, saving, looking, friends; float entered, nextLook, nextSave; static bool quitting;
        /// <summary>Looking for a game, or on the way into or out of one.</summary>
        public bool Busy => search != null || leaving || looking; public bool Searching => search != null && !friends; public bool Entering => search != null; public bool InGame => session != null;
        /// <summary>What friends type to get into this private game. Empty in a public one.</summary>
        public string Code => session != null && friends ? session.Code ?? "" : "";
        static NetworkManager Net => NetworkManager.Singleton; static void Say(string s) { if (NetBoot.Instance) NetBoot.Instance.Status = s; }

        void Awake() { Instance = this; quitting = false; Application.wantsToQuit += MayQuit; }
        void OnDestroy() { Application.wantsToQuit -= MayQuit; search?.Cancel(); if (Instance == this) Instance = null; }

        // ------------------------------------------------------------ finding a game
        public async void Find(string because = "")
        {
            if (!Ready()) return; friends = false;
            var mine = search = new CancellationTokenSource(); Say(because + "Looking for a game…");
            try
            {
                await SignIn(); mine.Token.ThrowIfCancellationRequested();
                for (int attempt = 0; ; attempt++)
                    try { Prepare(true); Enter(await MultiplayerService.Instance.MatchmakeSessionAsync(new QuickJoinOptions { Filters = Joinable(), CreateSession = true, Timeout = TimeSpan.FromSeconds(Random.Range(2.5f, 6f)) }, Options(), mine.Token)); break; }      // the uneven wait keeps two people from opening a game each at the same moment
                    catch (SessionException e) when (attempt < 2 && !mine.IsCancellationRequested) { Debug.LogWarning("Matchmaking attempt failed: " + e.Error + ", " + e.Message); await Quiet(); if (e.Error == SessionError.SessionConflict) await Forget(); await Task.Delay(1500 * (attempt + 1), mine.Token); }     // usually a game that closed a moment ago
                if (mine.IsCancellationRequested) await Out(); else Say("");
            }
            catch (OperationCanceledException) { await Quiet(); Say(""); }
            catch (Exception e) { Debug.LogWarning("Matchmaking failed: " + e); await Quiet(); Say(Explain(e)); }
            finally { if (search == mine) search = null; mine.Dispose(); }
        }

        bool Ready()
        {
            if (Busy || InGame || !Net || Net.IsListening) return false;
            if (string.IsNullOrEmpty(Application.cloudProjectId)) { Say("Playing online is not switched on in this copy yet. You can still practise."); return false; }
            if (Application.internetReachability == NetworkReachability.NotReachable) { Say("You are offline. Connect to the internet to play with others, or practise alone."); return false; }
            return true;
        }

        // ------------------------------------------------------------ private games with a code
        public void Host() => Friends("Opening your game…", async t => await MultiplayerService.Instance.CreateSessionAsync(PrivateOptions(), t));
        public void Join(string code)
        {
            code = Tidy(code); if (code == "") { Say("Type the code your friend sees after hosting a game."); return; }
            Friends("Joining…", async t => { Task<ISession> In() => MultiplayerService.Instance.JoinSessionByCodeAsync(code, new JoinSessionOptions { Type = Kind }, t); try { return await In(); } catch (SessionException e) when (e.Error == SessionError.SessionConflict) { await Forget(); return await In(); } });
        }
        /// <summary>After a crash the servers still count this player as inside the old game and refuse them. Gives that place up, so they can come back.</summary>
        static async Task Forget() { foreach (string id in await MultiplayerService.Instance.GetJoinedSessionIdsAsync()) await LobbyService.Instance.RemovePlayerAsync(id, AuthenticationService.Instance.PlayerId); }
        /// <summary>A code as the servers know it, however it was typed or pasted.</summary>
        public static string Tidy(string code) { var b = new System.Text.StringBuilder(); foreach (char c in code ?? "") if (char.IsLetterOrDigit(c)) b.Append(char.ToUpperInvariant(c)); return b.ToString(); }

        async void Friends(string doing, Func<CancellationToken, Task<ISession>> enter)
        {
            if (!Ready()) return; friends = true;
            var mine = search = new CancellationTokenSource(); Say(doing);
            try
            {
                await SignIn(); mine.Token.ThrowIfCancellationRequested(); Prepare(false); Enter(await enter(mine.Token));
                string theirs = session.Properties.TryGetValue(VersionKey, out var v) ? v.Value : Application.version;
                if (mine.IsCancellationRequested) await Out(); else if (theirs != Application.version) { await Out(); Say($"That game runs version {theirs} and you have {Application.version}. You both need the same one."); } else Say("");
            }
            catch (OperationCanceledException) { await Quiet(); Say(""); }
            catch (Exception e) { Debug.LogWarning("Private game failed: " + e); await Quiet(); Say(Explain(e)); }
            finally { if (search == mine) search = null; mine.Dispose(); }
        }

        static async Task SignIn()
        {
            if (UnityServices.State != ServicesInitializationState.Initialized)
            {
                var o = new InitializationOptions(); var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, "-profile"); if (i >= 0 && i + 1 < a.Length) o.SetProfile(a[i + 1]);       // lets one computer run several copies as different players
                await UnityServices.InitializeAsync(o);
            }
            if (!AuthenticationService.Instance.IsSignedIn) await AuthenticationService.Instance.SignInAnonymouslyAsync();
        }

        static void Prepare(bool open) { MatchManager.Practice = Practice.None; MatchManager.Public = open; }
        static List<FilterOption> Joinable() => new() { new FilterOption(FilterField.AvailableSlots, "0", FilterOperation.Greater), new FilterOption(FilterField.StringIndex1, Application.version, FilterOperation.Equal), new FilterOption(FilterField.StringIndex2, "yes", FilterOperation.Equal) };
        static SessionProperty Open(bool yes) => new(yes ? "yes" : "no", VisibilityPropertyOptions.Public, PropertyIndex.String2);
        static SessionOptions Options() => new SessionOptions { Type = Kind, Name = "Public hunt", MaxPlayers = GameConfig.Get.maxPlayers, SessionProperties = new Dictionary<string, SessionProperty> { [VersionKey] = new(Application.version, VisibilityPropertyOptions.Public, PropertyIndex.String1), [OpenKey] = Open(true) } }.WithRelayNetwork();
        // Private, so no search ever lists it. Unity makes up the code.
        static SessionOptions PrivateOptions() => new SessionOptions { Type = Kind, Name = "Private hunt", IsPrivate = true, MaxPlayers = GameConfig.Get.maxPlayers, SessionProperties = new Dictionary<string, SessionProperty> { [VersionKey] = new(Application.version, VisibilityPropertyOptions.Public, PropertyIndex.String1) } }.WithRelayNetwork();
        void Enter(ISession s) { session = s; listedOpen = true; entered = Time.unscaledTime; nextLook = entered + Random.Range(10f, 16f); }

        // ------------------------------------------------------------ while in a game
        void Update()
        {
            if (session == null || leaving || looking || search != null) return; float now = Time.unscaledTime; if (now < entered + 1) return;
            if (!Net || !Net.IsListening) { Lost(); return; }
            if (friends || !session.IsHost) return; var m = MatchManager.Instance; if (!m || !m.IsSpawned) return;
            if (m.Joinable != listedOpen && !saving && now > nextSave) List(m.Joinable);                                                    // nobody is sent into a hunt that is already on
            if (now > nextLook && PlayerSession.All.Count < 2) { nextLook = now + Random.Range(10f, 16f); LookAround(); }
        }

        async void List(bool open)
        {
            saving = true; nextSave = Time.unscaledTime + 2; var s = session;
            try { var h = s.AsHost(); h.SetProperty(OpenKey, Open(open)); h.IsLocked = !open; await h.SavePropertiesAsync(); listedOpen = open; }
            catch (Exception e) { Debug.LogWarning("Could not update the public listing: " + e.Message); nextSave = Time.unscaledTime + 6; }
            finally { saving = false; }
        }

        // Two people alone in a game each would never meet. The one with the newer game moves over to the other.
        async void LookAround()
        {
            looking = true; var s = session; string to = null;
            try
            {
                var found = await MultiplayerService.Instance.QuerySessionsAsync(new QuerySessionsOptions { Count = 40, FilterOptions = Joinable() }); ISessionInfo own = null; foreach (var i in found.Sessions) if (i.Id == s.Id) own = i;
                foreach (var i in found.Sessions) if (i.Id != s.Id && (i.MaxPlayers - i.AvailableSlots > 1 || own != null && (i.Created < own.Created || i.Created == own.Created && string.CompareOrdinal(i.Id, own.Id) < 0))) { to = i.Id; break; }
                if (to == null || session != s || leaving || PlayerSession.All.Count > 1) { to = null; return; }        // left, or no longer alone, while the servers were answering
                await Out(); Say("Found other players. Joining them…"); Prepare(true); Enter(await MultiplayerService.Instance.JoinSessionByIdAsync(to, new JoinSessionOptions { Type = Kind })); Say(""); to = null;
            }
            catch (Exception e) { Debug.LogWarning("Looking for other public games failed: " + e.Message); if (session == null) await Quiet(); }
            finally { looking = false; if (this && to != null && session == null && !quitting) Find(); }
        }

        async void Lost() { bool host = session.IsHost; await Out(); if (!this || quitting) return; if (host) Say("Your connection dropped, so the game closed."); else if (friends) Say("The game has closed: the host left, or your connection dropped."); else Find("The host left. "); }

        // ------------------------------------------------------------ leaving
        public async void Stop() { if (search != null) search.Cancel(); if (session != null) await Out(); Say(""); }

        async Task Out()
        {
            if (leaving) return; leaving = true; var s = session; session = null;
            try { if (s != null) { if (s.IsHost) await s.AsHost().DeleteAsync(); else if (s.IsMember) await s.LeaveAsync(); } } catch (Exception e) { Debug.LogWarning("Leaving the game: " + e.Message); }
            try { await Quiet(); } finally { leaving = false; }
        }

        /// <summary>Waits until the network has stopped, so the next game can start it again.</summary>
        static async Task Quiet() { if (Net && Net.IsListening && !Net.ShutdownInProgress) Net.Shutdown(); while (Net && (Net.IsListening || Net.ShutdownInProgress)) await Task.Yield(); }

        // a host who quits closes the listing first, so the servers stop sending people there
        bool MayQuit() { if (session == null || quitting) return true; quitting = true; Close(); return false; }
        async void Close() { try { await Task.WhenAny(Out(), Task.Delay(2500)); } finally { Application.Quit(); } }

        static string Explain(Exception e) => e switch
        {
            SessionException { Error: SessionError.RateLimitExceeded } => "Too many tries in a row. Wait a few seconds and try again.",
            SessionException { Error: SessionError.SessionNotFound or SessionError.SessionDeleted } => "There is no game with that code. Check it, or ask your friend which code they see now.",
            SessionException { Error: SessionError.NetworkSetupFailed or SessionError.NetworkManagerStartFailed } => "Could not connect to that game. Check that you both have the same version, and try again.",
            SessionException { Error: SessionError.Unknown } when e.Message.Contains("code") => "That is not a game code. One looks like P8KRT6.",       // the servers name these two only in words
            SessionException { Error: SessionError.Unknown } when e.Message.Contains("full") => "That game is full.",
            AuthenticationException or RequestFailedException => "Could not reach the game servers. Check your internet connection and try again.",
            _ => "Could not get you into a game. Try again in a moment."
        };
    }
}

using System.Net;
using Unity.Netcode;
using Unity.Netcode.Transports.UTP;
using UnityEngine;

namespace WildGuess
{
    /// <summary>Starts and stops hosting or joining.</summary>
    public class NetBoot : MonoBehaviour
    {
        public const ushort Port = 7777; public static NetBoot Instance { get; private set; } public string Status { get; set; } = ""; NetworkManager net; bool leaving, joined, hostPublic; int autoStart; Matchmaker finder;
        void Awake() { Instance = this; Application.runInBackground = true; finder = gameObject.AddComponent<Matchmaker>(); gameObject.AddComponent<Smoothness>(); }

        void Start()
        {
            net = NetworkManager.Singleton; net.ConnectionApprovalCallback = (q, r) => { r.Approved = net.ConnectedClientsIds.Count < GameConfig.Get.maxPlayers; r.CreatePlayerObject = r.Approved; r.Reason = r.Approved ? "" : "That game is full."; }; net.OnServerStarted += () => Instantiate(GameConfig.Get.matchManager).GetComponent<NetworkObject>().Spawn(); net.OnClientDisconnectCallback += id => { if (!net.IsServer && !leaving && !finder.InGame && !finder.Busy) Status = Friendly(net.DisconnectReason, joined); joined = false; }; net.OnClientConnectedCallback += id => { if (!net.IsServer && id == net.LocalClientId) { joined = true; Status = ""; } }; net.OnClientStopped += _ => GameInput.Capture(false);
            T.DisconnectTimeoutMS = 10000;       // a player whose computer dies is gone after ten seconds
            // command line: -find, -friends (hosts a private game with a code), -code <code> (joins one), -practice hunter|monkey, -autostart <players> (a host starts each round by itself once that many are in).
            // -host and -join <address> connect directly, without the servers. They are for testing only: the menu never shows or asks for an address.
            // -public before -host runs the hosted game by the rules of a public one, to test those without the servers.
            var a = System.Environment.GetCommandLineArgs(); for (int i = 0; i < a.Length; i++) { if (a[i] == "-autostart" && i + 1 < a.Length) int.TryParse(a[i + 1], out autoStart); else if (a[i] == "-public") hostPublic = true; else if (a[i] == "-find") finder.Find(); else if (a[i] == "-friends") finder.Host(); else if (a[i] == "-code") finder.Join(i + 1 < a.Length ? a[i + 1] : ""); else if (a[i] == "-host") Host(); else if (a[i] == "-join") Join(i + 1 < a.Length ? a[i + 1] : "127.0.0.1"); else if (a[i] == "-practice") Practise(i + 1 < a.Length && a[i + 1] == "monkey" ? Practice.AsMonkey : Practice.AsHunter); }
        }

        void Update()
        {
            if (autoStart <= 0 || !net || !net.IsServer) return; var m = MatchManager.Instance; int named = 0; foreach (var p in PlayerSession.All) if (p && p.Title != "") named++;
            if (m && m.IsSpawned && m.Phase == Phase.Lobby && named >= autoStart) m.StartRound();
        }

        // Reasons this game sends are plain sentences; the engine's own start with a bracket and mean nothing to a player.
        static string Friendly(string reason, bool wasIn) => !string.IsNullOrEmpty(reason) && reason[0] != '[' ? reason : wasIn ? "The host left the game." : "Could not reach that game. Check the address, and that the host has started it.";

        UnityTransport T => (UnityTransport)net.NetworkConfig.NetworkTransport;
        public void Host() { if (finder.Busy) return; leaving = false; MatchManager.Practice = Practice.None; MatchManager.Public = hostPublic; T.SetConnectionData("127.0.0.1", Port, "0.0.0.0"); Status = net.StartHost() ? "" : "Could not start. Is another game already hosting on this computer?"; }
        public void Practise(Practice p) { if (finder.Busy) return; leaving = false; MatchManager.Practice = p; MatchManager.Public = false; T.SetConnectionData("127.0.0.1", Spare(), "127.0.0.1"); Status = net.StartHost() ? "" : "Could not start the practice round."; }
        /// <summary>Nobody joins a practice round, so any free port will do, and a second copy of the game can practise too.</summary>
        static ushort Spare() { using var s = new System.Net.Sockets.UdpClient(new IPEndPoint(IPAddress.Loopback, 0)); return (ushort)((IPEndPoint)s.Client.LocalEndPoint).Port; }
        public void Join(string address) { if (finder.Busy) return; leaving = joined = false; MatchManager.Practice = Practice.None; MatchManager.Public = false; address = address.Trim(); if (address == "") address = "127.0.0.1"; if (!IPAddress.TryParse(address, out _)) { Status = "Enter the host's address as numbers, like 192.168.1.20."; return; } T.SetConnectionData(address, Port); T.MaxConnectAttempts = 8; T.ConnectTimeoutMS = 1000; Status = net.StartClient() ? "Joining…" : "Could not start joining."; }
        public void Leave() { leaving = true; Status = ""; if (finder.InGame || finder.Entering) finder.Stop(); else net.Shutdown(); }
        public bool Online => net && (net.IsServer || net.IsConnectedClient);
    }
}

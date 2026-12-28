using UnityEngine;
using UnityEngine.InputSystem;

namespace WildGuess
{
    /// <summary>Keyboard + mouse and gamepad bindings, defined once.</summary>
    public static class GameInput
    {
        public static readonly InputAction Move, Look, Jump, Run, Drop, Interact, Fire, Aim, Reload, Swap, Zoom, Menu, Slot1, Slot2, Slot3, Torch, Whistle, Treat, Tracker; /// <summary>Laugh, dance, wave, beat the chest, somersault.</summary>
        public static readonly InputAction[] Emotes = new InputAction[5]; static readonly InputActionMap map = new("WildGuess");

        static GameInput()
        {
            Move = map.AddAction("Move", InputActionType.Value); Move.AddCompositeBinding("2DVector").With("Up", "<Keyboard>/w").With("Down", "<Keyboard>/s").With("Left", "<Keyboard>/a").With("Right", "<Keyboard>/d"); Move.AddCompositeBinding("2DVector").With("Up", "<Keyboard>/upArrow").With("Down", "<Keyboard>/downArrow").With("Left", "<Keyboard>/leftArrow").With("Right", "<Keyboard>/rightArrow"); Move.AddBinding("<Gamepad>/leftStick");
            Look = map.AddAction("Look", InputActionType.Value); Look.AddBinding("<Mouse>/delta").WithProcessor("scaleVector2(x=0.085,y=0.085)"); Look.AddBinding("<Gamepad>/rightStick").WithProcessor("scaleVector2(x=2.6,y=1.8)");
            Jump = B("Jump", "<Keyboard>/space", "<Gamepad>/buttonSouth"); Run = B("Run", "<Keyboard>/leftShift", "<Gamepad>/leftStickPress"); Drop = B("Drop", "<Keyboard>/leftCtrl", "<Keyboard>/c", "<Gamepad>/buttonEast"); Interact = B("Interact", "<Keyboard>/e", "<Gamepad>/buttonWest"); Torch = B("Torch", "<Keyboard>/f", "<Gamepad>/rightStickPress"); Fire = B("Fire", "<Mouse>/leftButton", "<Gamepad>/rightTrigger"); Aim = B("Aim", "<Mouse>/rightButton", "<Gamepad>/leftTrigger"); Reload = B("Reload", "<Keyboard>/r", "<Gamepad>/dpad/up"); Swap = B("Swap", "<Keyboard>/q", "<Gamepad>/buttonNorth"); Menu = B("Menu", "<Keyboard>/escape", "<Gamepad>/start"); Slot1 = B("Slot1", "<Keyboard>/1"); Slot2 = B("Slot2", "<Keyboard>/2"); Slot3 = B("Slot3", "<Keyboard>/3"); Whistle = B("Whistle", "<Keyboard>/v", "<Gamepad>/dpad/down"); Treat = B("Treat", "<Keyboard>/g", "<Gamepad>/leftShoulder"); Tracker = B("Tracker", "<Keyboard>/t", "<Gamepad>/rightShoulder"); string[] pad = { "up", "right", "down", "left", null }; for (int i = 0; i < 5; i++) Emotes[i] = pad[i] == null ? B("Emote" + i, $"<Keyboard>/{i + 1}", "<Gamepad>/rightShoulder") : B("Emote" + i, $"<Keyboard>/{i + 1}", "<Gamepad>/dpad/" + pad[i]);
            Zoom = map.AddAction("Zoom", InputActionType.Value); Zoom.AddBinding("<Mouse>/scroll/y"); Zoom.AddBinding("<Gamepad>/dpad/y");
        }
        static InputAction B(string n, params string[] paths) { var a = map.AddAction(n, InputActionType.Button); foreach (var p in paths) a.AddBinding(p); return a; }
        [RuntimeInitializeOnLoadMethod] static void On() => map.Enable();

        /// <summary>False while a menu is open, so characters ignore input.</summary>
        public static bool Playing => Simulated ? simulatedPlay : Cursor.lockState == CursorLockMode.Locked;
        /// <summary>For automated tests: play without taking over the mouse pointer.</summary>
        public static bool Simulated { get; set; } static bool simulatedPlay;
        public static void Capture(bool on) { if (Simulated) { simulatedPlay = on; return; } Cursor.lockState = on ? CursorLockMode.Locked : CursorLockMode.None; Cursor.visible = !on; }
    }
}

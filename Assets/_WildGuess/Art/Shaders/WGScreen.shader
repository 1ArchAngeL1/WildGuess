Shader "WildGuess/Screen"
{
    // The glass of a tracker: a radar that always points the way you face. You are the arrow in the middle; the dot on the ring is the target. Turn until the dot is at the top.
    Properties
    {
        [HDR] _Ink ("Ink", Color) = (.35,1,.45,1)
        [HDR] _Dot ("Dot", Color) = (1,.16,.05,1)
        _Angle ("Target, degrees to the right of straight ahead", Float) = 0
        _North ("North, degrees to the right of straight ahead", Float) = 0
        _Ping ("Seconds since the last beep", Float) = 99
        _Signal ("Signal 0 to 3", Float) = 0
        _Age ("Seconds since the reading", Float) = 99
        _Charge ("Battery", Range(0,1)) = 1
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        HLSLINCLUDE
        #include "WGCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
        half4 _Ink, _Dot; float _Angle, _North, _Ping, _Signal, _Age, _Charge;
        CBUFFER_END
        #define WG_DEFORM(ws, v) 
        #define WG_CLIP(i) 
        ENDHLSL
        Pass
        {
            Name "UniversalForward" Tags { "LightMode" = "UniversalForward" } Cull Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex WGVert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "WGPasses.hlsl"
            float Box(float2 p, float2 c, float2 h) { float2 d = abs(p - c) - h; float w = max(fwidth(p.x), fwidth(p.y)); return saturate(.5 - max(d.x, d.y) / w); }
            float Ring(float r, float at, float w) { return saturate(.5 - (abs(r - at) - w) / fwidth(r)); }
            float Line(float2 p, float2 a, float2 b, float w) { float2 d = b - a; float t = saturate(dot(p - a, d) / dot(d, d)), l = length(p - a - d * t); return saturate(.5 - (l - w) / fwidth(p.y)); }
            float2 Way(float deg) { float a = deg * .01745329; return float2(sin(a), cos(a)); }
            half4 Frag(WGVary i) : SV_Target
            {
                float2 p = float2(1 - i.uv.x, i.uv.y) * 2 - 1, q = float2(p.x * .79, p.y - .13) / .735;       // the glass is mapped from behind, and it is taller than wide
                float r = length(q), deg = atan2(q.x, q.y) * 57.29578, w = fwidth(r); half ink = 0, red = 0, has = _Age < 3 && _Signal > .5, locked = has * smoothstep(12, 6, abs(_Angle));
                // the dial, and north turning round it
                ink += Ring(r, 1, .016) * .75 + (Ring(r, .66, .005) + Ring(r, .33, .005)) * .28; float tick = abs(frac((deg - _North) / 30 + .5) - .5) * 30; ink += saturate(.5 - (tick * r * .0160 - .011) / w) * step(.90, r) * step(r, 1) * .55;
                float2 n = q - Way(_North) * .80; ink += (Line(n, float2(-.036, -.052), float2(-.036, .052), .010) + Line(n, float2(.036, -.052), float2(.036, .052), .010) + Line(n, float2(-.036, .052), float2(.036, -.052), .010)) * .55;
                // the way you face: a cone, a line and an arrow, always pointing up
                ink += smoothstep(27, 25, abs(deg)) * step(r, .97) * lerp(.17, .05, r) * (1 + locked * 2.2); ink += saturate(.5 - (abs(q.x) - .008) / fwidth(q.x)) * step(.20, q.y) * step(q.y, .97) * step(.35, frac(q.y * 14)) * .5;
                float2 t = q - float2(0, -.02); float arrow = max(abs(t.x) * 1.9 + t.y - .20, -t.y - .13 + abs(t.x) * .55); ink += saturate(.5 - arrow / fwidth(arrow)) * 1.1; float2 c = q - float2(0, 1.045); float notch = max(abs(c.x) * 1.5 - c.y - .045, c.y - .055); ink += saturate(.5 - notch / fwidth(notch));
                // the dot, a flash with every beep, and an arc along the rim from straight ahead to the dot: the way to turn
                float2 o = Way(_Angle) * .80; float d = length(q - o), beat = saturate(1 - _Ping / .55); red += has * saturate(.5 - (d - (.115 + .035 * beat)) / w) * 1.5; red += has * exp(-d * 9) * (.35 + .5 * beat); red += has * Ring(d, .10 + _Ping * .62, .010) * beat * .9; red += has * Line(q, Way(_Angle) * .24, Way(_Angle) * .68, .006) * .35;
                float along = _Angle < 0 ? -deg : deg; red += has * step(6, abs(_Angle)) * Ring(r, 1.075, .020) * step(0, along) * step(along, abs(_Angle)) * .9; red += locked * Ring(d, .150, .010) * .9;
                float sweep = frac(_Time.y * .40) * 1.02; ink += saturate(1 - abs(r - sweep) * 9) * .10 * step(r, 1);
                if (_Signal < .5) { float x = min(abs(q.x + q.y), abs(q.x - q.y)); red += saturate(.5 - (x - .035) / fwidth(x)) * step(r, .62) * step(.26, r) * step(.35, frac(_Time.y * 1.6)) * .8; }
                for (int k = 0; k < 3; k++) ink += Box(p, float2(-.80 + k * .115, -.86 + k * .035), float2(.040, .045 + k * .035)) * (k < _Signal ? 1 : .18);
                ink += Box(p, float2(.70, -.84), float2(.20, .075)) - Box(p, float2(.70, -.84), float2(.18, .052)); float full = .165 * _Charge; ink += Box(p, float2(.70 - .165 + full, -.84), float2(full, .040)) * (_Charge < .2 ? step(.4, frac(_Time.y * 2)) : 1);
                red = saturate(red); half3 col = half3(.008, .018, .011) + _Ink.rgb * saturate(ink) * (.94 + .06 * sin(i.uv.y * 420)) * (1 - red); col += _Dot.rgb * red + _Ink.rgb * .022; return half4(WGFog(col, i.ws), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode" = "DepthOnly" } ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma vertex WGVert
            #pragma fragment WGDepth
            #include "WGPasses.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode" = "DepthNormals" } ZWrite On
            HLSLPROGRAM
            #pragma vertex WGVert
            #pragma fragment WGDepthNormals
            #include "WGPasses.hlsl"
            ENDHLSL
        }
    }
}

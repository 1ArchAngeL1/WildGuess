Shader "WildGuess/Hardware"
{
    // Guns and gadgets coloured by their vertices: brushed steel that shines through on worn edges, or oiled wood with rings and pores. Worked out from the shape itself, no textures.
    Properties
    {
        [HDR] _Tint ("Tint", Color) = (1,1,1,1)
        _Wood ("Wood instead of metal", Range(0,1)) = 0
        _Metal ("Metal reflection", Range(0,1)) = 1
        _Gloss ("Gloss", Range(0,1)) = .8
        _Wear ("Worn edges", Range(0,1)) = .8
        _Rim ("Rim light", Range(0,2)) = .3
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        HLSLINCLUDE
        #include "WGCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
        half4 _Tint; half _Wood, _Metal, _Gloss, _Wear, _Rim;
        CBUFFER_END
        #define WG_DEFORM(ws, v) 
        #define WG_CLIP(i) 
        ENDHLSL
        Pass
        {
            Name "UniversalForward" Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex WGVert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #include "WGPasses.hlsl"
            // tilts a normal along a height measured in metres
            float3 Dent(float3 n, float3 ws, float h) { float3 px = ddx(ws), py = ddy(ws), a = cross(py, n), b = cross(n, px); float d = dot(px, a); float3 g = (a * ddx(h) + b * ddy(h)) * (d < 0 ? -1 : 1); return normalize(abs(d) * n - g); }
            half4 Frag(WGVary i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i); WGSurface s = (WGSurface)0; float3 n = normalize(i.n), o = i.os; half3 c = i.c.rgb * _Tint.rgb; s.ao = i.c.a; float3 px = ddx(i.ws), py = ddy(i.ws); float size = max(length(px), length(py)), fine = saturate(1.6 - size * 1500);        // small marks fade out before they start to flicker
                float bend = (dot(ddx(i.n), px) + dot(ddy(i.n), py)) / max(dot(px, px) + dot(py, py), 1e-12), patchy = WGNoise(o * 34), smudge = WGNoise(o * 95 + 5);
                if (_Wood > .5)
                {
                    float warp = WGNoise(o * float3(26, 26, 5)) * 1.7 + WGNoise(o * float3(70, 70, 11)) * .45, ring = sin((o.x * .55 + o.y) * 330 + warp * 6.2), pore = smoothstep(.74, .95, WGNoise(o * float3(2300, 2300, 110))) * fine, line_ = WGNoise(o * float3(520, 520, 14));
                    c *= .80 + .26 * smoothstep(-.7, .9, ring) + (line_ - .5) * .30 * fine; c = lerp(c, c * half3(1.14, .95, .80), patchy * .6); c *= 1 - pore * .34; float edge = smoothstep(60, 260, bend) * _Wear; c = lerp(c, c * 1.35 + .012, edge * .5);
                    s.n = Dent(n, i.ws, -pore * .00007 - (1 - smoothstep(-.7, .9, ring)) * .00003 * fine); s.gloss = _Gloss * (.80 + .25 * smudge) * (1 - pore * .5); s.metal = _Metal;
                }
                else
                {
                    float brush = WGNoise(o * float3(1300, 1300, 30)) * .6 + WGNoise(o * float3(420, 420, 60)) * .4, cut = smoothstep(.80, .88, WGNoise(o * float3(260, 900, 45) + o.yzx * 60)) * fine, edge = smoothstep(110, 420, bend + (patchy - .5) * 260 + (brush - .5) * 160) * _Wear;
                    half lum = dot(c, half3(.3, .6, .1)); half3 bare = max(half3(.34, .335, .32), c * 1.25); c *= 1 + (brush - .5) * .16 * fine + (patchy - .5) * .16; c = lerp(c, c * half3(.86, .95, 1.16), smudge * .45 * saturate(1 - lum * 3)); c = lerp(c, bare, saturate(edge * .85 + cut * .28 * _Wear));
                    s.n = Dent(n, i.ws, (brush * .000022 - cut * .00005) * fine); s.gloss = saturate(_Gloss * (.86 + .22 * smudge - .10 * patchy) + edge * .10 - cut * .2); s.metal = _Metal;
                }
                s.albedo = c; s.wrap = .15; s.rim = _Rim; return half4(WGShade(s, i.ws, i.cs), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode" = "ShadowCaster" } ZWrite On ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex WGVert
            #pragma fragment WGDepth
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #define WG_SHADOW_PASS
            #include "WGPasses.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode" = "DepthOnly" } ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex WGVert
            #pragma fragment WGDepth
            #pragma multi_compile_instancing
            #include "WGPasses.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode" = "DepthNormals" } ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex WGVert
            #pragma fragment WGDepthNormals
            #pragma multi_compile_instancing
            #include "WGPasses.hlsl"
            ENDHLSL
        }
    }
}

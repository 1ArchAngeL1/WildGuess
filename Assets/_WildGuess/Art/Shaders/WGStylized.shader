Shader "WildGuess/Stylized"
{
    Properties
    {
        [HDR] _Tint ("Tint", Color) = (1,1,1,1)
        _Gloss ("Gloss", Range(0,1)) = .15
        _Rim ("Rim light", Range(0,2)) = .35
        _Wrap ("Soft light wrap", Range(0,1)) = .25
        _NoiseScale ("Colour noise scale", Float) = 2
        _NoiseAmp ("Colour noise amount", Range(0,1)) = .18
        _Grain ("Vertical grain", Range(0,1)) = 0
        _Emission ("Glow", Float) = 0
        [Toggle] _Unlit ("Unlit", Float) = 0
        _Metal ("Metal reflection", Range(0,1)) = 0
        _Shine ("Eye shine in a flashlight", Float) = 0
        _Bump ("Fine relief, close up", Range(0,2)) = 0
        _BumpScale ("Relief scale, times the colour noise", Float) = 6
        _Litter ("Leaves and pebbles on the ground", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        Cull Back
        HLSLINCLUDE
        #include "WGCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
        half4 _Tint; half _Gloss, _Rim, _Wrap, _NoiseScale, _NoiseAmp, _Grain, _Emission, _Unlit, _Metal, _Shine, _Bump, _BumpScale, _Litter;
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
            half4 Frag(WGVary i, bool front : SV_IsFrontFace) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i); WG_CLIP(i); WGSurface s = (WGSurface)0; s.n = normalize(i.n); s.ao = i.c.a;
                float3 q = i.ws * _NoiseScale; float n1 = WGNoise(q * float3(1, lerp(1, .22, _Grain), 1)), n2 = WGNoise(q * float3(3.7, lerp(3.7, .6, _Grain), 3.7) + 7);
                half v = 1 + (n1 * .65 + n2 * .35 - .5) * 2 * _NoiseAmp; s.albedo = i.c.rgb * _Tint.rgb * v;
                s.albedo = lerp(s.albedo, s.albedo * half3(1.06, .98, .88), saturate(n1 * 1.5 - .5) * _NoiseAmp * 2);
                float away = distance(_WorldSpaceCameraPos, i.ws); half near = saturate(1.35 - away / 15);
                [branch] if (_Bump * near > .01)             // small dents and ridges that a flashlight picks out
                {
                    float3 g = q * _BumpScale * float3(1, lerp(1, .16, _Grain), 1); float c0 = WGNoise(g), c1 = WGNoise(g * 2.7 + 5); float3 d = float3(WGNoise(g + float3(.3, 0, 0)), WGNoise(g + float3(0, .3, 0)), WGNoise(g + float3(0, 0, .3))) - c0; d = d * 3.3; d -= s.n * dot(d, s.n);
                    s.n = normalize(s.n - d * _Bump * near); half dent = c0 * .65 + c1 * .35; s.albedo *= 1 + (dent - .5) * .8 * _Bump * near; s.ao *= lerp(1, .70 + .45 * dent, saturate(_Bump * near));
                }
                [branch] if (_Litter * near > .01)           // fallen leaves, twigs and pebbles
                {
                    for (int k = 0; k < 3; k++)
                    {
                        float2 p = (i.ws.xz + k * 7.31) * (k == 2 ? 3.1 : 5.3 + k * 1.9), id = floor(p); float r0 = WGHash(float3(id, k)), r1 = WGHash(float3(id, k + 9)), r2 = WGHash(float3(id.yx, k + 4)); if (r0 > .46) continue; float2 o = frac(p) - .5 - (float2(r1, r2) - .5) * .42; float a = r1 * 6.283, ca = cos(a), sa = sin(a); o = float2(o.x * ca - o.y * sa, o.x * sa + o.y * ca);
                        bool leaf = k < 2 && r2 < .72; o.y *= leaf ? 2.1 : 1.15; float size = (leaf ? .21 : .10) * (.65 + .6 * r2), dd = length(o) - size * (leaf ? 1 - .5 * saturate(o.x / size) : 1); half m = saturate(-dd / max(fwidth(p.x) * 1.2, .012)) * near * _Litter * step(.6, s.n.y); if (m <= 0) continue;
                        half3 tone = leaf ? lerp(half3(.20, .105, .035), half3(.30, .21, .05), r1) : lerp(half3(.20, .19, .17), half3(.33, .30, .25), r1); tone *= leaf ? .75 + .5 * saturate(1 - abs(o.y) / size * 3) : .8 + .5 * saturate(-dd / size); s.albedo = lerp(s.albedo, tone, m * .85); s.ao *= 1 - .35 * saturate(1 - abs(dd) / (size * .4)) * near;
                    }
                }
                s.wrap = _Wrap; s.gloss = _Gloss; s.rim = _Rim; s.metal = _Metal; s.shine = _Shine; s.emission = s.albedo * _Emission;
                if (_Unlit > .5) return half4(WGFog(s.albedo * (1 + _Emission), i.ws), 1);
                return half4(WGShade(s, i.ws, i.cs), 1);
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

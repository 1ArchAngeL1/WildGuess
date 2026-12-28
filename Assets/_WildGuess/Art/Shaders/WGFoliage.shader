Shader "WildGuess/Foliage"
{
    Properties
    {
        [MainTexture] _Atlas ("Leaf atlas", 2D) = "white" {}
        _Tint ("Tint", Color) = (1,1,1,1)
        _Cutoff ("Cutoff", Range(0,1)) = .45
        _Trans ("Light through leaves", Range(0,2)) = .9
        _Bend ("Wind bend", Float) = .05
        _Flutter ("Wind flutter", Float) = .015
        [Toggle] _WindByUV ("Wind grows with uv.y (grass)", Float) = 0
        _Vary ("Colour variation", Range(0,1)) = .3
    }
    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "RenderPipeline" = "UniversalPipeline" "Queue" = "AlphaTest" }
        Cull Off
        HLSLINCLUDE
        #include "WGCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
        float4 _Atlas_ST; half4 _Tint; half _Cutoff, _Trans, _Bend, _Flutter, _WindByUV, _Vary;
        CBUFFER_END
        TEXTURE2D(_Atlas); SAMPLER(sampler_Atlas);
        #define WG_DEFORM(ws, v) { float3 blow = WGWind(ws, _Bend, _Flutter); if (_WindByUV > .5) blow += WGPushed(ws); ws += blow * lerp(1, saturate(v.uv.y * 2 - 1), _WindByUV); }
        #define WG_CLIP(i) clip(SAMPLE_TEXTURE2D(_Atlas, sampler_Atlas, i.uv).a - _Cutoff); WGSeeThrough(i.ws, i.cs)
        ENDHLSL

        Pass
        {
            Name "UniversalForward" Tags { "LightMode" = "UniversalForward" } AlphaToMask On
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
                UNITY_SETUP_INSTANCE_ID(i); WGSurface s = (WGSurface)0; s.n = normalize(i.n); s.ao = i.c.a;
                half4 t = SAMPLE_TEXTURE2D(_Atlas, sampler_Atlas, i.uv); half cover = saturate((t.a - _Cutoff) / max(fwidth(t.a), 1e-3) + .5); clip(cover - .04); WGSeeThrough(i.ws, i.cs);      // with MSAA, leaf edges cover part of a pixel instead of flickering
                float n = WGNoise(i.ws * .22), n2 = WGNoise(i.ws * 1.7);
                s.albedo = i.c.rgb * _Tint.rgb * lerp(.72, 1.12, t.r); s.albedo *= 1 + (n2 - .5) * _Vary;
                s.albedo = lerp(s.albedo, s.albedo * half3(1.45, 1.10, .55), saturate(n * 1.6 - .7) * _Vary);
                s.n = normalize(s.n + half3(0, .15, 0)); s.wrap = .45; s.trans = _Trans; s.rim = .25; s.gloss = .08;
                return half4(WGShade(s, i.ws, i.cs), cover);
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

Shader "WildGuess/Character"
{
    Properties
    {
        _ColA ("Palette A", Color) = (.42,.20,.07,1)
        _ColB ("Palette B", Color) = (.83,.58,.33,1)
        _ColC ("Palette C", Color) = (.86,.52,.36,1)
        _ColD ("Palette D", Color) = (.07,.03,.02,1)
        _Fur ("Fur detail", Range(0,1)) = .5
        _Gloss ("Gloss", Range(0,1)) = .12
        _Rim ("Rim light", Range(0,2)) = .8
        _Flash ("Hit flash", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        Cull Back
        HLSLINCLUDE
        #include "WGCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
        half4 _ColA, _ColB, _ColC, _ColD; half _Fur, _Gloss, _Rim, _Flash;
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
                half3 m = saturate(i.c.rgb); half d = saturate(1 - m.r - m.g - m.b);
                s.albedo = _ColA.rgb * m.r + _ColB.rgb * m.g + _ColC.rgb * m.b + _ColD.rgb * d;
                half furry = saturate(m.r + m.g + d) * _Fur; float3 q = i.os;
                float a = WGNoise(q * float3(150, 42, 150)), b = WGNoise(q * float3(26, 14, 26));
                s.albedo *= 1 + ((a - .5) * .42 + (b - .5) * .30) * furry; s.n = normalize(s.n + (a - .5) * .30 * furry * half3(1, .4, 1));
                s.wrap = lerp(.30, .45, m.b); s.trans = m.b * .12; s.gloss = _Gloss; s.rim = _Rim * lerp(.35, 1, furry / max(_Fur, .01)); s.emission = _Flash * half3(1, .55, .3);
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

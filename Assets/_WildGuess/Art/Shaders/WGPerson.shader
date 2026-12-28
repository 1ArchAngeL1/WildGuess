Shader "WildGuess/Person"
{
    // People and what they wear: a mask picks from four colours, a relief gives weave, stitches, leather and pores. Painted by ArtSource/wg_tex.py.
    Properties
    {
        _ColA ("Palette A", Color) = (.30,.12,.05,1)
        _ColB ("Palette B", Color) = (.36,.06,.03,1)
        _ColC ("Palette C", Color) = (.62,.42,.16,1)
        _ColD ("Palette D", Color) = (.08,.04,.02,1)
        [NoScaleOffset] _Mask ("Colour mask, shade in alpha", 2D) = "white" {}
        [NoScaleOffset] _Relief ("Relief xy, gloss, tone", 2D) = "gray" {}
        _Bump ("Relief strength", Range(0,2)) = 1
        _Skin ("Colour C is skin", Range(0,1)) = 0
        _Gloss ("Gloss", Range(0,2)) = 1
        _Rim ("Rim light", Range(0,2)) = .45
        _Flash ("Hit flash", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        HLSLINCLUDE
        #include "WGCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
        half4 _ColA, _ColB, _ColC, _ColD; half _Bump, _Skin, _Gloss, _Rim, _Flash;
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
            TEXTURE2D(_Mask); SAMPLER(sampler_Mask); TEXTURE2D(_Relief); SAMPLER(sampler_Relief);
            half4 Frag(WGVary i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i); WGSurface s = (WGSurface)0; half4 k = SAMPLE_TEXTURE2D(_Mask, sampler_Mask, i.uv), r = SAMPLE_TEXTURE2D(_Relief, sampler_Relief, i.uv); half3 m = k.rgb; half d = saturate(1 - m.r - m.g - m.b);
                half3 b; b.xy = (r.rg * 2 - 1) * _Bump; b.z = sqrt(saturate(1 - dot(b.xy, b.xy)));
                float3 n = normalize(i.n), px = ddx(i.ws), py = ddy(i.ws); float2 ux = ddx(i.uv), uy = ddy(i.uv); float3 a = cross(py, n), e = cross(n, px), T = a * ux.x + e * uy.x, B = a * ux.y + e * uy.y; float q = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
                s.n = normalize(T * q * b.x + B * q * b.y + n * b.z); half metal = smoothstep(.72, .80, r.b), skin = m.b * _Skin * (1 - metal);
                s.albedo = (_ColA.rgb * m.r + _ColB.rgb * m.g + _ColC.rgb * m.b + _ColD.rgb * d) * (r.a * 2); s.ao = k.a; s.gloss = saturate(r.b * _Gloss); s.metal = metal * .62;
                s.wrap = lerp(.26, .46, skin); s.trans = skin * .14; s.rim = _Rim * (1 - metal * .6); s.emission = _Flash * half3(1, .55, .3); return half4(WGShade(s, i.ws, i.cs), 1);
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

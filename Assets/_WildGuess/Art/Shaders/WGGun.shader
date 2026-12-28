Shader "WildGuess/Gun"
{
    // Guns with photographed surfaces: colour, bumps, and wear, lit the same way as everything else on the island.
    Properties
    {
        [HDR] _Tint ("Tint", Color) = (1,1,1,1)
        _Color0 ("Colour", 2D) = "white" {}
        [Normal] _Bumps ("Bumps", 2D) = "bump" {}
        _Arm ("Occlusion, roughness, metal", 2D) = "white" {}
        _Bump ("Bump strength", Range(0,2)) = 1
        _Metal ("Metal reflection", Range(0,1)) = 1
        _Gloss ("Gloss", Range(0,1)) = .85
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        HLSLINCLUDE
        #include "WGCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
        half4 _Tint; half _Bump, _Metal, _Gloss;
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
            TEXTURE2D(_Color0); SAMPLER(sampler_Color0); TEXTURE2D(_Bumps); SAMPLER(sampler_Bumps); TEXTURE2D(_Arm); SAMPLER(sampler_Arm);
            half4 Frag(WGVary i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i); WGSurface s = (WGSurface)0; half3 c = SAMPLE_TEXTURE2D(_Color0, sampler_Color0, i.uv).rgb, arm = SAMPLE_TEXTURE2D(_Arm, sampler_Arm, i.uv).rgb; half3 b = UnpackNormalScale(SAMPLE_TEXTURE2D(_Bumps, sampler_Bumps, i.uv), _Bump);
                float3 n = normalize(i.n), px = ddx(i.ws), py = ddy(i.ws); float2 ux = ddx(i.uv), uy = ddy(i.uv); float3 a = cross(py, n), e = cross(n, px), T = a * ux.x + e * uy.x, B = a * ux.y + e * uy.y; float k = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-20));       // the surface's own axes, from the way its texture runs across the screen
                s.n = normalize(T * k * b.x + B * k * b.y + n * b.z); s.albedo = c * _Tint.rgb; s.ao = arm.r; half smooth = 1 - arm.g; s.gloss = saturate(smooth * _Gloss + .12); s.metal = arm.b * _Metal * (.35 + .65 * smooth); s.wrap = .15; s.rim = .28; return half4(WGShade(s, i.ws, i.cs), 1);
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

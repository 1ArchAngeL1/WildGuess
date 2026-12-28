Shader "WildGuess/Glass"
{
    // Panes of the laboratory: nearly clear from the front, bright at the edges, with what is lit nearby caught in them.
    Properties { _Tint ("Tint", Color) = (.55,.85,.80,1) _Clear ("Seen from the front", Range(0,1)) = .10 }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent-10" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" } Blend One OneMinusSrcAlpha ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_fog
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #include "WGCommon.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Tint; half _Clear; CBUFFER_END
            struct O { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; };
            O V(float4 p : POSITION, float3 n : NORMAL) { O o; o.ws = TransformObjectToWorld(p.xyz); o.n = TransformObjectToWorldNormal(n); o.cs = TransformWorldToHClip(o.ws); return o; }
            half4 F(O i) : SV_Target
            {
                half3 v = GetWorldSpaceNormalizeViewDir(i.ws), n = normalize(i.n); n = dot(n, v) < 0 ? -n : n; half fr = pow(1 - saturate(dot(n, v)), 3); half3 up = SampleSH(half3(0, 1, 0)); half a = saturate(_Clear + fr * .55); half3 c = _Tint.rgb * up * (a * 1.6 + fr);
                float smear = WGNoise(i.ws * float3(5, 1.6, 5)) * .6 + WGNoise(i.ws * 23) * .4; a = saturate(a + smoothstep(.55, .8, smear) * .06);
                #if defined(_ADDITIONAL_LIGHTS)
                InputData inputData = (InputData)0; inputData.positionWS = i.ws; inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.cs); uint cnt = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(cnt)
                    Light l = GetAdditionalLight(lightIndex, i.ws, half4(1, 1, 1, 1)); half3 lc = min(l.color * l.distanceAttenuation, 4); c += lc * (pow(saturate(abs(dot(n, normalize(l.direction + v)))), 220) * 1.6 + _Tint.rgb * .018 * (1 + smear));
                LIGHT_LOOP_END
                #endif
                return half4(WGFog(c, i.ws) * saturate(a + .5), a * .5);
            }
            ENDHLSL
        }
    }
}

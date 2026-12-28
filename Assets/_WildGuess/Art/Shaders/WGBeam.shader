Shader "WildGuess/Beam"
{
    // Light shaft of a flashlight or lighthouse: an additive cone, brightest near the lamp and soft at its edges.
    Properties { [HDR] _Tint ("Tint", Color) = (1,.9,.7,1) _Strength ("Strength", Float) = .3 _Dust ("Dust", Range(0,1)) = .5 }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent+20" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" } Blend One One ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "WGCommon.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Tint; half _Strength, _Dust; CBUFFER_END
            struct A { float4 p : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; };
            struct O { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float2 uv : TEXCOORD2; };
            O V(A i) { O o; o.ws = TransformObjectToWorld(i.p.xyz); o.cs = TransformWorldToHClip(o.ws); o.n = TransformObjectToWorldNormal(i.n); o.uv = i.uv; return o; }
            half4 F(O i) : SV_Target
            {
                float3 v = _WorldSpaceCameraPos - i.ws; float d = length(v); v /= d; half edge = pow(saturate(abs(dot(normalize(i.n), v))), 2.2), along = pow(1 - i.uv.y, 2) * smoothstep(0, .02, i.uv.y);
                float eye = LinearEyeDepth(i.cs.z, _ZBufferParams), raw = LinearEyeDepth(SampleSceneDepth(GetNormalizedScreenSpaceUV(i.cs)), _ZBufferParams); half soft = saturate((raw - eye) / 1.2) * saturate((d - .3) / 2.5);
                half dust = lerp(1, .4 + 1.2 * WGNoise(i.ws * .55 + float3(0, -_Time.y * .15, _Time.y * .1)), _Dust); return half4(_Tint.rgb * (_Strength * edge * along * soft * dust * exp(-d * .006)), 1);
            }
            ENDHLSL
        }
    }
}

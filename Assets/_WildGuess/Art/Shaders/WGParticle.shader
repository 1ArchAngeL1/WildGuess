Shader "WildGuess/Particle"
{
    Properties { [MainTexture] _Tex ("Texture", 2D) = "white" {} [HDR] _Tint ("Tint", Color) = (1,1,1,1) _Soft ("Soft edges against the ground, metres", Float) = 0 }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent+10" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" } Blend SrcAlpha OneMinusSrcAlpha ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            TEXTURE2D(_Tex); SAMPLER(sampler_Tex);
            CBUFFER_START(UnityPerMaterial) float4 _Tex_ST; half4 _Tint; half _Soft; CBUFFER_END
            struct A { float4 p : POSITION; half4 c : COLOR; float2 uv : TEXCOORD0; };
            struct O { float4 cs : SV_POSITION; half4 c : COLOR; float2 uv : TEXCOORD0; };
            O V(A i) { O o; o.cs = TransformObjectToHClip(i.p.xyz); o.c = i.c * _Tint; o.uv = i.uv; return o; }
            half4 F(O i) : SV_Target
            {
                half4 c = SAMPLE_TEXTURE2D(_Tex, sampler_Tex, i.uv) * i.c;
                if (_Soft > 0) { float z = LinearEyeDepth(i.cs.z, _ZBufferParams); c.a *= saturate((LinearEyeDepth(SampleSceneDepth(GetNormalizedScreenSpaceUV(i.cs)), _ZBufferParams) - z) / _Soft) * saturate((z - .6) / 3); }
                return c;
            }
            ENDHLSL
        }
    }
}

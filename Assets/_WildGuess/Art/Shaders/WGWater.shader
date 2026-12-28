Shader "WildGuess/Water"
{
    Properties
    {
        _Shallow ("Shallow", Color) = (.20,.62,.58,1)
        _Deep ("Deep", Color) = (.03,.22,.32,1)
        _Foam ("Foam", Color) = (.92,1,.97,1)
        _Clarity ("Clarity, metres", Float) = 1.8
        [Toggle] _Sea ("Sea (uv.x = metres from the shore)", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" } Blend SrcAlpha OneMinusSrcAlpha ZWrite Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_fog
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #include "WGCommon.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Shallow, _Deep, _Foam; half _Clarity, _Sea; CBUFFER_END
            TEXTURE2D(_WGRipple); SAMPLER(sampler_WGRipple); float4 _WGRippleArea;       // rings from whoever is in the water: centre, width in metres, strength
            struct O { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float coast : TEXCOORD1; };
            O V(float4 p : POSITION, float2 uv : TEXCOORD0)
            {
                O o; o.ws = TransformObjectToWorld(p.xyz); o.coast = uv.x; float t = _Time.y; float2 q = o.ws.xz;
                float open = saturate((uv.x - 2) / 26); float swell = (sin(dot(q, float2(.090, .052)) + t * .80) * .17 + sin(dot(q, float2(-.054, .130)) + t * 1.10) * .10) * open + sin(t * .62 + q.x * .03) * .045 * (1 - open);      // deep swell; by the sand it washes in and out
                o.ws.y += swell * _Sea; o.cs = TransformWorldToHClip(o.ws); return o;
            }
            float Ripple(float2 q, float t) { return WGNoise(float3(q * 1.5, t * .55)) * .6 + WGNoise(float3(q * 4.1 + 9, t * .9)) * .25; }
            float Chop(float2 q, float t) { return WGNoise(float3(q * .42 + t * .10, t * .30)) * 1.5; }
            half4 F(O i) : SV_Target
            {
                float2 suv = GetNormalizedScreenSpaceUV(i.cs), p = i.ws.xz; float t = _Time.y, eye = LinearEyeDepth(i.cs.z, _ZBufferParams), raw = LinearEyeDepth(SampleSceneDepth(suv), _ZBufferParams), dep = max(0, raw - eye);
                float3 cam = _WorldSpaceCameraPos; float down = max(0, (cam.y - i.ws.y) * dep / max(eye, .01)); float far = length(i.ws - cam); half3 v = GetWorldSpaceNormalizeViewDir(i.ws);
                float e = .06 + far * .0025, str = .22 / (1 + far * .035); float h0 = Ripple(p, t), hx = Ripple(p + float2(e, 0), t), hz = Ripple(p + float2(0, e), t); float2 g = float2(h0 - hx, h0 - hz) / e * str;
                if (_Sea > .5) { float E = .5, c0 = Chop(p, t); g += float2(c0 - Chop(p + float2(E, 0), t), c0 - Chop(p + float2(0, E), t)) / E * .34 / (1 + far * .008); }
                float crest = 0; if (_WGRippleArea.w > 0) { float2 ruv = (p - _WGRippleArea.xy) / _WGRippleArea.z + .5; if (all(ruv > 0) && all(ruv < 1)) { const float u = 1.0 / 512; float hl = SAMPLE_TEXTURE2D_LOD(_WGRipple, sampler_WGRipple, ruv - float2(u, 0), 0).r, hr = SAMPLE_TEXTURE2D_LOD(_WGRipple, sampler_WGRipple, ruv + float2(u, 0), 0).r, hd = SAMPLE_TEXTURE2D_LOD(_WGRipple, sampler_WGRipple, ruv - float2(0, u), 0).r, hu = SAMPLE_TEXTURE2D_LOD(_WGRipple, sampler_WGRipple, ruv + float2(0, u), 0).r; float2 d = float2(hl - hr, hd - hu) * _WGRippleArea.w; g += d * 9; crest = saturate(length(d) * 9 - .30) * saturate((hl + hr + hd + hu) * 22 + .2); } }
                half3 n = normalize(half3(g.x, 1, g.y)); Light m = GetMainLight(TransformWorldToShadowCoord(i.ws)); half sh = lerp(m.shadowAttenuation, 1, saturate((far - 50) / 15));
                half k = 1 - exp(-dep / _Clarity); half3 up = SampleSH(half3(0, 1, 0)); half4 c = half4(lerp(_Shallow.rgb, _Deep.rgb, k), saturate(.12 + k * 1.15)); half3 lit = up + m.color * (.30 + .42 * sh); c.rgb *= lit;
                half fr = .03 + .97 * pow(1 - saturate(dot(n, v)), 5); float3 R = reflect(-v, n); R.y = abs(R.y); half3 sky = lerp(WGAir(R), up * lerp(1.15, .9, _WGNight), smoothstep(0, .55, R.y)); c.rgb = lerp(c.rgb, sky, fr * .85);
                half3 H = normalize(m.direction + v); half glint = pow(saturate(dot(n, H)), 320) * 5 + pow(saturate(dot(n, H)), 40) * .10; half3 spec = m.color * sh * glint;
                float3 bed = cam + (i.ws - cam) * (raw / max(eye, .01)); float2 cq = bed.xz * 1.35 + float2(t * .16, t * .11); float w1 = WGNoise(float3(cq, t * .34)), w2 = WGNoise(float3(cq * 1.7 + 11, t * .42)); half caustic = pow(saturate(1 - abs(w1 - .5) * 3.2), 5) * saturate(1 - abs(w2 - .5) * 1.8) * exp(-down * .8) * smoothstep(.02, .25, down) * saturate(1.3 - far / 30);       // light the waves gather on the bottom
                #if defined(_ADDITIONAL_LIGHTS)
                InputData inputData = (InputData)0; inputData.positionWS = i.ws; inputData.normalizedScreenSpaceUV = suv; uint cnt = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(cnt)
                    Light l = GetAdditionalLight(lightIndex, i.ws, half4(1, 1, 1, 1)); half3 lc = l.color * (l.distanceAttenuation * l.shadowAttenuation); c.rgb += lerp(_Shallow.rgb, _Deep.rgb, k) * lc * .35; lit += lc * .6; spec += min(lc, 6) * pow(saturate(dot(n, normalize(l.direction + v))), 160) * 2;
                LIGHT_LOOP_END
                #endif
                spec += lit * caustic * (1 - k) * .55 * _Foam.rgb;
                half n1 = WGNoise(float3(p * 5, t * .7)), n2 = WGNoise(float3(p * 1.3, t * .25)); half f = smoothstep(.13, .0, down + (n1 - .5) * .12) * .85;
                if (_Sea > .5)
                {
                    float ph = i.coast * .78 + t * .52 + WGNoise(float3(p * .07, 2)) * 5; half roll = pow(saturate(sin(ph) * .5 + .5), 9) * smoothstep(13, 3, i.coast) * smoothstep(-1.5, .5, i.coast); f = max(f, roll * smoothstep(.25, .62, n1 * .55 + n2 * .6) * .85);   // breakers rolling in
                    f = max(f, smoothstep(.70, .80, WGNoise(float3(p * .21 + t * .12, t * .10))) * smoothstep(.42, .70, n1) * .42 * smoothstep(10, 22, i.coast) * saturate(1.4 - far / 150));                                                                            // white horses further out
                }
                f = max(f, crest * smoothstep(.30, .62, n1) * .8);
                c.rgb = lerp(c.rgb, _Foam.rgb * lit * .72, f); c.a = saturate(max(c.a, f) + fr * .5) * saturate(down * 22); c.rgb += spec;
                return half4(WGFog(c.rgb, i.ws), c.a);
            }
            ENDHLSL
        }
    }
}

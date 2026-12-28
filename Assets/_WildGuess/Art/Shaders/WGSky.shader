Shader "WildGuess/Sky"
{
    Properties
    {
        _Top ("Zenith", Color) = (.16,.42,.78,1)
        _Mid ("Middle", Color) = (.42,.70,.90,1)
        _Hor ("Horizon", Color) = (.98,.86,.66,1)
        _Cloud ("Clouds", Color) = (1,.96,.90,1)
        _Cover ("Cloud cover", Range(0,1)) = .48
    }
    SubShader
    {
        Tags { "Queue" = "Background" "RenderType" = "Background" "PreviewType" = "Skybox" } Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_fog
            #include "WGCommon.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Top, _Mid, _Hor, _Cloud; half _Cover; CBUFFER_END
            struct O { float4 cs : SV_POSITION; float3 d : TEXCOORD0; };
            O V(float4 p : POSITION) { O o; o.cs = TransformObjectToHClip(p.xyz); o.d = p.xyz; return o; }
            float Fbm(float3 p) { float a = .5, s = 0; for (int i = 0; i < 5; i++) { s += a * WGNoise(p); p = p * 2.07 + 3.1; a *= .5; } return s; }
            half4 F(O i) : SV_Target
            {
                float3 d = normalize(i.d); float h = saturate(d.y); float3 L = _MainLightPosition.xyz; float sd = saturate(dot(d, L));
                half3 c = lerp(_Hor.rgb, _Mid.rgb, smoothstep(0, .28, h)); c = lerp(c, _Top.rgb, smoothstep(.18, .85, h));
                c += _MainLightColor.rgb * (pow(sd, 6) * .10 + pow(sd, 64) * .28 + smoothstep(.9991, .9995, sd) * 5 * (1 - _WGNight));
                if (_WGNight > 0)
                {
                    float3 g = d * 95, k0 = floor(g), o = float3(WGHash(k0), WGHash(k0 + 11.3), WGHash(k0 + 27.1)); float r = length(frac(g) - .5 - (o - .5) * .5), b = WGHash(k0 + 41.7);
                    half star = smoothstep(.15, .02, r) * step(.80, b) * (.35 + 5 * pow(saturate(b * 5 - 4), 5)) * (.75 + .25 * sin(_Time.y * (1.5 + o.x * 3) + o.y * 40)); c += star * lerp(half3(.75, .85, 1), half3(1, .86, .70), o.z) * smoothstep(.02, .30, h) * _WGNight;
                    c += half3(.05, .07, .13) * pow(saturate(1 - abs(dot(d, normalize(float3(.5, .45, -.74))))), 5) * WGNoise(d * 7 + 3) * smoothstep(.05, .4, h) * _WGNight;                   // a faint milky way
                    float3 mu = normalize(cross(L, float3(0, 1, 0))), mv = cross(mu, L); float2 mp = float2(dot(d, mu), dot(d, mv)) / .044; float mr = length(mp); half disc = smoothstep(1, .95, mr) * step(0, dot(d, L));
                    half sea = smoothstep(.42, .62, WGNoise(float3(mp * 1.7 + 4, 1)) * .65 + WGNoise(float3(mp * 4.3, 6)) * .35); half3 moon = half3(1.45, 1.42, 1.25) * lerp(1, .62, sea) * (1 - .25 * mr * mr); c = lerp(c, moon, disc * _WGNight); c += half3(.16, .20, .28) * exp(-max(0, mr - 1) * .55) * (1 - disc) * _WGNight;
                }
                float3 q = float3(d.xz / (d.y + .22), 0).xzy * 1.35 + float3(_Time.y * .006, 0, 0); float n = Fbm(q * 1.6), k = Fbm(q * 1.6 + L * .18);
                float cl = smoothstep(1 - _Cover - .05, 1 - _Cover + .22, n) * smoothstep(.02, .22, d.y); half3 cc = _Cloud.rgb * lerp(.72, 1.12, saturate((n - k) * 5 + .55)) + _MainLightColor.rgb * pow(sd, 8) * .25;
                c = lerp(c, cc, cl * .85 * lerp(1, .72, _WGNight)); return half4(lerp(WGAir(d), c, smoothstep(-.005, .13, d.y)), 1);      // melts into the haze over the sea
            }
            ENDHLSL
        }
    }
}

#ifndef WG_COMMON_INCLUDED
#define WG_COMMON_INCLUDED
// Shared lighting for every WildGuess material: soft wrapped sun, coloured ambient, rim light and sun-tinted fog.
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/ShaderGraphFunctions.hlsl"

struct WGAttr { float4 pos : POSITION; float3 n : NORMAL; half4 c : COLOR; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
struct WGVary { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; half3 n : TEXCOORD1; float2 uv : TEXCOORD2; float3 os : TEXCOORD3; half4 c : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID UNITY_VERTEX_OUTPUT_STEREO };

float WGHash(float3 p) { p = frac(p * .3183099 + .1); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float WGNoise(float3 x)
{
    float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(WGHash(i), WGHash(i + float3(1,0,0)), f.x), lerp(WGHash(i + float3(0,1,0)), WGHash(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(WGHash(i + float3(0,0,1)), WGHash(i + float3(1,0,1)), f.x), lerp(WGHash(i + float3(0,1,1)), WGHash(i + float3(1,1,1)), f.x), f.y), f.z);
}

float3 WGWind(float3 ws, float bend, float flutter)
{
    float t = _Time.y; float gust = .6 + .4 * sin(t * .45 + ws.x * .05 + ws.z * .04);
    float a = sin(t * 1.4 + ws.x * .30 + ws.z * .22), b = sin(t * 1.1 + ws.z * .34 - ws.x * .12);
    float f = sin(t * 6.1 + dot(ws, float3(3.1, 5.3, 4.2)));
    return float3(a * bend + f * flutter, f * flutter * .7, b * bend * .7 + f * flutter) * gust;
}

// Grass leans away from whoever walks through it. xyz = feet, w = radius (0 = nobody).
float4 _WGPush[8];
float3 WGPushed(float3 ws)
{
    float3 o = 0; for (int k = 0; k < 8; k++) { float4 p = _WGPush[k]; if (p.w <= 0) continue; float3 d = ws - p.xyz; float r = length(d.xz) + 1e-3, f = saturate(1 - r / p.w) * saturate(1.6 - abs(d.y) * .8); o += float3(d.x / r, -.55, d.z / r) * f * p.w * .55; } return o;
}

// Leaves between the camera and the player's own monkey thin out, so you can always see yourself. xyz = monkey, w = radius (0 = off).
float4 _WGFocus;
void WGSeeThrough(float3 ws, float4 cs)
{
    #ifndef WG_SHADOW_PASS
    if (_WGFocus.w <= 0) return;
    float3 a = _WorldSpaceCameraPos, d = _WGFocus.xyz - a; float len = length(d); d /= len; float3 p = ws - a; float t = dot(p, d); if (t > len + .45) return;
    float r = length(p - d * t), R = _WGFocus.w * lerp(.45, 1, saturate(t / len)); clip(max(smoothstep(R * .45, R, r), .06) - InterleavedGradientNoise(cs.xy, 0) * .98 - .01);
    #endif
}

struct WGSurface { half3 albedo; half3 n; half ao; half wrap; half trans; half gloss; half rim; half metal; half shine; half3 emission; };
float _WGNight;                                                   // 0 = day, 1 = night. Set by NightSky.

// Colour of far-away air in a direction: fog, warmed towards the sun, or silvered towards the moon.
half3 WGAir(float3 dir) { half sun = pow(saturate(dot(dir, _MainLightPosition.xyz) * .5 + .5), 6); return lerp(unity_FogColor.rgb, _MainLightColor.rgb * lerp(half3(.62, .50, .30), half3(.10, .11, .12), _WGNight), sun * .55); }

half3 WGFog(half3 col, float3 ws)
{
    #if defined(FOG_LINEAR) || defined(FOG_EXP) || defined(FOG_EXP2)
    float3 d = ws - _WorldSpaceCameraPos; float dist = length(d); float3 dir = d / max(dist, 1e-3);
    half f = ComputeFogIntensity(ComputeFogFactor(TransformWorldToHClip(ws).z));
    col = lerp(WGAir(dir), col, saturate(f));
    #endif
    return col;
}

half3 WGShade(WGSurface s, float3 ws, float4 cs)
{
    half3 V = GetWorldSpaceNormalizeViewDir(ws); float2 suv = GetNormalizedScreenSpaceUV(cs);
    AmbientOcclusionFactor aof = GetScreenSpaceAmbientOcclusion(suv); half ao = s.ao * aof.indirectAmbientOcclusion;
    Light m = GetMainLight(TransformWorldToShadowCoord(ws), ws, half4(1, 1, 1, 1));
    half ndl = dot(s.n, m.direction), lit = saturate((ndl + s.wrap) / (1 + s.wrap)); lit = lit * lit * (3 - 2 * lit) * .5 + lit * .5;
    half sh = m.shadowAttenuation; half3 sun = m.color * m.distanceAttenuation * aof.directAmbientOcclusion;
    half3 amb = SampleSH(s.n) * lerp(half3(.62, .60, .78), 1, ao) * ao;
    // light bleeding warm at the shadow edge keeps the forest colourful
    half3 col = s.albedo * (amb + sun * lit * sh * lerp(.55, 1, s.ao));
    half back = pow(saturate(dot(-V, normalize(m.direction + s.n * .35))), 3) * s.trans; col += s.albedo * sun * back * (sh * .75 + .25);
    half fr = pow(1 - saturate(dot(s.n, V)), 3.5); col += fr * s.rim * (amb * 1.6 + sun * sh * saturate(ndl + .55) * .55) * lerp(.5, 1, s.albedo);
    half3 H = normalize(m.direction + V); half p = exp2(2 + 8 * s.gloss); col += sun * sh * saturate(ndl) * pow(saturate(dot(s.n, H)), p) * s.gloss * s.gloss * (1 + 3 * s.gloss);
    if (s.metal > 0)                                              // polished metal: a painted sky with a bright horizon, bent by the surface
    {
        half3 R = reflect(-V, s.n), up = SampleSH(half3(0, 1, 0)), low = SampleSH(half3(0, -1, 0)); half3 env = lerp(low * .40, up * 1.25, smoothstep(-.20, .60, R.y)) + (up * 1.5 + sun * .22) * smoothstep(.22, 0, abs(R.y - .20));
        half3 f0 = saturate(s.albedo * 1.7 + .03); half f = pow(1 - saturate(dot(s.n, V)), 5); col = col * (1 - .55 * s.metal) + env * (f0 + (1 - f0) * f * .6) * s.metal * ao;
    }
    #if defined(_ADDITIONAL_LIGHTS)
    InputData inputData = (InputData)0; inputData.positionWS = ws; inputData.normalizedScreenSpaceUV = suv;
    uint cnt = GetAdditionalLightsCount();
    LIGHT_LOOP_BEGIN(cnt)
        Light l = GetAdditionalLight(lightIndex, ws, half4(1, 1, 1, 1));
        half3 lc = l.color * (l.distanceAttenuation * l.shadowAttenuation); half lm = max(lc.r, max(lc.g, lc.b)), over = max(lm - 1, 0); lc *= (min(lm, 1) + over / (1 + over * .8)) / max(lm, 1e-3);      // eyes adapt: what is right in front of a lamp is bright, not burnt out
        col += s.albedo * lc * saturate((dot(s.n, l.direction) + .35) / 1.35);
        half3 lh = normalize(l.direction + V); col += min(lc, 4) * pow(saturate(dot(s.n, lh)), p) * saturate(dot(s.n, l.direction)) * s.gloss * s.gloss * (1 + 3 * s.gloss);
        col += min(lc, 3) * half3(.75, 1, .45) * smoothstep(.955, .995, dot(l.direction, V)) * s.shine;                  // animal eyes throw a flashlight straight back
    LIGHT_LOOP_END
    #endif
    return WGFog(col + s.emission, ws);
}

float3 _LightDirection; float3 _LightPosition;
float4 WGShadowPos(float3 ws, float3 n)
{
    #if _CASTING_PUNCTUAL_LIGHT_SHADOW
    float3 L = normalize(_LightPosition - ws);
    #else
    float3 L = _LightDirection;
    #endif
    return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(ws, n, L)));
}
#endif

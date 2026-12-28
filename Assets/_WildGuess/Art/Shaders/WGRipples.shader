Shader "WildGuess/Ripples"
{
    // One step of a wave equation on a square of water around the camera. R = height, G = height one step ago.
    SubShader
    {
        ZTest Always ZWrite Off Cull Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "UnityCG.cginc"
            sampler2D _MainTex; float4 _MainTex_TexelSize; float4 _Shift; int _Count; float4 _Stamps[32];       // stamp: uv, radius, push
            struct O { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
            O V(float4 p : POSITION, float2 uv : TEXCOORD0) { O o; o.p = UnityObjectToClipPos(p); o.uv = uv; return o; }
            float4 F(O i) : SV_Target
            {
                float2 q = i.uv + _Shift.xy, e = _MainTex_TexelSize.xy; float2 h = tex2Dlod(_MainTex, float4(q, 0, 0)).rg;
                float n = tex2Dlod(_MainTex, float4(q + float2(e.x, 0), 0, 0)).r + tex2Dlod(_MainTex, float4(q - float2(e.x, 0), 0, 0)).r + tex2Dlod(_MainTex, float4(q + float2(0, e.y), 0, 0)).r + tex2Dlod(_MainTex, float4(q - float2(0, e.y), 0, 0)).r;
                float next = h.r + (h.r - h.g) * .988 + (n * .25 - h.r) * .92; next *= .9965;
                for (int k = 0; k < _Count; k++) { float d = length(i.uv - _Stamps[k].xy) / _Stamps[k].z; next -= _Stamps[k].w * exp(-d * d * 3); }
                float2 b = abs(i.uv - .5) * 2; next *= saturate((1 - max(b.x, b.y)) * 14); if (any(q < 0) || any(q > 1)) { next = 0; h.r = 0; }
                return float4(clamp(next, -.6, .6), h.r, 0, 1);
            }
            ENDHLSL
        }
    }
}

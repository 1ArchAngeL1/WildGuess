// Vertex + depth passes. Each shader defines WG_DEFORM(ws, os, uv) and WG_CLIP(i) before including this file.
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
float4 _WGInHand;                                                 // Set by InHand. x = how much larger things in your own hands are drawn, so arms look natural however wide the view is (0 = off). y = how far they are pulled in front of everything else, so a wall right in front of you never swallows the gun.
WGVary WGVert(WGAttr v)
{
    WGVary o = (WGVary)0; UNITY_SETUP_INSTANCE_ID(v); UNITY_TRANSFER_INSTANCE_ID(v, o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
    o.ws = TransformObjectToWorld(v.pos.xyz); o.n = TransformObjectToWorldNormal(v.n); o.os = v.pos.xyz; o.uv = v.uv; o.c = v.c; WG_DEFORM(o.ws, v);
    #ifdef WG_SHADOW_PASS
    o.cs = WGShadowPos(o.ws, o.n);
    #else
    o.cs = TransformWorldToHClip(o.ws);
    if (_WGInHand.x > 0 && (asuint(unity_RenderingLayer.x) & 128u) != 0)
    {
        o.cs.xy *= _WGInHand.x;
        #if UNITY_REVERSED_Z
        o.cs.z += (o.cs.w - o.cs.z) * .5 * _WGInHand.y;
        #else
        o.cs.z -= (o.cs.z + o.cs.w) * .75 * _WGInHand.y;
        #endif
    }
    #endif
    return o;
}
half4 WGDepth(WGVary i) : SV_Target { UNITY_SETUP_INSTANCE_ID(i); WG_CLIP(i); return i.cs.z; }
half4 WGDepthNormals(WGVary i) : SV_Target { UNITY_SETUP_INSTANCE_ID(i); WG_CLIP(i); return half4(normalize(i.n), 0); }

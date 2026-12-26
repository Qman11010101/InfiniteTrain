// A distant column as a plain shadow, slightly darker than the fog, that never quite dissolves in it.
Shader "InfiniteTrain/Far Column"
{
    Properties
    {
        _Strength ("Darkness close by", Range(0,1)) = 0.4
        _Falloff ("Distance over which it weakens (m)", Float) = 1500
        _Limit ("Gone at (m)", Float) = 3900
        _EndFade ("Fade the top and bottom out from this height (m)", Float) = 700
        [Toggle] _Takeover ("Appear only where the fog hides the detailed column", Float) = 0
    }
    SubShader
    {
        Tags { "Queue"="Transparent-50" "RenderType"="Transparent" "IgnoreProjector"="True" }

        CGINCLUDE
        #include "UnityCG.cginc"

        float _Strength, _Falloff, _Limit, _EndFade, _Takeover;

        struct appdata
        {
            float4 vertex : POSITION;
            UNITY_VERTEX_INPUT_INSTANCE_ID
        };

        struct v2f
        {
            float4 pos : SV_POSITION;
            float3 world : TEXCOORD0;
            UNITY_VERTEX_OUTPUT_STEREO
        };

        v2f vert (appdata v)
        {
            v2f o;
            UNITY_SETUP_INSTANCE_ID(v);
            UNITY_INITIALIZE_OUTPUT(v2f, o);
            UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
            float3 world = mul(unity_ObjectToWorld, v.vertex).xyz;
            // Drawn 120 m nearer in depth, so the fogged fittings of the detailed column do not poke through.
            float4 nearer = mul(UNITY_MATRIX_VP, float4(world + normalize(_WorldSpaceCameraPos - world) * 120, 1));
            o.pos = mul(UNITY_MATRIX_VP, float4(world, 1));
            o.pos.z = nearer.z / nearer.w * o.pos.w;
            o.world = world;
            return o;
        }

        fixed4 frag (v2f i) : SV_Target
        {
            float d = distance(i.world, _WorldSpaceCameraPos);
            float dark = _Strength * exp(-max(d - 800, 0) / _Falloff) * saturate((_Limit - d) / 900)
                * smoothstep(1700, _EndFade, abs(i.world.y));
            float shown = lerp(1, smoothstep(1000, 1300, d), _Takeover);
            return fixed4(unity_FogColor.rgb * (1 - dark), shown);
        }
        ENDCG

        // Depth first, so a half-shown column is painted once and its rings and braces do not show through it.
        Pass
        {
            ColorMask 0

            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            ENDCG
        }
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha

            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            ENDCG
        }
    }
}

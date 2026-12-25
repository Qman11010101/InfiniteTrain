// Red lights on the distant columns: soft dots that face the eye, carry further than the shadow and never shrink below a few pixels.
Shader "InfiniteTrain/Far Light"
{
    Properties
    {
        _Color ("Colour", Color) = (1, 0.1, 0.05, 1)
        _Strength ("Strength close by", Range(0,1)) = 0.9
        _Falloff ("Distance over which it weakens (m)", Float) = 2500
        _Limit ("Gone at (m)", Float) = 3900
        _Size ("Smallest width (m)", Float) = 12
        _Angle ("Smallest width per metre of distance", Float) = 0.008
        _Bias ("Drawn this much nearer in depth (m)", Float) = 250
    }
    SubShader
    {
        // The dots are placed from object space, which batching would lose.
        Tags { "Queue"="Transparent-40" "RenderType"="Transparent" "IgnoreProjector"="True" "DisableBatching"="True" }
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"

            fixed4 _Color;
            float _Strength, _Falloff, _Limit, _Size, _Angle, _Bias;

            struct appdata
            {
                float4 vertex : POSITION;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 at : TEXCOORD0;
                float glow : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            v2f vert (appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.at = v.uv * 2 - 1;
                // Each quad in the model is 2 m wide around its light.
                float3 world = mul(unity_ObjectToWorld, float4(v.vertex.xyz - float3(o.at, 0), 1)).xyz;
                float3 away = world - _WorldSpaceCameraPos;
                float d = length(away);
                float3 right = normalize(cross(float3(0, 1, 0), away));
                float3 up = normalize(cross(away, right));
                world += (right * o.at.x + up * o.at.y) * max(_Size, d * _Angle) * 0.5;
                // On columns, 250 m puts the dots in front of the shadow while the lights behind the column stay hidden.
                float4 nearer = mul(UNITY_MATRIX_VP, float4(world + normalize(_WorldSpaceCameraPos - world) * _Bias, 1));
                o.pos = mul(UNITY_MATRIX_VP, float4(world, 1));
                o.pos.z = nearer.z / nearer.w * o.pos.w;
                o.glow = _Strength * exp(-max(d - 800, 0) / _Falloff) * saturate((_Limit - d) / 900);
                return o;
            }

            fixed4 frag (v2f i) : SV_Target
            {
                float r = length(i.at);
                // One lamp seen through fog: a small, nearly white-hot core that bleeds into a faint red halo.
                float core = smoothstep(0.24, 0.10, r);
                float halo = 0.75 * exp(-5 * r) * saturate(1 - r);
                return fixed4(lerp(_Color.rgb, fixed3(1, 0.55, 0.42), core * core), i.glow * saturate(core + halo));
            }
            ENDCG
        }
    }
}

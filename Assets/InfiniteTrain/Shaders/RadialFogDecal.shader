// Darkens whatever is behind it (white = no change), for stains on walls.
// The stain fades out with the same eye-distance fog as Radial Fog Standard.
Shader "InfiniteTrain/Radial Fog Decal"
{
    Properties
    {
        _MainTex ("Stain (white = clear)", 2D) = "white" {}
        _Strength ("Strength", Range(0,1)) = 1
        // Lets light through while baking, so the wall behind a stain is not black.
        [HideInInspector] _TransparencyLM ("Baked light transmission", 2D) = "white" {}
    }
    SubShader
    {
        Tags { "Queue"="Transparent-100" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Pass
        {
            Blend DstColor Zero
            ZWrite Off
            Offset -1, -1

            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"

            sampler2D _MainTex;
            float4 _MainTex_ST;
            half _Strength;

            struct appdata
            {
                float4 vertex : POSITION;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 worldPos : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            v2f vert (appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = TRANSFORM_TEX(v.uv, _MainTex);
                o.worldPos = mul(unity_ObjectToWorld, v.vertex).xyz;
                return o;
            }

            fixed4 frag (v2f i) : SV_Target
            {
                half visible = _Strength;
                #if defined(FOG_LINEAR) || defined(FOG_EXP) || defined(FOG_EXP2)
                    UNITY_CALC_FOG_FACTOR_RAW(distance(i.worldPos, _WorldSpaceCameraPos));
                    visible *= saturate(unityFogFactor);
                #endif
                return fixed4(lerp(fixed3(1, 1, 1), tex2D(_MainTex, i.uv).rgb, visible), 1);
            }
            ENDCG
        }
    }
}

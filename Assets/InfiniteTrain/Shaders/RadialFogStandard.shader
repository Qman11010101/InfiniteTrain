// Opaque Standard look, but fog follows the straight-line distance to the eye.
// Built-in fog uses view depth, so distant objects fade in and out as the player turns their head.
Shader "InfiniteTrain/Radial Fog Standard"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Albedo", 2D) = "white" {}
        _Glossiness ("Smoothness", Range(0,1)) = 0.25
        [Gamma] _Metallic ("Metallic", Range(0,1)) = 0
        [Toggle(_NORMALMAP)] _UseNormalMap ("Use Normal Map", Float) = 0
        [Normal] _BumpMap ("Normal Map", 2D) = "bump" {}
        _BumpScale ("Normal Scale", Float) = 1
        [Toggle(_EMISSION)] _UseEmission ("Use Emission", Float) = 0
        _EmissionMap ("Emission", 2D) = "white" {}
        [HDR] _EmissionColor ("Emission Color", Color) = (0,0,0,1)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }

        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows nofog finalcolor:radialFog
        #pragma multi_compile_fog
        #pragma shader_feature_local _NORMALMAP
        #pragma shader_feature_local _EMISSION
        #pragma target 3.0

        sampler2D _MainTex, _BumpMap, _EmissionMap;
        fixed4 _Color;
        half4 _EmissionColor;
        half _Glossiness, _Metallic, _BumpScale;

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
        };

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            o.Albedo = tex2D(_MainTex, IN.uv_MainTex).rgb * _Color.rgb;
            o.Metallic = _Metallic;
            o.Smoothness = _Glossiness;
            #ifdef _NORMALMAP
                o.Normal = UnpackScaleNormal(tex2D(_BumpMap, IN.uv_MainTex), _BumpScale);
            #endif
            #ifdef _EMISSION
                o.Emission = tex2D(_EmissionMap, IN.uv_MainTex).rgb * _EmissionColor.rgb;
            #endif
            o.Alpha = 1;
        }

        void radialFog (Input IN, SurfaceOutputStandard o, inout fixed4 color)
        {
            #if defined(FOG_LINEAR) || defined(FOG_EXP) || defined(FOG_EXP2)
                UNITY_CALC_FOG_FACTOR_RAW(distance(IN.worldPos, _WorldSpaceCameraPos));
                #ifdef UNITY_PASS_FORWARDADD
                    color.rgb *= saturate(unityFogFactor);
                #else
                    color.rgb = lerp(unity_FogColor.rgb, color.rgb, saturate(unityFogFactor));
                #endif
            #endif
        }
        ENDCG
    }
    FallBack "Standard"
}

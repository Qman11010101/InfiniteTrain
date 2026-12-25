using UdonSharp;
using UnityEngine;

// Blends fog, ambient light and haze between the areas of the whole loop. Section i begins at starts[i] and runs to the next start.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class AreaFog : UdonSharpBehaviour
{
    public Transform moving;
    public float loopLength = 15000f;
    [Tooltip("Light the areas that are not baked (OA, OAH) from both sides.")]
    public Light[] hazes;

    [Tooltip("Distance along the route where each section begins, in ascending order.")]
    public float[] starts;
    [Tooltip("How far before and after its start each section's blend runs.")]
    public float[] blendBefore, blendAfter;
    public Color[] fog;
    public float[] fogStart, fogEnd;
    public Color[] ambient;
    [Tooltip("Ambient on upright and downward faces, relative to upward ones. Gives unbaked areas some shape.")]
    public float[] ambientSide, ambientBelow;
    public float[] hazeIntensity;

    private void Update()
    {
        Apply(-moving.localPosition.z);
    }

    // Separate from Update so the editor can preview it; UdonSharp skips Update outside play mode.
    public void Apply(float travelled)
    {
        int count = starts.Length;
        int now = 0;
        float nearest = loopLength;
        float w = 1f;
        for (int i = 0; i < count; i++)
        {
            float past = Mathf.Repeat(travelled - starts[i], loopLength);
            float ahead = loopLength - past;
            if (ahead < blendBefore[i])
            {
                now = i;
                w = Mathf.InverseLerp(-blendBefore[i], blendAfter[i], -ahead);
                break;
            }
            if (past >= nearest) continue;
            nearest = past;
            now = i;
            w = past < blendAfter[i] ? Mathf.InverseLerp(-blendBefore[i], blendAfter[i], past) : 1f;
        }

        int last = (now + count - 1) % count;
        w = Mathf.SmoothStep(0f, 1f, w);
        RenderSettings.fogColor = Color.Lerp(fog[last], fog[now], w);
        RenderSettings.fogStartDistance = Mathf.Lerp(fogStart[last], fogStart[now], w);
        RenderSettings.fogEndDistance = Mathf.Lerp(fogEnd[last], fogEnd[now], w);
        Color up = Color.Lerp(ambient[last], ambient[now], w);
        RenderSettings.ambientSkyColor = up;
        RenderSettings.ambientEquatorColor = up * Mathf.Lerp(ambientSide[last], ambientSide[now], w);
        RenderSettings.ambientGroundColor = up * Mathf.Lerp(ambientBelow[last], ambientBelow[now], w);
        float haze = Mathf.Lerp(hazeIntensity[last], hazeIntensity[now], w);
        for (int i = 0; i < hazes.Length; i++)
        {
            hazes[i].intensity = haze;
            hazes[i].enabled = haze > 0f;
        }
    }
}

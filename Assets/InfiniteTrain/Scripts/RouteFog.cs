using UdonSharp;
using UnityEngine;

// Blends the global fog and ambient light between ST and OAH from the distance travelled along the route.
// The blend happens inside the ST tunnel, so the OAH fog is complete when the train passes the boundary wall.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class RouteFog : UdonSharpBehaviour
{
    public Transform moving;
    public float oahStart = 1000f;
    public float oahEnd = 5000f;
    public float blendLength = 300f;

    public Color stFog = Color.black;
    public float stFogStart = 100f;
    public float stFogEnd = 900f;
    public Color stAmbient = new Color(0.16f, 0.17f, 0.18f);

    public Color oahFog = new Color(0.17f, 0.2f, 0.23f);
    public float oahFogStart = 40f;
    public float oahFogEnd = 1300f;
    public Color oahAmbient = new Color(0.3f, 0.32f, 0.35f);

    private void Update()
    {
        Apply(-moving.localPosition.z);
    }

    // Separate from Update so the editor can preview it; UdonSharp skips Update outside play mode.
    public void Apply(float travelled)
    {
        float outside = Mathf.Max(oahStart - travelled, travelled - oahEnd);
        float w = Mathf.SmoothStep(1f, 0f, outside / blendLength);
        RenderSettings.fogColor = Color.Lerp(stFog, oahFog, w);
        RenderSettings.fogStartDistance = Mathf.Lerp(stFogStart, oahFogStart, w);
        RenderSettings.fogEndDistance = Mathf.Lerp(stFogEnd, oahFogEnd, w);
        RenderSettings.ambientLight = Color.Lerp(stAmbient, oahAmbient, w);
    }
}

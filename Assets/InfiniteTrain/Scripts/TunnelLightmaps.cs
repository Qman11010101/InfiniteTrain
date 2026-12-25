using UdonSharp;
using UnityEngine;

// Only one module of each kind is baked; the others borrow its lightmap when the world starts.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class TunnelLightmaps : UdonSharpBehaviour
{
    public Transform[] modules;
    [Tooltip("For each entry in Modules, the baked module of the same model.")]
    public Transform[] bakedModules;

    private void Start()
    {
        for (int i = 0; i < modules.Length; i++)
        {
            Renderer[] to = modules[i].GetComponentsInChildren<Renderer>(true);
            Renderer[] from = bakedModules[i].GetComponentsInChildren<Renderer>(true);
            for (int k = 0; k < to.Length; k++)
            {
                to[k].lightmapIndex = from[k].lightmapIndex;
                to[k].lightmapScaleOffset = from[k].lightmapScaleOffset;
            }
        }
    }
}

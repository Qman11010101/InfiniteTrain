using UdonSharp;
using UnityEngine;

// shortcut: each player runs their own clock, so riders see different sections; use server time once sections matter.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class TunnelStream : UdonSharpBehaviour
{
    public Transform moving;
    public Light[] lamps;
    public float speedKmh = 120f;
    public float loopLength = 400f;
    public float lampIntensity = 3.5f;
    public float lampFadeStart = 500f;
    public float lampFadeEnd = 560f;

    private float travelled;
    private float[] lampZ;

    private void Start()
    {
        lampZ = new float[lamps.Length];
        for (int i = 0; i < lamps.Length; i++) lampZ[i] = lamps[i].transform.position.z;
    }

    private void Update()
    {
        travelled = Mathf.Repeat(travelled + speedKmh / 3.6f * Time.deltaTime, loopLength);
        moving.localPosition = Vector3.back * travelled;

        // shortcut: each realtime lamp redraws every mesh it touches; leave Lamps empty and bake the light (see TunnelLightmaps).
        for (int i = 0; i < lamps.Length; i++)
        {
            float fade = Mathf.InverseLerp(lampFadeEnd, lampFadeStart, Mathf.Abs(lampZ[i] - travelled));
            lamps[i].enabled = fade > 0f;
            lamps[i].intensity = lampIntensity * fade;
        }
    }
}

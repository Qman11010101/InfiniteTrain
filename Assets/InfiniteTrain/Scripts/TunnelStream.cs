using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

// Everyone follows the server clock, so riders in one instance pass the same place together.
// shortcut: assumes a constant speed; sync the distance travelled once the speed can be changed or the train can stop.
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

    [Tooltip("Every piece of the loop. Each is shown only while it is inside the fog, and wraps around with the loop.")]
    public Transform[] modules;
    [Tooltip("Half the length of each module along the track. Larger for the far columns, which show beyond the fog.")]
    public float[] halfLengths;

    private const float Margin = 60f;
    private const int ChecksPerFrame = 12;
    private float[] moduleZ;
    private int next;
    private float travelled;
    private float[] lampZ;

    private void Start()
    {
        lampZ = new float[lamps.Length];
        for (int i = 0; i < lamps.Length; i++) lampZ[i] = lamps[i].transform.position.z;
    }

    private void Update()
    {
        float speed = speedKmh / 3.6f;
        travelled += speed * Time.deltaTime;
        double target = Networking.GetServerTimeInSeconds() * speed;
        float error = (float)((target - travelled) % loopLength);
        if (error > loopLength * .5f) error -= loopLength;
        if (error < -loopLength * .5f) error += loopLength;
        // Small errors are worked off too slowly to notice; joining the instance jumps straight to the right place.
        bool jump = Mathf.Abs(error) > 20f;
        travelled += jump ? error : Mathf.Clamp(error, -.02f, .02f) * speed * Time.deltaTime;
        // Coming round to the start moves every visible module by a whole loop, so they must all follow in the same frame.
        if (travelled < 0f || travelled >= loopLength) jump = true;
        travelled = Mathf.Repeat(travelled, loopLength);
        moving.localPosition = Vector3.back * travelled;
        if (modules != null && modules.Length > 0) ShowModules(jump ? modules.Length : ChecksPerFrame);

        // shortcut: each realtime lamp redraws every mesh it touches; leave Lamps empty and bake the light (see TunnelLightmaps).
        for (int i = 0; i < lamps.Length; i++)
        {
            float fade = Mathf.InverseLerp(lampFadeEnd, lampFadeStart, Mathf.Abs(lampZ[i] - travelled));
            lamps[i].enabled = fade > 0f;
            lamps[i].intensity = lampIntensity * fade;
        }
    }

    // Moves to a place on the route at once. The editor uses it for previews.
    public void JumpTo(float distance)
    {
        travelled = distance;
        moving.localPosition = Vector3.back * travelled;
        ShowModules(modules.Length);
    }

    private void ShowModules(int count)
    {
        if (moduleZ == null || moduleZ.Length != modules.Length)
        {
            moduleZ = new float[modules.Length];
            for (int i = 0; i < modules.Length; i++) moduleZ[i] = modules[i].localPosition.z;
            count = modules.Length;
        }
        float reach = RenderSettings.fogEndDistance + Margin;
        for (int k = 0; k < count; k++)
        {
            next = (next + 1) % modules.Length;
            Transform module = modules[next];
            float z = moduleZ[next] + loopLength * Mathf.Round((travelled - moduleZ[next]) / loopLength);
            bool show = Mathf.Abs(z - travelled) < reach + halfLengths[next];
            if (show)
            {
                Vector3 at = module.localPosition;
                if (at.z != z)
                {
                    at.z = z;
                    module.localPosition = at;
                }
            }
            if (module.gameObject.activeSelf != show) module.gameObject.SetActive(show);
        }
    }
}

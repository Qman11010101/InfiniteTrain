using UdonSharp;
using UnityEngine;

// Turns the wheels of the roof grips while they are on the hung rail. The place on the route decides it, so it needs no sync.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class RoofWheels : UdonSharpBehaviour
{
    public Transform moving;
    [Tooltip("train_roof_axle, one for each axis. Each starts to turn when it reaches the rail itself.")]
    public Transform[] axles;
    [Tooltip("Where the hung rail begins and stops to be wide enough to carry the wheels, along the route.")]
    public float railStart = 8086f, railEnd = 14414f;

    // The real 286 degrees would be 27 turns a second at 120 km/h, which looks frozen or backwards at headset frame rates.
    private const float DegreesPerMetre = 43f;
    private const float SpinUpSeconds = .4f, CoastSeconds = 5f;
    private float[] axleZ, spin, angle;
    private float previous;

    private void Start()
    {
        axleZ = new float[axles.Length];
        spin = new float[axles.Length];
        angle = new float[axles.Length];
        for (int i = 0; i < axles.Length; i++) axleZ[i] = axles[i].position.z;
        previous = -moving.localPosition.z;
    }

    private void Update()
    {
        float travel = -moving.localPosition.z;
        float step = travel - previous;
        previous = travel;
        if (Mathf.Abs(step) > 20f) step = 0f; // the loop came round, or a late joiner jumped into place
        for (int i = 0; i < axles.Length; i++)
        {
            float z = travel + axleZ[i];
            bool onRail = z > railStart && z < railEnd;
            spin[i] = Mathf.MoveTowards(spin[i], onRail ? 1f : 0f, Time.deltaTime / (onRail ? SpinUpSeconds : CoastSeconds));
            if (spin[i] == 0f) continue;
            angle[i] = Mathf.Repeat(angle[i] + step * DegreesPerMetre * spin[i], 360f);
            axles[i].localRotation = Quaternion.Euler(angle[i], 0f, 0f);
        }
    }
}
